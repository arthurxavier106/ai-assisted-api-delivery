"""A small retrieval layer over the team's written standards.

Production setups use embeddings and a vector store (see docs/architecture/knowledge-rag.md).
This reference keeps the same interface with a dependency-free BM25 index, so the agent,
the MCP server and the tests run offline and give the same answer every time.
"""

from __future__ import annotations

import math
import os
import re
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

DEFAULT_STANDARDS_DIR = Path(__file__).resolve().parents[2] / "docs" / "standards"
_TOKEN = re.compile(r"[a-z0-9]+")
_STOPWORD_TEXT = (
    "a an and are as at be by for from how in into is it of on or "
    "our so that the their them then this to we what when where which while with without you your"
)
_STOPWORDS = frozenset(_STOPWORD_TEXT.split())


@dataclass(frozen=True)
class Passage:
    source: str
    heading: str
    text: str
    score: float = 0.0

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


_CAMEL = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")
_SUFFIXES = (("ies", "y"), ("ing", ""), ("ed", ""), ("s", ""))


def _stem(token: str) -> str:
    """Tiny suffix stripper so 'policies', 'limiting' and 'mapped' meet 'policy', 'limit' and 'mapping'."""
    for suffix, replacement in _SUFFIXES:
        if len(token) > len(suffix) + 2 and token.endswith(suffix):
            return token[: -len(suffix)] + replacement
    return token


def tokenize(text: str) -> list[str]:
    words = _TOKEN.findall(_CAMEL.sub(" ", text).lower())  # rateLimit -> rate limit
    return [_stem(word) for word in words if word not in _STOPWORDS]


def chunk_markdown(text: str, source: str) -> list[Passage]:
    """Split a Markdown document into one passage per `##` section (plus the intro)."""
    title = ""
    passages: list[Passage] = []
    heading, lines = "", []

    def flush() -> None:
        body = "\n".join(lines).strip()
        if body:
            name = f"{title} > {heading}" if heading else title
            passages.append(Passage(source=source, heading=name, text=body))

    for line in text.splitlines():
        if line.startswith("# ") and not title:
            title = line[2:].strip()
        elif line.startswith("## "):
            flush()
            heading, lines = line[3:].strip(), []
        else:
            lines.append(line)
    flush()
    return passages


class StandardsIndex:
    """BM25 index over Markdown passages."""

    def __init__(self, passages: list[Passage], k1: float = 1.5, b: float = 0.75) -> None:
        self.passages = passages
        self.k1, self.b = k1, b
        # Headings count three times, so a section title outweighs a passing mention.
        self._docs = [tokenize(f"{p.heading} {p.heading} {p.heading} {p.text}") for p in passages]
        self._lengths = [len(doc) for doc in self._docs]
        self._avg_length = (sum(self._lengths) / len(self._lengths)) if self._lengths else 0.0
        self._tf = [Counter(doc) for doc in self._docs]
        df: Counter[str] = Counter()
        for doc in self._docs:
            df.update(set(doc))
        n = len(self._docs)
        self._idf = {term: math.log(1 + (n - freq + 0.5) / (freq + 0.5)) for term, freq in df.items()}

    @classmethod
    def from_directory(cls, directory: str | Path | None = None) -> StandardsIndex:
        root = Path(directory or os.environ.get("AIAD_STANDARDS_DIR") or DEFAULT_STANDARDS_DIR)
        passages: list[Passage] = []
        for path in sorted(root.glob("*.md")):
            passages.extend(chunk_markdown(path.read_text(encoding="utf-8"), source=path.name))
        if not passages:
            raise FileNotFoundError(f"No Markdown standards found in {root}")
        return cls(passages)

    def search(self, query: str, k: int = 3) -> list[Passage]:
        terms = tokenize(query)
        scored: list[Passage] = []
        for index, passage in enumerate(self.passages):
            score = 0.0
            for term in terms:
                tf = self._tf[index].get(term, 0)
                if not tf:
                    continue
                norm = 1 - self.b + self.b * self._lengths[index] / (self._avg_length or 1)
                score += self._idf.get(term, 0.0) * tf * (self.k1 + 1) / (tf + self.k1 * norm)
            if score > 0:
                scored.append(Passage(passage.source, passage.heading, passage.text, round(score, 4)))
        scored.sort(key=lambda p: p.score, reverse=True)
        return scored[:k]
