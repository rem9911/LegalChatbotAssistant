import os
import sys
import psycopg2
from sentence_transformers import SentenceTransformer

# Désactivation parallélisme (Fix Mac/Docker)
os.environ["TOKENIZERS_PARALLELISM"] = "false"

# Config DB (Docker)
DB_HOST = os.getenv("POSTGRES_HOST", "legal-ai-db")
DB_CONFIG = {
    "dbname": "legal_ai",
    "user": "legal_user",
    "password": "legal_pass_dev",
    "host": DB_HOST,
    "port": "5432"
}

MODEL_NAME = "BAAI/bge-m3"

def search(query: str):
    print(f"\n🕵️‍♀️ QUESTION : '{query}'")
    
    # 1. Chargement modèle (rapide car déjà en cache)
    print("   Vectorisation de la question...", end="\r")
    model = SentenceTransformer(MODEL_NAME)
    query_vector = model.encode(query).tolist()
    
    # 2. Connexion DB
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
    except Exception as e:
        print(f"❌ Erreur DB: {e}")
        return

    # 3. Requête SQL Vectorielle (Le cœur du RAG)
    # L'opérateur <=> calcule la "distance cosinus".
    # Plus la distance est petite, plus c'est proche.
    # On fait (1 - distance) pour avoir un score de similarité (1 = parfait, 0 = nul).
    sql = """
        SELECT 
            article_number, 
            content, 
            1 - (embedding <=> %s::vector) as similarity
        FROM legal_articles
        ORDER BY embedding <=> %s::vector
        LIMIT 3;
    """
    
    cur.execute(sql, (query_vector, query_vector))
    results = cur.fetchall()
    
    print(f"✅ RÉSULTATS TROUVÉS ({len(results)}) :\n")
    
    for rank, (article_num, content, score) in enumerate(results, 1):
        # On coupe le texte pour l'affichage
        snippet = content[:150].replace("\n", " ") + "..."
        print(f"   #{rank} [Score: {score:.4f}] - Art. {article_num}")
        print(f"       📝 {snippet}\n")

    cur.close()
    conn.close()

if __name__ == "__main__":
    # Test avec une question qui n'utilise PAS le mot "rétractation"
    # L'article L221-18 devrait sortir en premier
    search("J'ai acheté un truc sur internet mais j'ai changé d'avis, combien de temps j'ai ?")