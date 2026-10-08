import sys
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

sys.path.append(".")
from app.config import VECTOR_DB, TOP_K, LLM_PROVIDER
from app.vectorstore import get_matching_chunks
from app.llm import ask_llm

load_dotenv()

# Document padhna aur chunking
file = open("docs/sample_data/notes.txt", "r", encoding="utf-8")
text = file.read()
file.close()

words = text.split()
chunk_size = 40
overlap = 10
chunks = []
start = 0

while start < len(words):
    end = start + chunk_size
    chunk_words = words[start:end]
    chunk_text = " ".join(chunk_words)
    chunks.append(chunk_text)
    start = start + chunk_size - overlap

model = SentenceTransformer("all-MiniLM-L6-v2")
chunk_embeddings = model.encode(chunks)


def ask_question(query):
    query_embedding = model.encode(query)
    matched_chunks = get_matching_chunks(VECTOR_DB, chunks, chunk_embeddings, query_embedding, TOP_K)

    context = ""
    for i in range(len(matched_chunks)):
        context = context + matched_chunks[i] + "\n\n"

    prompt = """Answer the question using ONLY the context below.
If the answer is not in the context, say "I don't know based on the documents."

Context:
""" + context + """

Question: """ + query + """
Answer:"""

    return ask_llm(LLM_PROVIDER, prompt)


print("Vector DB:", VECTOR_DB, "| LLM:", LLM_PROVIDER)
print(ask_question("How many paid leaves do employees get?"))