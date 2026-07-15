from __future__ import annotations

import math
import re
from collections import Counter, defaultdict

from .models import Chunk, Question

TOKEN_RE = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.%/-]*")
STOP = set("a an and are as at be by does for from has have how if in is it of on or that the their this to was what when where which who with".split())

SECTION_HINTS = {
    1: ("01_Project Overview",), 2: ("02_Regional & Economic",),
    3: ("03_Jurisdictional", "09_Declaration and REA"),
    4: ("04_Site Conditions & Constraints",), 5: ("05_Environmental",),
    6: ("06_Utilities",), 7: ("06_Utilities",), 8: ("06_Utilities",),
    9: ("06_Utilities",), 10: ("04_Site Conditions & Constraints",),
    11: ("07_Estimates",), 12: ("08_Schedules",),
    13: (), 14: ("01_Project Overview", "04_Site Conditions & Constraints"),
    15: ("06_Utilities", "07_Estimates"), 16: (),
}


def tokenize(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text) if t.lower() not in STOP and len(t) > 1]


class Retriever:
    """Small dependency-free BM25 index with outline-based category routing."""
    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        self.tf = [Counter(tokenize(c.content + " " + c.summary + " " + " ".join(c.headings))) for c in chunks]
        self.df: Counter[str] = Counter()
        for terms in self.tf:
            self.df.update(terms.keys())
        self.avg_len = sum(map(lambda x: sum(x.values()), self.tf)) / max(len(self.tf), 1)

    def search(self, question: Question, limit: int = 8) -> list[tuple[Chunk, float]]:
        query = Counter(tokenize(question.text + " " + question.section))
        hints = SECTION_HINTS.get(question.section_number, ())
        scores = []
        n = len(self.chunks)
        for i, (chunk, terms) in enumerate(zip(self.chunks, self.tf)):
            length = sum(terms.values())
            score = 0.0
            for term, qf in query.items():
                if not terms[term]: continue
                idf = math.log(1 + (n - self.df[term] + 0.5) / (self.df[term] + 0.5))
                denom = terms[term] + 1.5 * (1 - 0.75 + 0.75 * length / max(self.avg_len, 1))
                score += idf * terms[term] * 2.5 / denom * (1 + math.log(qf))
            if any(chunk.category.startswith(h) for h in hints): score *= 1.8
            if score > 0: scores.append((chunk, score))
        return sorted(scores, key=lambda pair: pair[1], reverse=True)[:limit]
