import os
import time
from typing import List
import psycopg2
from app.models.schemas import Source
import math

# Configuration
DB_HOST = os.getenv("POSTGRES_HOST", "legal-ai-db")
DB_CONFIG = {
    "dbname": "legal_ai",
    "user": "legal_user",
    "password": "legal_pass_dev",
    "host": DB_HOST,
    "port": "5432"
}

# Modèle d'embedding (Rapide / Recherche)
EMBEDDING_MODEL = "BAAI/bge-m3"
# Modèle de reranking (Précis / Tri)
RERANKING_MODEL = "BAAI/bge-reranker-base"

class RagEngine:
    _embedder = None
    _reranker = None
    _openai = None

    # --- LAZY LOADING DES MODÈLES ---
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
            # CrossEncoder est différent de SentenceTransformer standard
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

    # --- MÉTHODES DE RECHERCHE ---

    def _vector_search(self, query_vector, limit=10):
        """Recherche sémantique pure (PGVector)"""
        results = []
        try:
            conn = psycopg2.connect(**DB_CONFIG)
            cur = conn.cursor()
            sql = """
                SELECT article_number, content, metadata, 1 - (embedding <=> %s::vector) as score
                FROM legal_articles
                ORDER BY embedding <=> %s::vector
                LIMIT %s;
            """
            cur.execute(sql, (query_vector, query_vector, limit))
            for row in cur.fetchall():
                results.append(Source(
                    article_number=row[0], content=row[1], metadata=row[2], score=float(row[3])
                ))
            cur.close(); conn.close()
        except Exception as e:
            print(f"❌ Erreur Vector: {e}")
        return results

    def _keyword_search(self, query_text, limit=10):
        """Recherche par mots-clés (Postgres TSVector)"""
        results = []
        try:
            conn = psycopg2.connect(**DB_CONFIG)
            cur = conn.cursor()
            # ts_rank_cd donne un score de pertinence textuelle
            sql = """
                SELECT article_number, content, metadata, ts_rank_cd(content_search, query) as score
                FROM legal_articles, plainto_tsquery('french', %s) query
                WHERE content_search @@ query
                ORDER BY score DESC
                LIMIT %s;
            """
            cur.execute(sql, (query_text, limit))
            for row in cur.fetchall():
                results.append(Source(
                    article_number=row[0], content=row[1], metadata=row[2], score=float(row[3])
                ))
            cur.close(); conn.close()
        except Exception as e:
            print(f"❌ Erreur Keyword: {e}")
        return results

    def _rerank(self, query: str, sources: List[Source], top_k=3) -> List[Source]:
        """Le juge suprême : réordonne les candidats"""
        if not sources:
            return []
            
        reranker = self.get_reranker()
        
        # Le CrossEncoder veut des paires [Question, Texte]
        pairs = [[query, doc.content] for doc in sources]
        raw_scores = reranker.predict(pairs)

        # On met à jour les scores et on trie
        for i, doc in enumerate(sources):
            sigmoid_score = 1 / (1 + math.exp(-raw_scores[i]))
            doc.score = float(sigmoid_score)
        
        # Tri décroissant par nouveau score
        ranked_sources = sorted(sources, key=lambda x: x.score, reverse=True)
        return ranked_sources[:top_k]

    # --- POINT D'ENTRÉE PRINCIPAL ---

    def retrieve(self, query: str, mode: str = "advanced") -> List[Source]:
        print(f"🔎 Recherche en mode: {mode.upper()}")
        
        # 1. Vector Search (Toujours utile)
        embedder = self.get_embedder()
        query_vector = embedder.encode(query).tolist()
        
        if mode == "naive":
            # Mode simple : Juste les vecteurs, pas de rerank
            return self._vector_search(query_vector, limit=3)
        
        elif mode == "advanced":
            # 1. Hybrid Retrieval (Broad Recall)
            # On prend large (top 10 vecteurs + top 10 mots-clés)
            vector_docs = self._vector_search(query_vector, limit=10)
            keyword_docs = self._keyword_search(query, limit=10)
            
            # 2. Deduplication (Fusion)
            # On utilise un dictionnaire pour éviter les doublons (clé = article_number)
            all_docs_map = {doc.article_number: doc for doc in vector_docs + keyword_docs}
            unique_docs = list(all_docs_map.values())
            
            print(f"   pool de candidats : {len(vector_docs)} vecteurs + {len(keyword_docs)} mots-clés -> {len(unique_docs)} uniques")

            # 3. Reranking (Precision)
            final_docs = self._rerank(query, unique_docs, top_k=3)
            return final_docs
            
        return []

    def generate(self, query: str, sources: List[Source]) -> str:
        # ... (Le code de génération OpenAI reste identique) ...
        client = self.get_openai()
        context_text = "\n\n".join([f"--- ARTICLE {s.article_number} ---\n{s.content}" for s in sources])
        system_prompt = "Tu es un assistant juridique. Réponds uniquement avec le contexte."
        user_message = f"CONTEXTE:\n{context_text}\n\nQUESTION:\n{query}"
        
        try:
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_message}],
                temperature=0.0,
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"Erreur IA : {e}"