# app/api/chat.py
from fastapi import APIRouter, HTTPException
from app.models.schemas import ChatRequest, ChatResponse
import time

router = APIRouter()

# ✅ NE PAS INSTANCIER rag ICI
# rag = RagEngine()  # ❌ REMOVE THIS

@router.post("/message", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    # Lazy Import
    from app.rag.rag_engine import RagEngine
    rag = RagEngine()
    
    start = time.time()
    
    # ON PASSE LE MODE ICI (naive ou advanced)
    relevant_docs = rag.retrieve(request.query, mode=request.mode)
    
    if not relevant_docs:
        # ... gestion erreur ...
        pass # (Garde ton code existant ici)

    ai_answer = rag.generate(request.query, relevant_docs)

    return ChatResponse(
        answer=ai_answer, 
        sources=relevant_docs,
        processing_time=time.time() - start
    )
