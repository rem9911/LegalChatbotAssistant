-- backend/scripts/init.sql

-- 1. Activation des extensions (CRUCIAL)
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS unaccent; -- Pour ignorer les accents (recherche mot-clé)

-- 2. Création de la table principale
CREATE TABLE IF NOT EXISTS legal_articles (
    id SERIAL PRIMARY KEY,
    
    -- Identifiants juridiques
    code_source VARCHAR(100) NOT NULL, -- ex: "Code de la Consommation"
    article_number VARCHAR(50) NOT NULL, -- ex: "L217-3"
    
    -- Contenu textuel
    content TEXT NOT NULL,
    
    -- Métadonnées (JSONB pour flexibilité : livre, titre, url...)
    metadata JSONB NOT NULL DEFAULT '{}',
    
    -- Embedding (Vecteur)
    -- On prévoit 1024 dimensions (compatible avec BGE-M3, le modèle SOTA actuel)
    embedding vector(1024),
    
    -- Timestamps pour le suivi
    created_at TIMESTAMP DEFAULT NOW(),
    
    -- Contrainte d'unicité (pour éviter les doublons lors des mises à jour)
    UNIQUE(code_source, article_number)
);

-- 3. Index Vectoriel HNSW (Pour la performance RAG)
-- Permet de trouver les voisins sans scanner toute la table
CREATE INDEX IF NOT EXISTS legal_articles_embedding_idx 
ON legal_articles 
USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);

-- 4. Index Full-Text Search (Pour la recherche par mots-clés)
-- Utile si l'utilisateur cherche "Article 1240" spécifiquement
CREATE INDEX IF NOT EXISTS legal_articles_fts_idx 
ON legal_articles 
USING GIN (to_tsvector('french', content));