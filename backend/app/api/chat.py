# app/api/chat.py
import time
from fastapi import APIRouter, HTTPException
from app.models.schemas import ChatRequest, ChatResponse, ChatResponseResult

router = APIRouter()

@router.post("/message", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    from app.rag.rag_engine import RagEngine
    # Using Singleton
    rag = RagEngine.get_instance()
    
    # --- COMPARISON LOGIC ---
    if request.mode == "compare":
        print("⚔️ COMPARISON Mode activated")
        start_global = time.time()

        # 1. Naive Pipeline
        t0 = time.time()
        docs_naive = rag.retrieve(request.query, mode="naive")
        ans_naive = rag.generate(request.query, docs_naive)
        res_naive = ChatResponseResult(
            answer=ans_naive,
            sources=docs_naive,
            processing_time=time.time() - t0
        )

        # 2. Advanced Pipeline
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

    # --- CLASSIC LOGIC (Naive or Advanced) ---
    else:
        start = time.time()
        relevant_docs = rag.retrieve(request.query, mode=request.mode)
        ai_answer = rag.generate(request.query, relevant_docs)
        
        return ChatResponse(
            answer=ai_answer, 
            sources=relevant_docs,
            processing_time=time.time() - start
        )

# # --- STREAMING ENDPOINT ---
# @router.post("/stream")
# async def stream_endpoint(request: ChatRequest):
#     from fastapi.responses import StreamingResponse
#     from app.rag.rag_engine import RagEngine
#     import json
    
#     rag = RagEngine.get_instance()
    
#     def generate_sse():
#         start = time.time()
        
#         # 1. Retrieve sources
#         relevant_docs = rag.retrieve(request.query, mode=request.mode)
        
#         # 2. Send sources as first SSE event
#         sources_data = [
#             {"article_number": s.article_number, "score": s.score, "content": s.content[:200] + "..."}
#             for s in relevant_docs
#         ]
#         yield f"event: sources\ndata: {json.dumps(sources_data)}\n\n"
        
#         # 3. Stream AI response tokens
#         for token in rag.generate_stream(request.query, relevant_docs):
#             yield f"event: token\ndata: {json.dumps({'token': token})}\n\n"
        
#         # 4. Send completion event
#         yield f"event: done\ndata: {json.dumps({'processing_time': time.time() - start})}\n\n"
    
#     return StreamingResponse(
#         generate_sse(),
#         media_type="text/event-stream",
#         headers={
#             "Cache-Control": "no-cache",
#             "Connection": "keep-alive",
#             "X-Accel-Buffering": "no"
#         }
#     )