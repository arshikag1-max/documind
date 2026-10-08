import os
import chromadb
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from openai import OpenAI

load_dotenv()

# Step 1: Document padhna
file = open("docs/sample_data/notes.txt", "r", encoding="utf-8")
text = file.read()
file.close()

words = text.split()

# Step 2: Chunks banana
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

print("Total chunks:", len(chunks))

# Step 3: Embedding model aur Chroma
model = SentenceTransformer("all-MiniLM-L6-v2")
client = chromadb.PersistentClient(path="data/chroma_demo")
collection = client.get_or_create_collection(name="notes")

# Step 4: Chunks ko Chroma me daalna (agar pehle se nahi hain)
existing = collection.count()
if existing == 0:
    chunk_embeddings = model.encode(chunks).tolist()
    chunk_ids = []
    for i in range(len(chunks)):
        chunk_ids.append("chunk_" + str(i))
    collection.add(ids=chunk_ids, embeddings=chunk_embeddings, documents=chunks)
    print("Chunks database me daal diye.")
else:
    print("Chunks pehle se database me hain, dobara nahi daale.")

# Step 5: User ka sawaal
query = "How many paid leaves do employees get?"

# Step 6: Chroma se matching chunks dhundhna
query_embedding = model.encode([query]).tolist()
results = collection.query(query_embeddings=query_embedding, n_results=2)
matched_chunks = results["documents"][0]

print("\nMatched chunks:")
for i in range(len(matched_chunks)):
    print("-", matched_chunks[i])

# Step 7: Chunks ko ek context string me jodna
context = ""
for i in range(len(matched_chunks)):
    context = context + matched_chunks[i] + "\n\n"

# Step 8: LLM ko prompt banana
prompt = """Answer the question using ONLY the context below.
If the answer is not in the context, say "I don't know based on the documents."

Context:
""" + context + """

Question: """ + query + """
Answer:"""

# Step 9: Gemini ko call karna
client_llm = OpenAI(
    api_key=os.getenv("GEMINI_API_KEY"),
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
)

response = client_llm.chat.completions.create(
    model="gemini-3.6-flash",
    messages=[
        {"role": "system", "content": "You are a helpful assistant that answers from the given context only."},
        {"role": "user", "content": prompt},
    ],
    temperature=0,
)

print("\nQuestion:", query)
print("Answer:", response.choices[0].message.content)