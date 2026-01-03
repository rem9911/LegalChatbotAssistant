# app/api/chat.py
from fastapi import APIRouter, HTTPException
from app.models.schemas import ChatRequest, ChatResponse
import time

router = APIRouter()

# ✅ NE PAS INSTANCIER rag ICI
# rag = RagEngine()  # ❌ REMOVE THIS

@router.post("/message", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    # ✅ INSTANCIE SEULEMENT AU MOMENT DE L'APPEL
    from app.rag.rag_engine import RagEngine
    rag = RagEngine()
    
    start = time.time()

    print(f"📩 Question reçue : {request.query}")
    relevant_docs = rag.retrieve(request.query)

    if not relevant_docs:
        return ChatResponse(
            answer="Désolé, je n'ai trouvé aucun texte de loi correspondant dans ma base.",
            sources=[],
            processing_time=time.time() - start
        )

    ai_answer = rag.generate(request.query, relevant_docs)

    return ChatResponse(
        answer=ai_answer, 
        sources=relevant_docs,
        processing_time=time.time() - start
    )
