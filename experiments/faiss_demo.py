import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

# Step 1: Document padhna
file = open("docs/sample_data/notes.txt", "r", encoding="utf-8")
text = file.read()
file.close()

words = text.split()

# Step 2: Chunking (same as pehle)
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

# Step 3: Embeddings banana
model = SentenceTransformer("all-MiniLM-L6-v2")
chunk_embeddings = model.encode(chunks)
chunk_embeddings = np.array(chunk_embeddings).astype("float32")

print("Embeddings shape:", chunk_embeddings.shape)

# Step 4: FAISS index banana
dimension = chunk_embeddings.shape[1]   # 384
index = faiss.IndexFlatL2(dimension)

# Step 5: Embeddings ko index me daalna
index.add(chunk_embeddings)
print("Total vectors in FAISS index:", index.ntotal)

# Step 6: Sawaal poochna
query = "How many paid leaves do employees get?"
query_embedding = model.encode([query])
query_embedding = np.array(query_embedding).astype("float32")

# Step 7: Search karna (top 2 matches)
k = 2
distances, indices = index.search(query_embedding, k)

print("\nQuery:", query)
print("\nTop matching chunks:")

for i in range(len(indices[0])):
    chunk_index = indices[0][i]
    distance = distances[0][i]
    print("\nDistance:", round(float(distance), 3))
    print(chunks[chunk_index])