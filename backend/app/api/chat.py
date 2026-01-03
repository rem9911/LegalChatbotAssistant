from fastapi import APIRouter, HTTPException
from app.models.schemas import ChatRequest, ChatResponse
from app.rag.rag_engine import RagEngine
import time

router = APIRouter()
rag = RagEngine()

@router.post("/message", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    start = time.time()
    
    # 1. RETRIEVAL : On cherche les documents
    print(f"📩 Question reçue : {request.query}")
    relevant_docs = rag.retrieve(request.query)
    
    if not relevant_docs:
        return ChatResponse(
            answer="Désolé, je n'ai trouvé aucun texte de loi correspondant dans ma base.",
            sources=[],
            processing_time=time.time() - start
        )

    # 2. GENERATION (Simulée pour l'instant)
    # C'est ici qu'on branchera Mistral ou GPT-4 tout à l'heure.
    # Pour le moment, on renvoie une réponse type pour valider le flux.
    
    context_text = "\n".join([f"- Art {d.article_number}: {d.content}" for d in relevant_docs])
    
    fake_answer = (
        f"D'après les textes trouvés (Art. {relevant_docs[0].article_number}), "
        "voici les éléments juridiques..."
    )

    return ChatResponse(
        answer=fake_answer, # On remplacera ça par le LLM
        sources=relevant_docs,
        processing_time=time.time() - start
    )