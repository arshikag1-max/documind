import sys
from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from app.rag import ask_question, process_document, extract_text_from_pdf,get_document_list, set_active_document

sys.path.append(".")
load_dotenv()

app = FastAPI(title="DocuMind")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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

    num_chunks = process_document(text, file.filename)
    return {"filename": file.filename, "chunks_created": num_chunks}

@app.get("/documents")
def list_documents():
    return {"documents": get_document_list()}


class SwitchRequest(BaseModel):
    filename: str


@app.post("/switch-document")
def switch_document(request: SwitchRequest):
    success = set_active_document(request.filename)
    return {"success": success}

