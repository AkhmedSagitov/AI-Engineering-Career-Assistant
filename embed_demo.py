import numpy as np
from app.embeddings import embed

texts = [
    "Hiring Go-Developer in team",
    "Backend-Developer is needed in Fin-Tech",
    "Lookig for a Chef-Cook for Italy-restaurant"
]

query = "vacancy backend go"

vectors = embed(texts + [query])


print("Numbers in one vector:", len(vectors[0]))
print("First 5:", [round(x, 3) for x in vectors[0][:5]])

#last vector key
q = np.array(vectors[-1])


for text, v in zip(texts, vectors):
    v = np.array(v)
    similarity = q @ v / (np.linalg.norm(q) * np.linalg.norm(v))
    print(f"{similarity: .2f} {text}")