from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

REGION_KIND_ALIASES = {
    "pdf_text": "body_text",
    "text": "body_text",
}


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
    kind: str = "body_text"

    def __post_init__(self) -> None:
        self.kind = REGION_KIND_ALIASES.get(self.kind, self.kind)


@dataclass(slots=True)
class PageAnalysis:
    page: int
    page_kinds: list[str] = field(default_factory=list)
    text_chars: int = 0
    text_block_count: int = 0
    text_area_ratio: float = 0.0
    image_count: int = 0
    image_area_ratio: float = 0.0
    largest_image_area_ratio: float = 0.0
    vector_line_count: int = 0
    vector_rect_count: int = 0
    needs_ocr: bool = False
    needs_table_extraction: bool = False
    needs_vlm: bool = False
    ocr_status: str = "not_attempted"
    ocr_error: str = ""
    ocr_text_chars: int = 0
    rendered_image_path: str = ""
    rendered_image_dpi: int = 0
    visual_summary_status: str = "not_attempted"
    visual_summary_error: str = ""
    visual_summary_model: str = ""
    confidence: str = "low"
    signals: list[str] = field(default_factory=list)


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
    page_analysis: list[PageAnalysis] = field(default_factory=list)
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
    source_ids: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
