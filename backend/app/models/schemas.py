from pydantic import BaseModel
from typing import List, Optional, Dict

# --- Ce que l'utilisateur envoie ---
class ChatRequest(BaseModel):
    query: str
    mode: str = "advanced"  # "naive" ou "advanced" pour plus tard

# --- Ce que l'API répond ---
class Source(BaseModel):
    article_number: str
    content: str
    score: float
    metadata: Dict = {}

class ChatResponse(BaseModel):
    answer: str             # La réponse générée par l'IA
    sources: List[Source]   # Les preuves juridiques utilisées
    processing_time: float