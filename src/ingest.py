from __future__ import annotations

import hashlib
import io
import re
import statistics
import zipfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree

import fitz

from .models import Chunk, SourceRegion

SUPPORTED = {".pdf", ".docx", ".kmz", ".kml", ".txt", ".md"}
TOKEN_RE = re.compile(r"\w+(?:[./%'-]\w+)*|[^\w\s]", re.UNICODE)
SENTENCE_END_RE = re.compile(r"[.!?;:]$")


@dataclass(slots=True)
class _Block:
    region: SourceRegion
    max_font_size: float
    bold: bool
    line_count: int


@dataclass(slots=True)
class _Segment:
    section: str
    subsection: str | None
    regions: list[SourceRegion]


def _chunk_id(document: str, section: str, subsection: str | None,
              ordinal: int) -> str:
    raw = f"{document}|{section}|{subsection or ''}|{ordinal}".encode()
    return hashlib.sha1(raw).hexdigest()[:16]


def _summary(text: str, limit: int = 600) -> str:
    clean = re.sub(r"\s+", " ", text).strip()
    if len(clean) <= limit:
        return clean
    cut = clean[:limit].rsplit(" ", 1)[0]
    return cut + "…"


def _category(document: str) -> str:
    parts = PurePosixPath(document).parts
    return parts[0] if len(parts) > 1 else "Uncategorized"


def _token_count(text: str) -> int:
    return len(TOKEN_RE.findall(text))


def _split_region(region: SourceRegion, max_tokens: int,
                  overlap_tokens: int) -> list[SourceRegion]:
    matches = list(TOKEN_RE.finditer(region.text))
    if len(matches) <= max_tokens:
        return [region]
    fragments = []
    step = max(1, max_tokens - overlap_tokens)
    for start in range(0, len(matches), step):
        end = min(start + max_tokens, len(matches))
        text_start = matches[start].start()
        text_end = matches[end - 1].end()
        fragments.append(SourceRegion(region.page, region.coordinates,
                                      region.text[text_start:text_end].strip()))
        if end == len(matches):
            break
    return fragments


def _pack_regions(regions: list[SourceRegion], max_tokens: int,
                  overlap_tokens: int) -> list[list[SourceRegion]]:
    """Pack paragraph/block regions without crossing a subsection boundary."""
    units = []
    for region in regions:
        units.extend(_split_region(region, max_tokens, overlap_tokens))
    groups: list[list[SourceRegion]] = []
    start = 0
    while start < len(units):
        end = start
        count = 0
        while end < len(units):
            unit_count = _token_count(units[end].text)
            if end > start and count + unit_count > max_tokens:
                break
            count += unit_count
            end += 1
        groups.append(units[start:end])
        if end >= len(units):
            break
        overlap = 0
        next_start = end
        while next_start > start and overlap < overlap_tokens:
            candidate = _token_count(units[next_start - 1].text)
            if overlap and overlap + candidate > overlap_tokens:
                break
            overlap += candidate
            next_start -= 1
        start = end if next_start <= start else next_start
    return groups


def _page_blocks(page, page_number: int) -> tuple[list[_Block], list[float]]:
    blocks: list[_Block] = []
    weighted_sizes: list[float] = []
    raw_blocks = page.get_text("dict", flags=fitz.TEXTFLAGS_TEXT)["blocks"]
    for raw in raw_blocks:
        if "lines" not in raw:
            continue
        lines = raw["lines"]
        spans = [span for line in lines for span in line.get("spans", [])
                 if span.get("text", "").strip()]
        text = "\n".join(
            "".join(span.get("text", "") for span in line.get("spans", [])).strip()
            for line in lines
        ).strip()
        if not text or not spans:
            continue
        sizes = [float(span.get("size", 0)) for span in spans]
        for span, size in zip(spans, sizes):
            weighted_sizes.extend([size] * max(1, min(len(span.get("text", "")), 80)))
        bold = any("bold" in span.get("font", "").lower() or
                   bool(int(span.get("flags", 0)) & 16) for span in spans)
        blocks.append(_Block(
            SourceRegion(page_number, list(map(float, raw["bbox"])), text),
            max(sizes), bold, len(lines),
        ))
    blocks.sort(key=lambda block: (
        round((block.region.coordinates or [0, 0])[1]),
        (block.region.coordinates or [0, 0])[0],
    ))
    return blocks, weighted_sizes


