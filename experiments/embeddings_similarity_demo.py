from sentence_transformers import SentenceTransformer
import numpy as np

model = SentenceTransformer("all-MiniLM-L6-v2")

sentences = [
    "Employees get 24 paid leaves every year.",
    "The company provides 24 days of annual vacation.",
    "Maternity leave is 26 weeks.",
    "The office canteen serves lunch at 1 PM.",
    "Python is a programming language.",
]

vectors = model.encode(sentences)
print("Shape:", vectors.shape)

def cosine(a,b):
    return np.dot(a,b) / (np.linalg.norm(a) * np.linalg.norm(b))


query = "How many holidays do I get?"
q = model.encode(query)

result = []

for i in range(len(sentences)):
    sentence = sentences[i]
    vector = vectors[i]
    score = cosine(q,vector)
    result.append([score, sentence])

result.sort(reverse=True)

for item in result:
    score = item[0]
    sentence = item[1]
    print(round(float(score),3),sentence)

# scores = [(cosine(q, v), s) for v, s in zip(vectors, sentences)]
# for score, s in sorted(scores, reverse=True):
#     print(round(float(score), 3), s)