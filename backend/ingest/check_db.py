import psycopg2
import os

# Configuration (Doit matcher ton docker-compose)
# Note: Si tu lances ce script depuis ta machine (hors docker), use localhost.
DB_CONFIG = {
    "dbname": "legal_ai",       # ou la valeur de POSTGRES_DB
    "user": "legal_user",       # ou la valeur de POSTGRES_USER
    "password": "legal_pass_dev", # ou la valeur de POSTGRES_PASSWORD
    "host": "localhost",
    "port": "5432"
}

def check_connection():
    try:
        print("🔌 Tentative de connexion à PostgreSQL...")
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()

        # 1. Vérifier l'extension vector
        cur.execute("SELECT * FROM pg_extension WHERE extname = 'vector';")
        if cur.fetchone():
            print("✅ Extension 'pgvector' détectée.")
        else:
            print("❌ ERREUR: L'extension 'pgvector' n'est pas installée !")

        # 2. Vérifier la table
        cur.execute("""
            SELECT column_name, data_type 
            FROM information_schema.columns 
            WHERE table_name = 'legal_articles';
        """)
        columns = cur.fetchall()
        if columns:
            print(f"✅ Table 'legal_articles' trouvée avec {len(columns)} colonnes.")
            # Optionnel : Lister les colonnes pour vérifier
            # for col in columns: print(f"   - {col[0]} ({col[1]})")
        else:
            print("❌ ERREUR: La table 'legal_articles' n'existe pas !")

        # 3. Test d'insertion bidon (Smoke test)
        print("🧪 Test d'insertion d'une donnée factice...")
        cur.execute("""
            INSERT INTO legal_articles (code_source, article_number, content, metadata)
            VALUES ('TEST_CODE', 'TEST_001', 'Ceci est un test.', '{"test": true}')
            ON CONFLICT (code_source, article_number) DO NOTHING;
        """)
        conn.commit()
        print("✅ Insertion réussie !")

        cur.close()
        conn.close()
        print("\n🎉 TOUT EST OPÉRATIONNEL. L'INFRA EST PRÊTE.")

    except Exception as e:
        print(f"\n❌ ÉCHEC DE LA CONNEXION : {e}")
        print("Conseil : Vérifie que ton docker tourne (docker ps) et que les credentials matchent.")

if __name__ == "__main__":
    check_connection()