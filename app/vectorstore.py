import hashlib

import chromadb
import faiss
import numpy as np
from chromadb.config import Settings

CHROMA_PATH = "data/chroma_demo"


def _client():
    # Telemetry band: bina internet/blocked network mein ye request ko dheema ya atka sakti hai
    return chromadb.PersistentClient(path=CHROMA_PATH, settings=Settings(anonymized_telemetry=False))


def _collection_name(doc_key):
    # Har (user, document) ki apni collection. Pehle ek hi global "notes" collection thi,
    # isliye hamesha pehle upload hue document se hi jawab aata tha.
    return "d_" + hashlib.sha1(str(doc_key).encode("utf-8")).hexdigest()[:40]


def _fingerprint(chunks):
    return hashlib.sha1("\n".join(chunks).encode("utf-8")).hexdigest()


def get_chroma_results(chunks, chunk_embeddings, query_embedding, top_k, doc_key="default"):
    client = _client()
    name = _collection_name(doc_key)
    fingerprint = _fingerprint(chunks)

    collection = client.get_or_create_collection(name=name, metadata={"fingerprint": fingerprint})

    # Same naam ki file dobara upload hui aur content badal gaya: purana index hata kar naya banao
    if (collection.metadata or {}).get("fingerprint") != fingerprint:
        client.delete_collection(name)
        collection = client.create_collection(name=name, metadata={"fingerprint": fingerprint})

    if collection.count() == 0:
        chunk_ids = ["chunk_" + str(i) for i in range(len(chunks))]
        collection.add(
            ids=chunk_ids,
            embeddings=np.asarray(chunk_embeddings, dtype="float32").tolist(),
            documents=chunks,
        )

    results = collection.query(
        query_embeddings=[np.asarray(query_embedding, dtype="float32").tolist()],
        n_results=min(top_k, len(chunks)),
    )
    return results["documents"][0]


def get_faiss_results(chunks, chunk_embeddings, query_embedding, top_k, doc_key="default"):
    embeddings = np.asarray(chunk_embeddings, dtype="float32")
    index = faiss.IndexFlatL2(embeddings.shape[1])
    index.add(embeddings)

    query_vector = np.asarray([query_embedding], dtype="float32")
    distances, indices = index.search(query_vector, min(top_k, len(chunks)))

    matched_chunks = []
    for chunk_index in indices[0]:
        if chunk_index >= 0:
            matched_chunks.append(chunks[chunk_index])
    return matched_chunks


def get_matching_chunks(db_name, chunks, chunk_embeddings, query_embedding, top_k, doc_key="default"):
    if db_name == "chroma":
        return get_chroma_results(chunks, chunk_embeddings, query_embedding, top_k, doc_key)
    elif db_name == "faiss":
        return get_faiss_results(chunks, chunk_embeddings, query_embedding, top_k, doc_key)
    else:
        raise ValueError("Unknown vector DB: " + db_name)


def delete_document_index(doc_key):
    """Document delete hone par uski Chroma collection bhi hata do."""
    try:
        _client().delete_collection(_collection_name(doc_key))
    except Exception:
        pass