import re
from types import SimpleNamespace

import numpy as np
import pytest

from app.rag import DocIndex
from app.tools import ToolRunner


class HashEmbedder:
    """Bag-of-words embedder so tests don't download a model."""

    def encode(self, texts):
        vecs = np.zeros((len(texts), 256), dtype=np.float32)
        for i, t in enumerate(texts):
            for w in re.findall(r"[a-z]+", t.lower()):
                vecs[i, hash(w) % 256] += 1
        norms = np.linalg.norm(vecs, axis=1, keepdims=True)
        return vecs / np.where(norms == 0, 1, norms)


def text_block(text):
    return SimpleNamespace(type="text", text=text)


def tool_block(name, args, id_="tool_1"):
    return SimpleNamespace(type="tool_use", name=name, input=args, id=id_)


class FakeClient:
    """Returns scripted responses in order, like the Anthropic messages API."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []
        self.messages = self

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self.responses.pop(0)


@pytest.fixture
def doc_index():
    return DocIndex(HashEmbedder())


@pytest.fixture
def runner(doc_index, tmp_path):
    return ToolRunner(doc_index, tickets_path=tmp_path / "tickets.jsonl")
