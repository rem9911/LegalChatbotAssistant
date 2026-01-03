import os
import time
from typing import List
import psycopg2
# ✅ ON IMPORTE SEULEMENT LES PETITS TRUCS ICI
from app.models.schemas import Source

# ❌ ON N'IMPORTE SURTOUT PAS SENTENCE_TRANSFORMERS NI OPENAI ICI
# Sinon le Mac M2 crashe au démarrage (Errno 35).

# Configuration
DB_HOST = os.getenv("POSTGRES_HOST", "legal-ai-db")
DB_CONFIG = {
    "dbname": "legal_ai",
    "user": "legal_user",
    "password": "legal_pass_dev",
    "host": DB_HOST,
    "port": "5432"
}
MODEL_NAME = "BAAI/bge-m3"

class RagEngine:
    _model = None
    _openai = None

    @classmethod
    def get_model(cls):
        if cls._model is None:
            print("🔄 Chargement du modèle Embedding (Lazy)...", flush=True)
            # ✅ L'IMPORT SE FAIT ICI, QUAND LE SERVEUR EST DÉJÀ LANCÉ
            from sentence_transformers import SentenceTransformer
            cls._model = SentenceTransformer(MODEL_NAME)
        return cls._model

    @classmethod
    def get_openai(cls):
        if cls._openai is None:
            # ✅ IDEM POUR OPENAI
            from openai import OpenAI
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key:
                raise ValueError("❌ La clé OPENAI_API_KEY est manquante !")
            cls._openai = OpenAI(api_key=api_key)
        return cls._openai

    def retrieve(self, query: str, top_k: int = 3) -> List[Source]:
        start_time = time.time()
        
        # C'est cette ligne qui déclenchera l'import au 1er appel
        model = self.get_model()
        query_vector = model.encode(query).tolist()
        
        sources = []
        try:
            conn = psycopg2.connect(**DB_CONFIG)
            cur = conn.cursor()
            sql = """
                SELECT article_number, content, metadata, 1 - (embedding <=> %s::vector) as score
                FROM legal_articles
                ORDER BY embedding <=> %s::vector
                LIMIT %s;
            """
            cur.execute(sql, (query_vector, query_vector, top_k))
            results = cur.fetchall()
            for row in results:
                sources.append(Source(
                    article_number=row[0],
                    content=row[1],
                    metadata=row[2],
                    score=float(row[3])
                ))
            cur.close()
            conn.close()
        except Exception as e:
            print(f"❌ Erreur DB: {e}")
        return sources

    def generate(self, query: str, sources: List[Source]) -> str:
        client = self.get_openai()
        
        context_text = "\n\n".join([
            f"--- ARTICLE {s.article_number} ---\n{s.content}" 
            for s in sources
        ])

        system_prompt = """
        Tu es un assistant juridique expert en droit français.
        Réponds en te basant uniquement sur le contexte fourni.
        """

        user_message = f"CONTEXTE:\n{context_text}\n\nQUESTION:\n{query}"

        try:
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message}
                ],
                temperature=0.0,
            )
            return response.choices[0].message.content
        except Exception as e:
            return f"Erreur IA : {e}"