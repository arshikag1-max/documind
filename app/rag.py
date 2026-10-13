import sys
from sentence_transformers import SentenceTransformer

sys.path.append(".")
from app.config import VECTOR_DB, TOP_K, LLM_PROVIDER
from app.vectorstore import get_matching_chunks
from app.llm import ask_llm

model = SentenceTransformer("all-MiniLM-L6-v2")

# Ab ek dictionary, jisme har document ka naam -> uske chunks aur embeddings
documents = {}
active_document = None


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


def process_document(text, filename):
    global active_document
    chunks = chunk_text(text)
    embeddings = model.encode(chunks)
    documents[filename] = {"chunks": chunks, "embeddings": embeddings}
    active_document = filename
    return len(chunks)


def set_active_document(filename):
    global active_document
    if filename in documents:
        active_document = filename
        return True
    return False


def get_document_list():
    return list(documents.keys())


def ask_question(query):
    if active_document is None or active_document not in documents:
        return "Please upload a document first.", []

    chunks = documents[active_document]["chunks"]
    embeddings = documents[active_document]["embeddings"]

    query_embedding = model.encode(query)
    matched_chunks = get_matching_chunks(VECTOR_DB, chunks, embeddings, query_embedding, TOP_K)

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


# Default document load karo (demo ke liye)
default_file = open("docs/sample_data/notes.txt", "r", encoding="utf-8")
default_text = default_file.read()
default_file.close()
process_document(default_text, "HR_Policy.pdf")