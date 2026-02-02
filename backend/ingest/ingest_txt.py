# import os
# import re
# import psycopg2
# from langchain_text_splitters import RecursiveCharacterTextSplitter 
# from sentence_transformers import SentenceTransformer

# # --- CONFIGURATION ---
# DB_HOST = os.getenv("POSTGRES_HOST", "192.168.1.3")
# DB_CONFIG = {
#     "dbname": "legal_ai",
#     "user": "legal_user",
#     "password": "legal_pass_dev",
#     "host": DB_HOST,
#     "port": "5432"
# }

# SOURCE_FILE = "data/code_consommation.txt" # ⚠️ Note le .txt
# EMBEDDING_MODEL = "Qwen/Qwen3-Embedding-0.6B"

# def get_existing_articles(cur):
#     """Récupère la liste de tous les articles déjà en base pour ne pas les refaire"""
#     try:
#         print("🔍 Vérification des articles déjà existants...")
#         cur.execute("SELECT article_number FROM legal_articles;")
#         results = cur.fetchall()
#         # On crée un Set (plus rapide pour la recherche)
#         existing = {row[0] for row in results}
#         print(f"   📊 {len(existing)} articles déjà en base.")
#         return existing
#     except psycopg2.errors.UndefinedTable:
#         # La table n'existe pas encore
#         return set()
#     except Exception as e:
#         print(f"⚠️ Impossible de lire les existants (La table est peut-être vide) : {e}")
#         return set()

# def clean_text(text):
#     """Nettoie le bruit spécifique au fichier TXT généré"""
#     # 1. Supprime le saut de page (le caractère bizarre )
#     text = text.replace('\x0c', '')
    
#     # 2. Supprime les pieds de page du type : 
#     # "Code de la consommation - Dernière modification le 08 janvier 2026..."
#     # On utilise un regex multilingue pour supprimer toute la ligne
#     text = re.sub(r"Code de la consommation - Dernière modification.*", "", text, flags=re.IGNORECASE)
    
#     return text

# def ingest_txt_incremental():
#     print(f"🚀 Démarrage de l'ingestion TXT Incrémentale vers {DB_HOST}...")

#     if not os.path.exists(SOURCE_FILE):
#         print(f"❌ Fichier introuvable : {SOURCE_FILE}")
#         print("💡 Astuce : Copie ton contenu dans ce fichier !")
#         return

#     # 1. Lecture du TXT
#     print(f"📂 Lecture du fichier texte...")
#     with open(SOURCE_FILE, 'r', encoding='utf-8') as f:
#         full_text = f.read()
    
#     # Nettoyage
#     full_text = clean_text(full_text)
#     print(f"   📝 Taille : {len(full_text)} caractères.")

#     # 2. Découpage
#     print("✂️ Découpage des articles...")
    
#     # On coupe sur "Article L" ou "Article R" ou "Article D" (Décrets)
#     # Ton extrait montre "Article L221-17", donc on gère avec ou sans espace après le L
#     text_splitter = RecursiveCharacterTextSplitter(
#         separators=[r"(?=\nArticle\s+[L|R|D])"], 
#         chunk_size=4000, 
#         chunk_overlap=0,
#         keep_separator=True,
#         is_separator_regex=True
#     )
    
#     split_docs = text_splitter.create_documents([full_text])
#     print(f"✅ {len(split_docs)} segments potentiels identifiés.")

#     # 3. Connexion DB & Récupération existants
#     try:
#         conn = psycopg2.connect(**DB_CONFIG)
#         cur = conn.cursor()
#     except Exception as e:
#         print(f"❌ Erreur connexion Pi : {e}")
#         return

#     # On crée la table SI elle n'existe pas (mais on ne DROP pas !)
#     create_sql = """
#     CREATE TABLE IF NOT EXISTS legal_articles (
#         id bigserial PRIMARY KEY,
#         article_number text,
#         content text,
#         metadata jsonb,
#         content_search tsvector,
#         code_source text,
#         embedding vector(1024)
#     );
#     """
#     conn.rollback() # Au cas où une transaction précédente a planté
#     cur.execute(create_sql)
#     conn.commit()

