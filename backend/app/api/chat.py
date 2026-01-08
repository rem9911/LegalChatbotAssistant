# # app/api/chat.py
# from fastapi import APIRouter, HTTPException
# from app.models.schemas import ChatRequest, ChatResponse
# import time

# router = APIRouter()

# # ✅ NE PAS INSTANCIER rag ICI
# # rag = RagEngine()  # ❌ REMOVE THIS

# @router.post("/message", response_model=ChatResponse)
# async def chat_endpoint(request: ChatRequest):
#     # Lazy Import
#     from app.rag.rag_engine import RagEngine
#     rag = RagEngine()
    
#     start = time.time()
    
#     # ON PASSE LE MODE ICI (naive ou advanced)
#     relevant_docs = rag.retrieve(request.query, mode=request.mode)
    
#     if not relevant_docs:
#         # ... gestion erreur ...
#         pass # (Garde ton code existant ici)

#     ai_answer = rag.generate(request.query, relevant_docs)

#     return ChatResponse(
#         answer=ai_answer, 
#         sources=relevant_docs,
#         processing_time=time.time() - start
#     )

import time
from fastapi import APIRouter, HTTPException
from app.models.schemas import ChatRequest, ChatResponse, ChatResponseResult

router = APIRouter()

@router.post("/message", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    from app.rag.rag_engine import RagEngine
    rag = RagEngine()
    
    # --- LOGIQUE COMPARATIVE ---
    if request.mode == "compare":
        print("⚔️ Mode COMPARISON activé")
        start_global = time.time()

        # 1. Pipeline Naïf
        t0 = time.time()
        docs_naive = rag.retrieve(request.query, mode="naive")
        ans_naive = rag.generate(request.query, docs_naive)
        res_naive = ChatResponseResult(
            answer=ans_naive,
            sources=docs_naive,
            processing_time=time.time() - t0
        )

        # 2. Pipeline Avancé
        t1 = time.time()
        docs_adv = rag.retrieve(request.query, mode="advanced")
        ans_adv = rag.generate(request.query, docs_adv)
        res_adv = ChatResponseResult(
            answer=ans_adv,
            sources=docs_adv,
            processing_time=time.time() - t1
        )

        return ChatResponse(
            comparison={
                "naive": res_naive,
                "advanced": res_adv
            },
            processing_time=time.time() - start_global
        )

    # --- LOGIQUE CLASSIQUE (Naive ou Advanced) ---
    else:
        start = time.time()
        relevant_docs = rag.retrieve(request.query, mode=request.mode)
        ai_answer = rag.generate(request.query, relevant_docs)
        
        return ChatResponse(
            answer=ai_answer, 
            sources=relevant_docs,
            processing_time=time.time() - start
        )