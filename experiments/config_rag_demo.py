import os
import sys
import numpy as np
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from openai import OpenAI

sys.path.append(".")
from app.config import VECTOR_DB, TOP_K
from app.vectorstore import get_matching_chunks

load_dotenv()

# Document padhna aur chunking (same as pehle)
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

client_llm = OpenAI(
    api_key=os.getenv("GEMINI_API_KEY"),
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
)


def ask_question(query):
    query_embedding = model.encode(query)

    # Yahan config ke hisab se Chroma ya FAISS use hoga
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

    response = client_llm.chat.completions.create(
        model="gemini-3.6-flash",
        messages=[
            {"role": "system", "content": "You are a helpful assistant that answers from the given context only."},
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )

    return response.choices[0].message.content


print("Using vector DB:", VECTOR_DB)
print(ask_question("How many paid leaves do employees get?"))