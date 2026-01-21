import re
from dataclasses import dataclass
from typing import List, Tuple

import numpy as np


def _tokens(text: str) -> List[str]:
    text = (text or "").lower()
    # keep chinese chars and alnum
    text = re.sub(r"[^0-9a-z\u4e00-\u9fff]+", " ", text)
    toks = text.split()
    return toks


def simhash64(text: str) -> int:
    toks = _tokens(text)
    if not toks:
        return 0
    v = np.zeros(64, dtype=np.int64)
    for t in toks:
        h = hash(t) & ((1 << 64) - 1)
        for i in range(64):
            bit = (h >> i) & 1
            v[i] += 1 if bit else -1
    out = 0
    for i in range(64):
        if v[i] > 0:
            out |= (1 << i)
    return int(out)


def hamming(a: int, b: int) -> int:
    return int(bin((a ^ b) & ((1 << 64) - 1)).count("1"))


def jaccard_3gram(a: str, b: str) -> float:
    def grams(s: str) -> set:
        s = re.sub(r"\s+", "", (s or ""))
        if len(s) < 3:
            return {s}
        return {s[i : i + 3] for i in range(len(s) - 2)}

    A, B = grams(a), grams(b)
    if not A and not B:
        return 1.0
    return len(A & B) / max(1, len(A | B))


@dataclass
class DedupeGuard:
    """Keep a history and judge whether a new note is too similar."""

    simhash_threshold: int = 8  # <= 8 bits difference => too similar
    jaccard_threshold: float = 0.75

    def __post_init__(self):
        self._items: List[Tuple[int, str]] = []

    def add(self, text: str) -> None:
        self._items.append((simhash64(text), text))

    def is_too_similar(self, text: str) -> bool:
        h = simhash64(text)
        for hh, tt in self._items:
            if hamming(h, hh) <= self.simhash_threshold:
                return True
            if jaccard_3gram(text, tt) >= self.jaccard_threshold:
                return True
        return False
