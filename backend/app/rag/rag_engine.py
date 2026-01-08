# import os
# import time
# from typing import List
# import psycopg2
# from app.models.schemas import Source
# import math

# # Configuration
# DB_HOST = os.getenv("POSTGRES_HOST", "legal-ai-db")
# DB_CONFIG = {
#     "dbname": "legal_ai",
#     "user": "legal_user",
#     "password": "legal_pass_dev",
#     "host": DB_HOST,
#     "port": "5432"
# }

# # Modèle d'embedding (Rapide / Recherche)
# EMBEDDING_MODEL = "BAAI/bge-m3"
# # Modèle de reranking (Précis / Tri)
# RERANKING_MODEL = "BAAI/bge-reranker-base"

# class RagEngine:
#     _embedder = None
#     _reranker = None
#     _openai = None

#     # --- LAZY LOADING DES MODÈLES ---
#     @classmethod
#     def get_embedder(cls):
#         if cls._embedder is None:
#             print("🔄 Chargement Embedder (BGE-M3)...", flush=True)
#             from sentence_transformers import SentenceTransformer
#             cls._embedder = SentenceTransformer(EMBEDDING_MODEL)
#         return cls._embedder

#     @classmethod
#     def get_reranker(cls):
#         if cls._reranker is None:
#             print("🔄 Chargement Reranker (BGE-Reranker)...", flush=True)
#             # CrossEncoder est différent de SentenceTransformer standard
#             from sentence_transformers import CrossEncoder
#             cls._reranker = CrossEncoder(RERANKING_MODEL)
#         return cls._reranker

#     @classmethod
#     def get_openai(cls):
#         if cls._openai is None:
#             from openai import OpenAI
#             api_key = os.getenv("OPENAI_API_KEY")
#             cls._openai = OpenAI(api_key=api_key)
#         return cls._openai

#     # --- MÉTHODES DE RECHERCHE ---

#     def _vector_search(self, query_vector, limit=10):
#         """Recherche sémantique pure (PGVector)"""
#         results = []
#         try:
#             conn = psycopg2.connect(**DB_CONFIG)
#             cur = conn.cursor()
#             sql = """
#                 SELECT article_number, content, metadata, 1 - (embedding <=> %s::vector) as score
#                 FROM legal_articles
#                 ORDER BY embedding <=> %s::vector
#                 LIMIT %s;
#             """
#             cur.execute(sql, (query_vector, query_vector, limit))
#             for row in cur.fetchall():
#                 results.append(Source(
#                     article_number=row[0], content=row[1], metadata=row[2], score=float(row[3])
#                 ))
#             cur.close(); conn.close()
#         except Exception as e:
#             print(f"❌ Erreur Vector: {e}")
#         return results

#     def _keyword_search(self, query_text, limit=10):
#         """Recherche par mots-clés (Postgres TSVector + Article Number)"""
#         results = []
#         try:
#             conn = psycopg2.connect(**DB_CONFIG)
#             cur = conn.cursor()
            
#             extracted_id = self._extract_article_id(query_text)
            
#             # SI UN ID EST DÉTECTÉ : On garde la logique stricte
#             if extracted_id:
#                 search_query = "plainto_tsquery" 
#                 sql_param = extracted_id
#             # SINON (Phrase naturelle) : On passe en mode "Web Search" (plus tolérant)
#             else:
#                 search_query = "websearch_to_tsquery"
#                 sql_param = query_text
#             # Si la query matche le numéro d'article, on lui donne un score énorme (10.0)
#             sql = f"""
#                 SELECT article_number, content, metadata, 
#                        ts_rank_cd(content_search, {search_query}('french', %s)) as score
#                 FROM legal_articles
#                 WHERE content_search @@ {search_query}('french', %s)
#                    OR article_number ILIKE %s
#                 ORDER BY score DESC
#                 LIMIT %s;
#             """
#             # On passe la query 3 fois : pour le rank, pour le where text, pour le where id
#             like_query = f"%{extracted_id if extracted_id else query_text.strip()}%"
#             cur.execute(sql, (sql_param, sql_param, like_query, limit))
            
#             for row in cur.fetchall():
#                 meta = row[2] if row[2] is not None else {}
#                 # Si c'est un match exact sur le numéro, on force le score à 1.0 (très pertinent)
#                 # Sinon on prend le score TS_RANK
#                 raw_score = float(row[3]) if row[3] is not None else 0.0
                
#                 # Boost manuel si le numéro d'article est dans la requête
#                 if query_text.lower() in row[0].lower():
#                      raw_score += 10.0

