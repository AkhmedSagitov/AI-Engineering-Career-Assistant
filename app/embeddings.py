import os
import httpx

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
EMBED_MODEL = "bge-m3"

def embed(texts: list[str]) -> list[list[float]]:

    response = httpx.post(
        f"{OLLAMA_URL}/api/embed",
        json={"model": EMBED_MODEL, "input":texts},
        timeout=120
    )

    response.raise_for_status()

    return response.json()["embeddings"]