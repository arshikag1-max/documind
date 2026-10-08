import chromadb
from sentence_transformers import SentenceTransformer

# Step 1: Document padhna
file = open("docs/sample_data/notes.txt", "r", encoding="utf-8")
text = file.read()
file.close()

# Step 2: Text ko words me todna
words = text.split()
print("Total words:", len(words))

# Step 3: Chunks banana (simple loop se, 40 words ka ek chunk)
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

for i in range(len(chunks)):
    print("\n--- Chunk", i, "---")
    print(chunks[i])

# Step 4: Embedding model load karna
model = SentenceTransformer("all-MiniLM-L6-v2")

# Step 5: Chroma database banana
client = chromadb.PersistentClient(path="data/chroma_demo")
collection = client.get_or_create_collection(name="notes")

# Step 6: Har chunk ka embedding banana aur database me daalna
chunk_embeddings = model.encode(chunks).tolist()

chunk_ids = []
for i in range(len(chunks)):
    chunk_ids.append("chunk_" + str(i))

collection.add(
    ids=chunk_ids,
    embeddings=chunk_embeddings,
    documents=chunks,
)

print("\n", len(chunks), "chunks Chroma me store ho gaye.")

# Step 7: Sawaal poochna
query = "How many paid leaves do employees get?"
query_embedding = model.encode([query]).tolist()

results = collection.query(
    query_embeddings=query_embedding,
    n_results=2,
)

print("\nQuery:", query)
print("\nTop matching chunks:")

matched_chunks = results["documents"][0]
distances = results["distances"][0]

for i in range(len(matched_chunks)):
    print("\nDistance:", round(distances[i], 3))
    print(matched_chunks[i])