#                 results.append(Source(
#                     article_number=row[0], 
#                     content=row[1], 
#                     metadata=meta, 
#                     score=raw_score
#                 ))
#             cur.close(); conn.close()
#         except Exception as e:
#             print(f"❌ Erreur Keyword: {e}")
#         return results
#     # def _keyword_search(self, query_text, limit=10):
#     #     """Recherche par mots-clés (Postgres TSVector)"""
#     #     results = []
#     #     try:
#     #         conn = psycopg2.connect(**DB_CONFIG)
#     #         cur = conn.cursor()
#     #         # ts_rank_cd donne un score de pertinence textuelle
#     #         sql = """
#     #             SELECT article_number, content, metadata, ts_rank_cd(content_search, query) as score
#     #             FROM legal_articles, plainto_tsquery('french', %s) query
#     #             WHERE content_search @@ query
#     #             ORDER BY score DESC
#     #             LIMIT %s;
#     #         """
#     #         cur.execute(sql, (query_text, limit))
#     #         for row in cur.fetchall():
#     #             results.append(Source(
#     #                 article_number=row[0], content=row[1], metadata=row[2], score=float(row[3])
#     #             ))
#     #         cur.close(); conn.close()
#     #     except Exception as e:
#     #         print(f"❌ Erreur Keyword: {e}")
#     #     return results

#     def _rerank(self, query: str, sources: List[Source], top_k=3) -> List[Source]:
#         """Le juge suprême : réordonne les candidats"""
#         if not sources:
#             return []
            
#         reranker = self.get_reranker()
        
#         # Le CrossEncoder veut des paires [Question, Texte]
#         pairs = [[query, doc.content] for doc in sources]
#         raw_scores = reranker.predict(pairs)

#         # On met à jour les scores et on trie
#         for i, doc in enumerate(sources):
#             sigmoid_score = 1 / (1 + math.exp(-raw_scores[i]))
#             doc.score = float(sigmoid_score)
        
#         # Tri décroissant par nouveau score
#         ranked_sources = sorted(sources, key=lambda x: x.score, reverse=True)
#         return ranked_sources[:top_k]

#     # --- POINT D'ENTRÉE PRINCIPAL ---

#     def retrieve(self, query: str, mode: str = "advanced") -> List[Source]:
#         print(f"🔎 Recherche en mode: {mode.upper()}")
        
#         # 1. Vector Search (Toujours utile)
#         embedder = self.get_embedder()
#         query_vector = embedder.encode(query).tolist()
        
#         if mode == "naive":
#             # Mode simple : Juste les vecteurs, pas de rerank
#             return self._vector_search(query_vector, limit=3)
        
#         elif mode == "advanced":
#             # 1. Hybrid Retrieval (Broad Recall)
#             # On prend large (top 10 vecteurs + top 10 mots-clés)
#             vector_docs = self._vector_search(query_vector, limit=50)
#             keyword_docs = self._keyword_search(query, limit=50)
            
#             # 2. Deduplication (Fusion)
#             # On utilise un dictionnaire pour éviter les doublons (clé = article_number)
#             all_docs_map = {doc.article_number: doc for doc in vector_docs + keyword_docs}
#             unique_docs = list(all_docs_map.values())
            
#             print(f"   pool de candidats : {len(vector_docs)} vecteurs + {len(keyword_docs)} mots-clés -> {len(unique_docs)} uniques")

#             # 3. Reranking (Precision)
#             # final_docs = self._rerank(query, unique_docs, top_k=3)
#             # return final_docs
#             print("   --- Scores Reranker (Top 5 avant tri final) ---")
#             temp_rerank = self._rerank(query, unique_docs, top_k=50) # On rerank tout pour voir
#             for doc in temp_rerank[:5]:
#                 print(f"   📄 {doc.article_number} : {doc.score:.4f}")
            
#             # On retourne le vrai Top 3
#             return temp_rerank[:3]
            
#         return []

#     def generate(self, query: str, sources: List[Source]) -> str:
#         client = self.get_openai()
        
#         # On construit le contexte
#         context_text = "\n\n".join([f"--- ARTICLE {s.article_number} ---\n{s.content}" for s in sources])
        