def _is_subtitle(block: _Block, body_size: float) -> bool:
    text = re.sub(r"\s+", " ", block.region.text).strip()
    if not text or len(text) > 140 or block.line_count > 2 or _token_count(text) > 18:
        return False
    if SENTENCE_END_RE.search(text) and not text.endswith(":"):
        return False
    visually_distinct = block.max_font_size >= body_size + 1.5
    bold_heading = block.bold and block.max_font_size >= body_size + 0.25
    return visually_distinct or bold_heading


def _toc_context(toc: list[tuple[int, str, int]], page_number: int,
                 primary_level: int) -> tuple[str | None, str | None]:
    section = None
    subsection = None
    for level, title, page in toc:
        if page > page_number:
            break
        if level == primary_level:
            section = title
            subsection = None
        elif level > primary_level and section is not None:
            subsection = title
    return section, subsection


def _segments_from_pdf(doc, document: str) -> tuple[list[_Segment], dict[int, list[dict]]]:
    toc = sorted(
        [(int(level), str(title).strip(), int(page))
         for level, title, page, *rest in doc.get_toc(False) if page > 0],
        key=lambda item: (item[2], item[0]),
    )
    primary_level = min((level for level, _, _ in toc), default=1)
    page_data = []
    all_sizes: list[float] = []
    images_by_page: dict[int, list[dict]] = {}
    for page_index, page in enumerate(doc):
        page_number = page_index + 1
        blocks, sizes = _page_blocks(page, page_number)
        all_sizes.extend(sizes)
        page_data.append((page_number, blocks))
        images_by_page[page_number] = [
            {"page": page_number, "xref": image.get("xref", 0),
             "coordinates": list(map(float, image["bbox"]))}
            for image in page.get_image_info(xrefs=True)
        ]
    body_size = statistics.median(all_sizes) if all_sizes else 10.0
    segments: list[_Segment] = []
    current_key: tuple[str, str | None] | None = None
    for page_number, blocks in page_data:
        section, toc_subsection = _toc_context(toc, page_number, primary_level)
        section = section or PurePosixPath(document).stem
        subsection = toc_subsection
        if not blocks and images_by_page[page_number]:
            blocks = [_Block(SourceRegion(page_number, None, "[Image-only PDF page]"),
                             body_size, False, 1)]
        for block in blocks:
            if _is_subtitle(block, body_size):
                candidate = re.sub(r"\s+", " ", block.region.text).strip().rstrip(":")
                if candidate != section and candidate != toc_subsection:
                    subsection = candidate
            key = (section, subsection)
            if key != current_key:
                segments.append(_Segment(section, subsection, []))
                current_key = key
            segments[-1].regions.append(block.region)
    return segments, images_by_page


def _chunks_from_segments(segments: list[_Segment], document: str,
                          images_by_page: dict[int, list[dict]],
                          max_tokens: int, overlap_tokens: int) -> list[Chunk]:
    chunks: list[Chunk] = []
    for segment in segments:
        for group in _pack_regions(segment.regions, max_tokens, overlap_tokens):
            content = "\n".join(region.text for region in group).strip()
            if not content:
                continue
            pages = sorted({region.page for region in group if region.page is not None})
            images = [image for page in pages for image in images_by_page.get(page, [])]
            headings = [segment.section]
            if segment.subsection:
                headings.append(segment.subsection)
            chunk = Chunk(
                id=_chunk_id(document, segment.section, segment.subsection, len(chunks)),
                document=document, category=_category(document), content=content,
                summary=_summary(content), pages=pages, headings=headings,
                regions=group, images=images, section=segment.section,
                subsection=segment.subsection, token_count=_token_count(content),
            )
            chunks.append(chunk)
    for index, chunk in enumerate(chunks):
        chunk.previous_chunk_id = chunks[index - 1].id if index else None
        chunk.next_chunk_id = chunks[index + 1].id if index + 1 < len(chunks) else None
    return chunks


