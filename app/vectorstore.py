import chromadb
import faiss
import numpy as np


def get_chroma_results(chunks, chunk_embeddings, query_embedding, top_k):
    client = chromadb.PersistentClient(path="data/chroma_demo")
    collection = client.get_or_create_collection(name="notes")

    if collection.count() == 0:
        chunk_ids = []
        for i in range(len(chunks)):
            chunk_ids.append("chunk_" + str(i))
        collection.add(ids=chunk_ids, embeddings=chunk_embeddings.tolist(), documents=chunks)

    results = collection.query(query_embeddings=[query_embedding.tolist()], n_results=top_k)
    matched_chunks = results["documents"][0]
    return matched_chunks


def get_faiss_results(chunks, chunk_embeddings, query_embedding, top_k):
    dimension = chunk_embeddings.shape[1]
    index = faiss.IndexFlatL2(dimension)
    index.add(chunk_embeddings.astype("float32"))

    query_vector = np.array([query_embedding]).astype("float32")
    distances, indices = index.search(query_vector, top_k)

    matched_chunks = []
    for i in range(len(indices[0])):
        chunk_index = indices[0][i]
        matched_chunks.append(chunks[chunk_index])
    return matched_chunks


def get_matching_chunks(db_name, chunks, chunk_embeddings, query_embedding, top_k):
    if db_name == "chroma":
        return get_chroma_results(chunks, chunk_embeddings, query_embedding, top_k)
    elif db_name == "faiss":
        return get_faiss_results(chunks, chunk_embeddings, query_embedding, top_k)
    else:
        raise ValueError("Unknown vector DB: " + db_name)