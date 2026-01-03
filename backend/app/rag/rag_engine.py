import os
import time
from typing import List
import psycopg2
from sentence_transformers import SentenceTransformer
from app.models.schemas import Source

# Configuration (Toujours la même)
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

    @classmethod
    def get_model(cls):
        """Charge le modèle une seule fois (Singleton)"""
        if cls._model is None:
            print("🔄 Chargement du modèle BGE-M3 dans l'API...", flush=True)
            cls._model = SentenceTransformer(MODEL_NAME)
        return cls._model

    def retrieve(self, query: str, top_k: int = 3) -> List[Source]:
        """
        Recherche les articles les plus pertinents pour la question.
        """
        start_time = time.time()
        
        # 1. Vectorisation
        model = self.get_model()
        query_vector = model.encode(query).tolist()

        # 2. Recherche SQL
        sources = []
        try:
            conn = psycopg2.connect(**DB_CONFIG)
            cur = conn.cursor()
            
            # Recherche sémantique (Cosine Similarity)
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
            
        print(f"⚡ Recherche terminée en {time.time() - start_time:.2f}s")
        return sources