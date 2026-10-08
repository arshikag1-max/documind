import sys
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File
from pydantic import BaseModel
from app.rag import ask_question, process_document, extract_text_from_pdf

sys.path.append(".")
load_dotenv()

from app.rag import ask_question, process_document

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


@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    content = await file.read()

    if file.filename.endswith(".pdf"):
        text = extract_text_from_pdf(content)
    else:
        text = content.decode("utf-8")

    num_chunks = process_document(text)
    return {"filename": file.filename, "chunks_created": num_chunks}

