import os

# --- FIX CRITIQUE POUR MAC M1/M2/M3 ---
# Désactive le parallélisme des tokenizers qui fait planter le script
os.environ["TOKENIZERS_PARALLELISM"] = "false"
# --------------------------------------

import json
import sys
import psycopg2
from psycopg2.extras import Json

print("⏳ Démarrage de l'ingestion...", flush=True)

# Configuration Hybride (Local ou Docker)
# Si on est dans Docker, on utilise le nom du service "db" ou "postgres"
DB_HOST = os.getenv("POSTGRES_HOST", "legal-ai-db") 
# Note: "legal-ai-db" est le container_name dans ton docker-compose. 
# Docker résout automatiquement ce nom.

DB_CONFIG = {
    "dbname": "legal_ai",       
    "user": "legal_user",       
    "password": "legal_pass_dev", 
    "host": DB_HOST, 
    "port": "5432"
}

from sentence_transformers import SentenceTransformer

DATA_FILE = "/data/code_consommation_sample.json"
# On utilise un chemin absolu si on est dans Docker pour éviter les erreurs de path
if not os.path.exists(DATA_FILE):
    # On tente le chemin relatif depuis la racine du projet
    DATA_FILE = "data/code_consommation_sample.json"
    
    # Si toujours pas là, on tente depuis le dossier backend
    if not os.path.exists(DATA_FILE):
        DATA_FILE = "../data/code_consommation_sample.json"

MODEL_NAME = "BAAI/bge-m3" 

def ingest_data():
    print(f"🔌 Connexion à la DB sur l'hôte : {DB_HOST}...", flush=True)
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
        print("✅ Connecté à la base de données.", flush=True)
    except Exception as e:
        print(f"❌ Erreur connexion DB: {e}")
        print("💡 Astuce : Si tu es en local, remplace DB_HOST par 'localhost'. Si tu es dans Docker, c'est automatique.")
        return

    print(f"⬇️ Chargement du modèle {MODEL_NAME}...", flush=True)
    model = SentenceTransformer(MODEL_NAME)
    print("✅ Modèle chargé.", flush=True)

    # Lecture du fichier
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            articles = json.load(f)
        print(f"📄 Fichier chargé : {len(articles)} articles trouvés.")
    except FileNotFoundError:
        print(f"❌ Fichier non trouvé : {DATA_FILE}")
        return

    # Ingestion
    inserted = 0
    for art in articles:
        print(f"   Traitement {art.get('article')}...", end="\r", flush=True)
        vector = model.encode(art.get("text")).tolist()
        
        try:
            cur.execute("""
                INSERT INTO legal_articles 
                (code_source, article_number, content, metadata, embedding)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (code_source, article_number) 
                DO UPDATE SET content = EXCLUDED.content, embedding = EXCLUDED.embedding;
            """, (art.get("code"), art.get("article"), art.get("text"), Json(art.get("metadata", {})), vector))
            inserted += 1
        except Exception as e:
            print(f"\n❌ Erreur SQL : {e}")
            conn.rollback()
            continue
    
    conn.commit()
    cur.close()
    conn.close()
    print(f"\n✨ SUCCÈS TOTAL : {inserted} articles ingérés via Docker !")

if __name__ == "__main__":
    ingest_data()