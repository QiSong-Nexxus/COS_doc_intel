from __future__ import annotations

import re
from pathlib import Path

from .models import Question


SECTION_RE = re.compile(r"^## Section (\d+):\s*(.+?)\s*$")
ROW_RE = re.compile(
    r"^\|\s*(\d+\.\d+)\s*\|\s*(.*?)\s*\|\s*(.*?)\s*\|\s*(.*?)\s*\|\s*(lookup|synthesis)\s*\|$",
    re.IGNORECASE,
)


def parse_outline(path: str | Path) -> list[Question]:
    """Parse the pre-tagged Markdown question tables."""
    questions: list[Question] = []
    section_number = 0
    section = ""
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        heading = SECTION_RE.match(raw)
        if heading:
            section_number = int(heading.group(1))
            section = heading.group(2).strip()
            continue
        row = ROW_RE.match(raw)
        if not row:
            continue
        text = re.sub(r"\*([^*]+)\*", r"\1", row.group(2)).strip()
        questions.append(
            Question(
                id=row.group(1), section_number=section_number, section=section,
                text=text, question_type=row.group(3).strip(),
                source_type=row.group(4).strip(), answer_mode=row.group(5).lower(),
            )
        )
    if not questions:
        raise ValueError(f"No questions found in {path}")
    return questions
