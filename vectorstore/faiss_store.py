import os
import time
import pickle
import faiss
import numpy as np
from dotenv import load_dotenv
from google import genai
from google.genai import types
from config.settings import settings

load_dotenv()

class LocalVectorStore:
    def __init__(self):
        api_key = settings.GEMINI_API_KEY or os.getenv("GEMINI_API_KEY")
        self.client = genai.Client(api_key=api_key)
        self.dim = 768
        self.index_file = os.path.join(settings.FAISS_INDEX_PATH, "docs.index")
        self.meta_file = os.path.join(settings.FAISS_INDEX_PATH, "metadata.pkl")

        if os.path.exists(self.index_file) and os.path.exists(self.meta_file):
            self.index = faiss.read_index(self.index_file)
            with open(self.meta_file, "rb") as f:
                self.metadata = pickle.load(f)
        else:
            self.index = faiss.IndexFlatL2(self.dim)
            self.metadata = []

    def _embed(self, texts: list[str]) -> np.ndarray:
        all_vectors = []
        batch_size = 40  # Safe batch size for Gemini Free Tier (100 chunks/min limit)
        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            for attempt in range(3):
                try:
                    response = self.client.models.embed_content(
                        model=settings.EMBEDDING_MODEL,
                        contents=batch,
                        config=types.EmbedContentConfig(output_dimensionality=self.dim),
                    )
                    all_vectors.extend([e.values for e in response.embeddings])
                    break
                except Exception as e:
                    if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                        print("[FAISS] Rate limit hit, waiting 60s for quota reset...")
                        time.sleep(60)
                        continue
                    raise e
        return np.array(all_vectors, dtype="float32")

    def add_chunks(self, chunks: list[str], source: str):
        if not chunks:
            return
        # Cap at 80 chunks per document so a single upload never hits the 100/min free quota
        chunks = chunks[:30]
        print(f"[FAISS] Embedding {len(chunks)} chunks for {source}...")
        embeddings = self._embed(chunks)
        self.index.add(embeddings)
        for chunk in chunks:
            self.metadata.append({"source": source, "text": chunk})
        self._save()
        print(f"[FAISS] Indexed {source} successfully!")

    def search(self, query: str, top_k: int = 4) -> list[dict]:
        if self.index.ntotal == 0:
            return []
        q_vec = self._embed([query])
        distances, indices = self.index.search(q_vec, min(top_k, self.index.ntotal))
        results = []
        for idx in indices[0]:
            if 0 <= idx < len(self.metadata):
                results.append(self.metadata[idx])
        return results

    def _save(self):
        faiss.write_index(self.index, self.index_file)
        with open(self.meta_file, "wb") as f:
            pickle.dump(self.metadata, f)

vector_store = LocalVectorStore()