#     # Liste des articles déjà là pour éviter les doublons
#     existing_ids = get_existing_articles(cur)

#     # 4. Chargement Modèle (Uniquement si on a du travail)
#     # On charge le modèle seulement maintenant pour économiser la RAM si tout est déjà fait
#     model = None 

#     count_new = 0
#     count_skipped = 0

#     print("🌊 Traitement des données...")

#     for doc in split_docs:
#         content = doc.page_content.strip()
#         if len(content) < 10: continue

#         # Extraction ID (Adapté à ton format TXT)
#         # Ex: "Article L221-17" ou "Article L. 221-17"
#         header = content[:100]
#         match = re.search(r"Article\s+([L|R|D]\.?\s*\d+[-]?\d*[a-zA-Z]?)", header, re.IGNORECASE)
        
#         if match:
#             # Nettoyage : L. 221-17 -> L221-17
#             raw_num = match.group(1).replace(" ", "").replace(".", "").upper()
#             article_number = raw_num
#         else:
#             # Si pas d'ID, on ignore (car c'est probablement une intro ou une table des matières)
#             continue

#         # --- LOGIQUE INCRÉMENTALE ---
#         if article_number in existing_ids:
#             count_skipped += 1
#             # Petit log visuel tous les 100 skips pour montrer que ça avance
#             if count_skipped % 100 == 0:
#                 print(f"   ⏩ {count_skipped} articles ignorés (déjà présents)...", end='\r')
#             continue
#         # ----------------------------

#         # Si on arrive ici, c'est un NOUVEL article !
#         # On charge le modèle si ce n'est pas déjà fait
#         if model is None:
#             print(f"\n🧠 Chargement modèle {EMBEDDING_MODEL} (CPU)...")
#             model = SentenceTransformer(EMBEDDING_MODEL, trust_remote_code=True, device="cpu")

#         # Instruction pour améliorer la recherche (Tuning Qwen)
#         task_instruction = f"Instruct: Retrieve relevant legal passages for the following query\nQuery: {content}"
#         vector = model.encode(task_instruction).tolist()
        
#         sql = """
#             INSERT INTO legal_articles 
#             (article_number, content, metadata, embedding, content_search, code_source)
#             VALUES (%s, %s, %s, %s, to_tsvector('french', %s), %s);
#         """
#         cur.execute(sql, (
#             article_number, 
#             content, 
#             '{"source": "Code Consommation TXT"}', 
#             vector, 
#             content, 
#             "Code Consommation"
#         ))
        
#         # On ajoute à la liste locale pour éviter les doublons DANS le fichier lui-même
#         existing_ids.add(article_number)
#         count_new += 1
#         print(f"   💾 Ajouté : {article_number}")

#     conn.commit()
#     cur.close()
#     conn.close()
#     print(f"\n🎉 FINI ! {count_new} nouveaux articles ajoutés, {count_skipped} ignorés.")

# if __name__ == "__main__":
#     ingest_txt_incremental()
print('début des imports')
import os
import re
import psycopg2
print('import de sentence_transformers')
from sentence_transformers import SentenceTransformer
print('fin des imports')

# --- CONFIGURATION ---
DB_HOST = os.getenv("POSTGRES_HOST", "192.168.1.3")
DB_CONFIG = {
    "dbname": "legal_ai",
    "user": "legal_user",
    "password": "legal_pass_dev",
    "host": DB_HOST,
    "port": "5432"
}

SOURCE_FILE = "./data/code_consommation2.txt"
EMBEDDING_MODEL = "Qwen/Qwen3-Embedding-0.6B"

def clean_file_content(text):
    text = text.replace('\x0c', '')
    text = re.sub(
        r"Code de la consommation - Dernière modification.*", 
        "", 
        text, 
        flags=re.IGNORECASE
    )
    return text

