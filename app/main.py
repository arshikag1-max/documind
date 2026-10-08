import sys
from dotenv import load_dotenv
from fastapi import FastAPI
from pydantic import BaseModel

sys.path.append(".")
load_dotenv()

from app.rag import ask_question

app = FastAPI(title="DocuMind")


class AskRequest(BaseModel):
    question: str


@app.get("/")
def home():
    return {"message": "DocuMind API is running"}


@app.post("/ask")
def ask(request: AskRequest):
    answer, sources = ask_question(request.question)
    return {"question": request.question, "answer": answer, "sources": sources}