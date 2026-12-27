"""本地离线Embedding兜底：当BGE/sentence-transformers不可用时使用。"""
from __future__ import annotations
import hashlib
import math
import re
from typing import List


class LocalHashEmbeddingFunction:
    def __init__(self, dim: int = 384):
        self.dim = dim

    def name(self) -> str:
        return "local_hash_embedding"

    def __call__(self, input: List[str]) -> List[List[float]]:
        return [self._embed(t) for t in input]

    def _tokenize(self, text: str) -> List[str]:
        text = (text or "").lower()
        tokens = re.findall(r"[\u4e00-\u9fff]|[a-z0-9]+", text)
        grams = list(tokens)
        for i in range(len(tokens) - 1):
            grams.append(tokens[i] + tokens[i + 1])
        for i in range(len(tokens) - 2):
            grams.append(tokens[i] + tokens[i + 1] + tokens[i + 2])
        return grams or ["<empty>"]

    def _embed(self, text: str) -> List[float]:
        vec = [0.0] * self.dim
        for tok in self._tokenize(text):
            h = int(hashlib.md5(tok.encode("utf-8")).hexdigest(), 16)
            idx = h % self.dim
            sign = 1.0 if ((h // self.dim) % 2 == 0) else -1.0
            vec[idx] += sign
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]
