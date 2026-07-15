from __future__ import annotations

import re
from pathlib import Path

from .models import Question


SECTION_RE = re.compile(r"^## Section (\d+):\s*(.+?)\s*$")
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
        columns = [column.strip() for column in raw.split("|")[1:-1]]
        if len(columns) not in {5, 6, 7} or not re.fullmatch(r"\d+\.\d+", columns[0]):
            continue
        question_id, text, question_type, source_type = columns[:4]
        if len(columns) == 5:
            data_source, web_link, answer_mode = "vendor document", "N/A", columns[4]
        elif len(columns) == 6:
            data_source, web_link, answer_mode = columns[4], "N/A", columns[5]
        else:
            data_source, web_link, answer_mode = columns[4:]
        if answer_mode.lower() not in {"lookup", "synthesis"}:
            continue
        text = re.sub(r"\*([^*]+)\*", r"\1", text).strip()
        questions.append(
            Question(
                id=question_id, section_number=section_number, section=section,
                text=text, question_type=question_type, source_type=source_type,
                data_source=data_source.lower(), web_link=web_link,
                answer_mode=answer_mode.lower(),
            )
        )
    if not questions:
        raise ValueError(f"No questions found in {path}")
    return questions
