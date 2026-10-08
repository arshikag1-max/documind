import sys
from sentence_transformers import SentenceTransformer
from pypdf import PdfReader
import io

sys.path.append(".")
from app.config import VECTOR_DB, TOP_K, LLM_PROVIDER
from app.vectorstore import get_matching_chunks
from app.llm import ask_llm

model = SentenceTransformer("all-MiniLM-L6-v2")

# Ye global variables hain, jo upload hone par update hongi
current_chunks = []
current_embeddings = None


def chunk_text(text, chunk_size=40, overlap=10):
    words = text.split()
    chunks = []
    start = 0
    while start < len(words):
        end = start + chunk_size
        chunk_words = words[start:end]
        chunk_text_value = " ".join(chunk_words)
        chunks.append(chunk_text_value)
        start = start + chunk_size - overlap
    return chunks

def extract_text_from_pdf(file_bytes):
    reader = PdfReader(io.BytesIO(file_bytes))
    text = ""
    for page in reader.pages:
        text = text + page.extract_text() + "\n"
    return text

def process_document(text):
    global current_chunks, current_embeddings
    current_chunks = chunk_text(text)
    current_embeddings = model.encode(current_chunks)
    return len(current_chunks)


def ask_question(query):
    if len(current_chunks) == 0:
        return "Please upload a document first.", []

    query_embedding = model.encode(query)
    matched_chunks = get_matching_chunks(
        VECTOR_DB, current_chunks, current_embeddings, query_embedding, TOP_K
    )

    context = ""
    for i in range(len(matched_chunks)):
        context = context + matched_chunks[i] + "\n\n"

    prompt = """Answer the question using ONLY the context below.
If the answer is not in the context, say "I don't know based on the documents."

Context:
""" + context + """

Question: """ + query + """
Answer:"""

    answer = ask_llm(LLM_PROVIDER, prompt)
    return answer, matched_chunks


# Server start hote hi default document bhi load kar do (demo ke liye)
default_file = open("docs/sample_data/notes.txt", "r", encoding="utf-8")
default_text = default_file.read()
default_file.close()
process_document(default_text)