#         # PROMPT RENFORCÉ
#         system_prompt = (
#             "Tu es un assistant juridique expert en droit de la consommation."
#             "Ta mission est de répondre à la question de l'utilisateur en utilisant EXCLUSIVEMENT les articles de loi fournis ci-dessous."
#             "Si les articles ne contiennent pas la réponse exacte, dis : 'Désolé, les articles juridiques disponibles ne couvrent pas ce cas spécifique.'."
#             "Ne répète jamais le contexte. Sois concis et pédagogique."
#             "Tu n'es autorisé à répondre qu'au sujet du droit de la consommation en France, tout autre sujet est hors de ton domaine."
#         )
        
#         user_message = f"ARTICLES DE LOI DISPONIBLES :\n{context_text}\n\nQUESTION DE L'UTILISATEUR :\n{query}"
        
#         try:
#             print("💬 Envoi à l'IA pour génération de réponse...", flush=True)
#             response = client.chat.completions.create(
#                 model="gpt-3.5-turbo",
#                 messages=[
#                     {"role": "system", "content": system_prompt},
#                     {"role": "user", "content": user_message}
#                 ]
#             )
#             return response.choices[0].message.content
#         except Exception as e:
#             return f"Erreur IA : {e}"

import os
import time
import math
import re  # <--- INDISPENSABLE POUR LA REGEX
from typing import List
import psycopg2
from app.models.schemas import Source

# Configuration
DB_HOST = os.getenv("POSTGRES_HOST", "legal-ai-db")
DB_CONFIG = {
    "dbname": "legal_ai",
    "user": "legal_user",
    "password": "legal_pass_dev",
    "host": DB_HOST,
    "port": "5432"
}

EMBEDDING_MODEL = "BAAI/bge-m3"
RERANKING_MODEL = "BAAI/bge-reranker-base"

