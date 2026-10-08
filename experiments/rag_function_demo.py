import os
import chromadb
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer
from openai import OpenAI

load_dotenv()

# Setup (ek baar hota hai)
model = SentenceTransformer("all-MiniLM-L6-v2")
client = chromadb.PersistentClient(path="data/chroma_demo")
collection = client.get_or_create_collection(name="notes")

client_llm = OpenAI(
    api_key=os.getenv("GEMINI_API_KEY"),
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
)


def ask_question(query):
    # Step 1: Chroma se matching chunks dhundhna
    query_embedding = model.encode([query]).tolist()
    results = collection.query(query_embeddings=query_embedding, n_results=2)
    matched_chunks = results["documents"][0]

    # Step 2: Context banana
    context = ""
    for i in range(len(matched_chunks)):
        context = context + matched_chunks[i] + "\n\n"

    # Step 3: Prompt banana
    prompt = """Answer the question using ONLY the context below.
If the answer is not in the context, say "I don't know based on the documents."

Context:
""" + context + """

Question: """ + query + """
Answer:"""

    # Step 4: LLM se jawab lena
    response = client_llm.chat.completions.create(
        model="gemini-3.6-flash",
        messages=[
            {"role": "system", "content": "You are a helpful assistant that answers from the given context only."},
            {"role": "user", "content": prompt},
        ],
        temperature=0,
    )

    return response.choices[0].message.content


# Ab function ko baar-baar use kar sakte hain
print(ask_question("How many paid leaves do employees get?"))
print()
print(ask_question("What time does lunch start?"))
print()
print(ask_question("What is the company's revenue?"))
print(ask_question("apna khud ka sawaal yahan likho"))