def parse_articles_strict(full_text):
    # Regex
    pattern = re.compile(r"(?m)^\s*Article\s+(L|R|D)\.?\s*(\d+(?:-\d+)?(?:-\d+)?[a-zA-Z]*)")
    matches = list(pattern.finditer(full_text))
    articles = []
    print(f"   📊 {len(matches)} 'Article' found.")

    for i in range(len(matches)):
        # Beggining of current article
        start_index = matches[i].start()
        if i < len(matches) - 1:
            end_index = matches[i+1].start()
        else:
            end_index = len(full_text)
        raw_content = full_text[start_index:end_index].strip()
        
        # Clean number retrieval
        match = matches[i]
        type_art = match.group(1).upper() # L, R, D
        num_art = match.group(2).replace(" ", "").replace(".", "")
        article_number = f"{type_art}{num_art}"
        articles.append((article_number, raw_content))
        
    return articles

def ingest_strict():
    print(f"🚀 Démarrage de l'ingestion STRICTE vers {DB_HOST}...")

    # 1. Lecture
    if not os.path.exists(SOURCE_FILE):
        print(f"❌ Fichier introuvable : {SOURCE_FILE}")
        return

    with open(SOURCE_FILE, 'r', encoding='utf-8') as f:
        text = f.read()

    text = clean_file_content(text)
    print(f"   📝 Taille du fichier : {len(text)} caractères.")

    # 2. Découpage Manuel
    print("✂️ Découpage chirurgical en cours...")
    articles_data = parse_articles_strict(text)
    print(f"✅ {len(articles_data)} articles uniques extraits.")

    # 3. Connexion DB
    try:
        conn = psycopg2.connect(**DB_CONFIG)
        cur = conn.cursor()
    except Exception as e:
        print(f"❌ Erreur connexion Pi : {e}")
        return

    cur.execute("""
        CREATE TABLE IF NOT EXISTS legal_articles (
            id bigserial PRIMARY KEY,
            article_number text,
            content text,
            metadata jsonb,
            content_search tsvector,
            code_source text,
            embedding vector(1024)
        );
    """)
    cur.execute("SELECT article_number FROM legal_articles;")
    existing_ids = {row[0] for row in cur.fetchall()}
    articles_to_process = [a for a in articles_data if a[0] not in existing_ids]
    
    if not articles_to_process:
        print("🎉 Tous les articles sont déjà en base !")
        return

    print(f"Loading of Qwen Model (CPU) to process {len(articles_to_process)} articles...")
    model = SentenceTransformer(EMBEDDING_MODEL, trust_remote_code=True, device="cpu")
    
    print("Inserting...")
    count = 0
    BATCH_SIZE = 25  # Commit every 25 articles to save progress
    
    for article_number, content in articles_to_process:
        try:
            task_instruction = f"Instruct: Retrieve relevant legal passages for the following query\nQuery: {content}"
            vector = model.encode(task_instruction).tolist()
            
            sql = """
                INSERT INTO legal_articles 
                (article_number, content, metadata, embedding, content_search, code_source)
                VALUES (%s, %s, %s, %s, to_tsvector('french', %s), %s);
            """
            
            cur.execute(sql, (
                article_number, 
                content, 
                '{"source": "Code Consommation TXT Strict"}', 
                vector, 
                content, 
                "Code Consommation"
            ))
            
            count += 1
            
            # Commit in batches to save progress
            if count % BATCH_SIZE == 0:
                conn.commit()
                print(f"   💾 {count}/{len(articles_to_process)} articles committed...")
                
        except Exception as e:
            print(f"   ⚠️ Error on {article_number}: {e}")
            conn.rollback()
            continue

    conn.commit()
    cur.close()
    conn.close()
    print(f"\n✅ FINISHED! {count} articles inserted.")

if __name__ == "__main__":
    ingest_strict()