class RagEngine:
    _embedder = None
    _reranker = None
    _openai = None

    # --- LAZY LOADING ---
    @classmethod
    def get_embedder(cls):
        if cls._embedder is None:
            print("🔄 Chargement Embedder (BGE-M3)...", flush=True)
            from sentence_transformers import SentenceTransformer
            cls._embedder = SentenceTransformer(EMBEDDING_MODEL)
        return cls._embedder

    @classmethod
    def get_reranker(cls):
        if cls._reranker is None:
            print("🔄 Chargement Reranker (BGE-Reranker)...", flush=True)
            from sentence_transformers import CrossEncoder
            cls._reranker = CrossEncoder(RERANKING_MODEL)
        return cls._reranker

    @classmethod
    def get_openai(cls):
        if cls._openai is None:
            from openai import OpenAI
            api_key = os.getenv("OPENAI_API_KEY")
            cls._openai = OpenAI(api_key=api_key)
        return cls._openai

    # --- UTILITAIRES (C'EST ICI QUE TU AVAIS OUBLIÉ LA MÉTHODE) ---
    
    def _extract_article_id(self, query: str) -> str:
        """
        Détecte et normalise un ID d'article.
        Ex: "l'article L. 217-3" -> "L217-3"
        Ex: "L 221-28b" -> "L221-28b"
        """
        # Regex améliorée : capture chiffres-chiffres + lettre optionnelle (pour le 'b' ou 'bis')
        match = re.search(r"[l|L]\s*\.?\s*(\d+[-]\d+[a-zA-Z]?)", query)
        if match:
            # On reconstruit le format propre : L + ce qu'on a trouvé
            clean_id = f"L{match.group(1)}"
            print(f"🎯 Article détecté et nettoyé : {clean_id}")
            return clean_id
        return None

    # --- SEARCH METHODS ---

    def _vector_search(self, query_vector, limit=10):
        results = []
        try:
            conn = psycopg2.connect(**DB_CONFIG)
            cur = conn.cursor()
            sql = """
                SELECT article_number, content, metadata, 1 - (embedding <=> %s::vector) as score
                FROM legal_articles
                WHERE embedding IS NOT NULL
                ORDER BY embedding <=> %s::vector
                LIMIT %s;
            """
            cur.execute(sql, (query_vector, query_vector, limit))
            for row in cur.fetchall():
                meta = row[2] if row[2] is not None else {}
                score_val = float(row[3]) if row[3] is not None else 0.0
                results.append(Source(article_number=row[0], content=row[1], metadata=meta, score=score_val))
            cur.close(); conn.close()
        except Exception as e:
            print(f"❌ Erreur Vector: {e}")
        return results

    def _keyword_search(self, query_text, limit=10):
        results = []
        try:
            conn = psycopg2.connect(**DB_CONFIG)
            cur = conn.cursor()
            
            # 1. Extraction intelligente de l'ID
            extracted_id = self._extract_article_id(query_text)
            
            # SI UN ID EST DÉTECTÉ : On garde la logique stricte
            if extracted_id:
                search_query = "plainto_tsquery" 
                sql_param = extracted_id
            # SINON (Phrase naturelle) : On passe en mode "Web Search" (plus tolérant)
            else:
                search_query = "websearch_to_tsquery"
                sql_param = query_text

            # On injecte dynamiquement le nom de la fonction (plainto_ ou websearch_)
            sql = f"""
                SELECT article_number, content, metadata, 
                       ts_rank_cd(content_search, {search_query}('french', %s)) as score
                FROM legal_articles
                WHERE content_search @@ {search_query}('french', %s)
                   OR article_number ILIKE %s
                ORDER BY score DESC
                LIMIT %s;
            """
            
            # Attention à l'ordre des paramètres
            like_query = f"%{extracted_id if extracted_id else query_text.strip()}%"
            cur.execute(sql, (sql_param, sql_param, like_query, limit))
            
            for row in cur.fetchall():
                meta = row[2] if row[2] is not None else {}
                raw_score = float(row[3]) if row[3] is not None else 0.0
                
                # BOOST MASSIF si c'est l'article exact demandé
                if extracted_id and extracted_id.lower() == row[0].lower():
                     print(f"   🚀 Boost match exact : {row[0]}")
                     raw_score += 50.0 

                results.append(Source(
                    article_number=row[0], content=row[1], metadata=meta, score=raw_score
                ))
            cur.close(); conn.close()
        except Exception as e:
            print(f"❌ Erreur Keyword: {e}")
        return results

    def _rerank(self, query: str, sources: List[Source], top_k=5) -> List[Source]:
        if not sources: return []
        reranker = self.get_reranker()
        pairs = [[query, doc.content] for doc in sources]
        raw_scores = reranker.predict(pairs)
        
        # Sigmoïde
        for i, doc in enumerate(sources):
            # Si le score vient du Keyword Search avec un boost (+50), on le garde au top
            if doc.score > 10.0: 
                doc.score = 0.999
            else:
                doc.score = float(1 / (1 + math.exp(-raw_scores[i])))
        
        ranked_sources = sorted(sources, key=lambda x: x.score, reverse=True)
        return ranked_sources[:top_k]

    # --- MAIN ---

    def retrieve(self, query: str, mode: str = "advanced") -> List[Source]:
        print(f"🔎 Recherche en mode: {mode.upper()}")
        embedder = self.get_embedder()
        query_vector = embedder.encode(query).tolist()
        
        if mode == "naive":
            return self._vector_search(query_vector, limit=3)
        
        elif mode == "advanced":
            # On augmente la limite à 50
            vector_docs = self._vector_search(query_vector, limit=50)
            keyword_docs = self._keyword_search(query, limit=50)
            
            all_docs_map = {doc.article_number: doc for doc in vector_docs + keyword_docs}
            unique_docs = list(all_docs_map.values())
            
            print(f"   pool de candidats : {len(vector_docs)} vecteurs + {len(keyword_docs)} mots-clés -> {len(unique_docs)} uniques")
            
            print("   --- Scores Reranker (Top 5 avant tri final) ---")
            temp_rerank = self._rerank(query, unique_docs, top_k=50)
            for i in unique_docs:
                print(f"  avant rerank 📄 {i.article_number} : {i.score:.4f}")
            for doc in temp_rerank[:5]:
                print(f"   📄 {doc.article_number} : {doc.score:.4f}")
            
            return temp_rerank[:3]
            
        return []

    def generate(self, query: str, sources: List[Source]) -> str:
        client = self.get_openai()
        context_text = "\n\n".join([f"--- ARTICLE {s.article_number} ---\n{s.content}" for s in sources])
        
        system_prompt = (
            "Tu es un assistant juridique expert en droit de la consommation."
            "Ta mission est de répondre à la question de l'utilisateur en utilisant EXCLUSIVEMENT les articles de loi fournis ci-dessous."
            "Si les articles ne contiennent pas de quoi répondre, dis : 'Désolé, les articles juridiques disponibles ne couvrent pas ce cas spécifique.'."
            "Ne répète jamais le contexte. Sois concis et pédagogique."
            "Répond uniquement au question relatives au droit de la consommation. Tout autre sujet est hors de ton domaine."
        )
        user_message = f"ARTICLES DE LOI DISPONIBLES :\n{context_text}\n\nQUESTION DE L'UTILISATEUR :\n{query}"
        try:
            print("💬 Envoi à l'IA pour génération de réponse...", flush=True)
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_message}],
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"Erreur IA : {e}"