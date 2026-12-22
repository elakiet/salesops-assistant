from pathlib import Path

import numpy as np

from .config import BASE_DIR, DOCS_DIR, EMBED_MODEL


class FastEmbedder:
    # ONNX runtime instead of PyTorch, so it fits on a small free server
    def __init__(self, model_name=EMBED_MODEL):
        from fastembed import TextEmbedding
        self.model = TextEmbedding(model_name, cache_dir=str(BASE_DIR / ".models"))

    def encode(self, texts):
        v = np.asarray(list(self.model.embed(list(texts))), dtype=np.float32)
        return v / np.linalg.norm(v, axis=1, keepdims=True)


class SentenceEmbedder:
    def __init__(self, model_name=EMBED_MODEL):
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(model_name)

    def encode(self, texts):
        return np.asarray(self.model.encode(texts, normalize_embeddings=True), dtype=np.float32)


def make_embedder():
    try:
        return FastEmbedder()
    except ImportError:
        return SentenceEmbedder()


def chunk_docs(docs_dir=DOCS_DIR):
    chunks = []
    for path in sorted(Path(docs_dir).glob("*.md")):
        title = path.stem.replace("_", " ").title()
        for line in path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                chunks.append({"source": path.name, "title": title, "text": line})
    return chunks


class DocIndex:
    def __init__(self, embedder, docs_dir=DOCS_DIR):
        self.embedder = embedder
        self.chunks = chunk_docs(docs_dir)
        texts = [f"{c['title']}: {c['text']}" for c in self.chunks]
        self.vectors = embedder.encode(texts)

    def search(self, query: str, k: int = 3):
        q = self.embedder.encode([query])[0]
        scores = self.vectors @ q
        top = np.argsort(-scores)[:k]
        return [{**self.chunks[i], "score": round(float(scores[i]), 3)} for i in top]