# backend/app/models/schemas.py
from pydantic import BaseModel
from typing import List, Optional, Dict

class Metadata(BaseModel):
    theme: Optional[str] = None
    type: Optional[str] = None

class Source(BaseModel):
    article_number: str
    content: str
    metadata: Metadata
    score: float

class ChatRequest(BaseModel):
    query: str
    mode: str = "advanced"  # naive, advanced, ou compare

# Nouvelle classe pour stocker le résultat d'un seul pipeline
class ChatResponseResult(BaseModel):
    answer: str
    sources: List[Source]
    processing_time: float

# La réponse principale devient flexible
class ChatResponse(BaseModel):
    # Pour les modes simples (Naive / Advanced)
    answer: Optional[str] = None
    sources: Optional[List[Source]] = None
    processing_time: Optional[float] = None
    
    # Pour le mode "Compare" (contient deux résultats)
    comparison: Optional[Dict[str, ChatResponseResult]] = None