def _pdf_chunks(data: bytes, document: str, max_tokens: int,
                overlap_tokens: int) -> list[Chunk]:
    doc = fitz.open(stream=data, filetype="pdf")
    try:
        segments, images_by_page = _segments_from_pdf(doc, document)
        return _chunks_from_segments(segments, document, images_by_page,
                                     max_tokens, overlap_tokens)
    finally:
        doc.close()


def _xml_text(data: bytes) -> str:
    root = ElementTree.fromstring(data)
    return "\n".join(x.strip() for x in root.itertext() if x.strip())


def _docx_text(data: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = [n for n in archive.namelist() if n == "word/document.xml" or
                 n.startswith("word/header") or n.startswith("word/footer")]
        return "\n".join(_xml_text(archive.read(n)) for n in names)


def _kmz_text(data: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return "\n".join(_xml_text(archive.read(n)) for n in archive.namelist()
                         if n.lower().endswith(".kml"))


def _text_chunks(data: bytes, document: str, suffix: str, max_tokens: int,
                 overlap_tokens: int) -> list[Chunk]:
    if suffix == ".docx":
        text = _docx_text(data)
    elif suffix == ".kmz":
        text = _kmz_text(data)
    elif suffix == ".kml":
        text = _xml_text(data)
    else:
        text = data.decode("utf-8", errors="replace")
    text = re.sub(r"[ \t]+", " ", text)
    regions = [SourceRegion(None, None, paragraph.strip())
               for paragraph in re.split(r"\n\s*\n", text) if paragraph.strip()]
    if not regions and text.strip():
        regions = [SourceRegion(None, None, text.strip())]
    section = PurePosixPath(document).stem
    return _chunks_from_segments([_Segment(section, None, regions)], document, {},
                                 max_tokens, overlap_tokens)


def _ingest_bytes(data: bytes, document: str, suffix: str, max_tokens: int,
                  overlap_tokens: int) -> list[Chunk]:
    if suffix == ".pdf":
        return _pdf_chunks(data, document, max_tokens, overlap_tokens)
    return _text_chunks(data, document, suffix, max_tokens, overlap_tokens)


def ingest_directory(root: str | Path, max_tokens: int = 400,
                     overlap_tokens: int = 50,
                     max_chars: int | None = None) -> tuple[list[Chunk], list[dict]]:
    """Ingest files using section/subsection-aware, token-sized chunking.

    ``max_chars`` is accepted for backward call compatibility but token limits are
    authoritative. New callers should configure ``max_tokens``.
    """
    if max_tokens <= 0:
        raise ValueError("max_tokens must be positive")
    if overlap_tokens < 0 or overlap_tokens >= max_tokens:
        raise ValueError("overlap_tokens must be >= 0 and less than max_tokens")
    root = Path(root)
    chunks: list[Chunk] = []
    errors: list[dict] = []
    for path in sorted(p for p in root.rglob("*") if p.is_file() and not p.name.startswith(".")):
        rel = path.relative_to(root).as_posix()
        suffix = path.suffix.lower()
        try:
            if suffix == ".zip":
                with zipfile.ZipFile(path) as archive:
                    for name in archive.namelist():
                        inner_suffix = PurePosixPath(name).suffix.lower()
                        if inner_suffix in SUPPORTED and not name.startswith("__MACOSX/"):
                            virtual = f"{rel}!/{name}"
                            try:
                                chunks.extend(_ingest_bytes(
                                    archive.read(name), virtual, inner_suffix,
                                    max_tokens, overlap_tokens,
                                ))
                            except Exception as exc:
                                errors.append({"document": virtual, "error": str(exc)})
            elif suffix in SUPPORTED:
                chunks.extend(_ingest_bytes(path.read_bytes(), rel, suffix,
                                            max_tokens, overlap_tokens))
        except Exception as exc:
            errors.append({"document": rel, "error": str(exc)})
    return chunks, errors
