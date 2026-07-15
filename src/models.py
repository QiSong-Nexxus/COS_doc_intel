from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class Question:
    id: str
    section_number: int
    section: str
    text: str
    question_type: str
    source_type: str
    answer_mode: str
    data_source: str = "vendor document"
    web_link: str = "N/A"


@dataclass(slots=True)
class SourceRegion:
    page: int | None = None
    coordinates: list[float] | None = None
    text: str = ""


@dataclass(slots=True)
class Chunk:
    id: str
    document: str
    category: str
    content: str
    summary: str
    pages: list[int] = field(default_factory=list)
    headings: list[str] = field(default_factory=list)
    regions: list[SourceRegion] = field(default_factory=list)
    images: list[dict[str, Any]] = field(default_factory=list)
    llm_summary: str | None = None
    section: str | None = None
    subsection: str | None = None
    token_count: int = 0
    previous_chunk_id: str | None = None
    next_chunk_id: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class WebSource:
    id: str
    title: str
    url: str
    content: str


@dataclass(slots=True)
class Answer:
    question_id: str
    question: str
    answer_mode: str
    answer: str
    status: str
    confidence: str
    citations: list[dict[str, Any]] = field(default_factory=list)
    caveats: list[str] = field(default_factory=list)
    verification: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
