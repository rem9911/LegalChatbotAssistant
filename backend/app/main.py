# backend/app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import chat
import os

# Fix Tokenizers parallélisme (Indispensable pour Docker/Mac)
os.environ["TOKENIZERS_PARALLELISM"] = "false"

app = FastAPI(title="Legal AI Chatbot API")

# Autoriser Angular (localhost:4200) à nous parler
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # On met "*" pour le dev, on restreindra plus tard
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# On branche les routes
app.include_router(chat.router, prefix="/api")

@app.get("/")
async def root():
    return {"status": "Legal AI API is running 🚀"}