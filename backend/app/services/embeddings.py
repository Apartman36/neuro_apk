import hashlib
import math
import re


TOKEN_RE = re.compile(r"[a-zа-яё0-9]{2,}", re.IGNORECASE)

STOPWORDS = {
    "для",
    "или",
    "как",
    "что",
    "это",
    "при",
    "над",
    "под",
    "без",
    "про",
    "его",
    "она",
    "они",
    "the",
    "and",
    "with",
}


class HashingEmbeddingService:
    """Deterministic fallback embedding.

    It is intentionally lightweight for a diploma MVP: no model download is
    required, Qdrant remains in the architecture, and a sentence-transformer
    can later replace this class without changing API routes.
    """

    dimension = 384

    def tokenize(self, text: str) -> list[str]:
        tokens = [token.lower() for token in TOKEN_RE.findall(text)]
        expanded: list[str] = []
        for token in tokens:
            if token in STOPWORDS:
                continue
            expanded.append(token)
            if len(token) > 7:
                expanded.append(token[:6])
        return expanded

    def embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimension
        for token in self.tokenize(text):
            digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
            index = int.from_bytes(digest[:4], "little") % self.dimension
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[index] += sign

        norm = math.sqrt(sum(value * value for value in vector))
        if norm == 0:
            return vector
        return [value / norm for value in vector]


embedding_service = HashingEmbeddingService()

