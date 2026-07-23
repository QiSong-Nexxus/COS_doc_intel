from __future__ import annotations

import hashlib
import io
import os
import re
import zipfile
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree

import fitz

from .models import Chunk, PageAnalysis, SourceRegion
from .page_analysis import analyze_page, clean_region_text, is_image_caption

SUPPORTED = {".pdf", ".docx", ".kmz", ".kml", ".txt", ".md"}
TOKEN_RE = re.compile(r"\w+(?:[./%'-]\w+)*|[^\w\s]", re.UNICODE)
MARKDOWN_HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+\S")
PAGE_FURNITURE_BAND_RATIO = 0.12
PAGE_FURNITURE_MIN_PAGES = 3
PAGE_FURNITURE_MAX_TOKENS = 40
PAGE_FURNITURE_MAX_CHARS = 240
W_NS = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
OCR_LANGUAGE = os.environ.get("OCR_LANGUAGE", "eng")
OCR_ENABLED = os.environ.get("OCR_ENABLED", "1").lower() not in {"0", "false", "no"}


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, str(default)))
    except ValueError:
        return default


OCR_DPI = _int_env("OCR_DPI", 200)
PAGE_IMAGE_DPI = _int_env("PAGE_IMAGE_DPI", 160)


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
        fragments.append(SourceRegion(
            region.page,
            region.coordinates,
            region.text[text_start:text_end].strip(),
            region.kind,
        ))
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
            SourceRegion(page_number, list(map(float, raw["bbox"])), text, "body_text"),
            max(sizes), bold, len(lines),
        ))
    blocks.sort(key=lambda block: (
        round((block.region.coordinates or [0, 0])[1]),
        (block.region.coordinates or [0, 0])[0],
    ))
    return blocks, weighted_sizes


def _normalized_page_furniture_text(text: str) -> str:
    clean = clean_region_text(text).lower()
    clean = re.sub(r"\b\d+(?:[.,/-]\d+)*\b", "#", clean)
    clean = re.sub(r"\bpage\s+#(?:\s+of\s+#)?\b", "page #", clean)
    return clean


def _page_furniture_key(block: _Block, page_height: float) -> tuple[str, str] | None:
    coordinates = block.region.coordinates
    if not coordinates or page_height <= 0:
        return None
    text = clean_region_text(block.region.text)
    if (
        not text
        or text == "[Image-only PDF page]"
        or len(text) > PAGE_FURNITURE_MAX_CHARS
        or _token_count(text) > PAGE_FURNITURE_MAX_TOKENS
    ):
        return None
    y0 = coordinates[1]
    y1 = coordinates[3]
    top_cutoff = page_height * PAGE_FURNITURE_BAND_RATIO
    bottom_cutoff = page_height * (1 - PAGE_FURNITURE_BAND_RATIO)
    if y1 <= top_cutoff:
        band = "top"
    elif y0 >= bottom_cutoff:
        band = "bottom"
    else:
        return None
    normalized = _normalized_page_furniture_text(text)
    if len(normalized) < 2:
        return None
    return band, normalized


def _suppress_page_furniture(
    page_data: list[tuple[int, list[_Block], float]],
) -> list[tuple[int, list[_Block], float]]:
    """Remove repeated header/footer blocks before section detection."""
    pages_by_key: dict[tuple[str, str], set[int]] = defaultdict(set)
    for page_number, blocks, page_height in page_data:
        for block in blocks:
            key = _page_furniture_key(block, page_height)
            if key is not None:
                pages_by_key[key].add(page_number)
    repeated_keys = {
        key for key, pages in pages_by_key.items()
        if len(pages) >= PAGE_FURNITURE_MIN_PAGES
    }
    if not repeated_keys:
        return page_data
    filtered = []
    for page_number, blocks, page_height in page_data:
        kept = []
        for block in blocks:
            key = _page_furniture_key(block, page_height)
            if key in repeated_keys:
                band, _normalized = key
                if band == "bottom":
                    block.region.kind = "footer"
                continue
            kept.append(block)
        filtered.append((page_number, kept, page_height))
    return filtered


def _classify_captions(
    page_data: list[tuple[int, list[_Block], float]],
    images_by_page: dict[int, list[dict]],
) -> None:
    for page_number, blocks, _page_height in page_data:
        images = images_by_page.get(page_number, [])
        if not images:
            continue
        for block in blocks:
            if is_image_caption(block.region, images):
                block.region.kind = "caption"


def _normalize_heading_text(text: str) -> str:
    clean = clean_region_text(text).strip(":").lower()
    return re.sub(r"^\d+(?:\.\d+)*\.?\s+", "", clean)


def _matches_toc_heading(text: str, *titles: str | None) -> bool:
    normalized = _normalize_heading_text(text)
    if not normalized:
        return False
    return any(
        normalized == _normalize_heading_text(title)
        for title in titles
        if title
    )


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


def _page_drawings(page) -> list[dict]:
    try:
        return page.get_drawings()
    except Exception:
        return []


def _document_image_dir(root: Path, document: str) -> Path:
    digest = hashlib.sha1(document.encode("utf-8")).hexdigest()[:16]
    stem = re.sub(r"[^a-zA-Z0-9_.-]+", "_", PurePosixPath(document).stem)[:60]
    return root / f"{stem}_{digest}"


def _render_page_image(
    page,
    document: str,
    page_number: int,
    analysis: PageAnalysis,
    image_output_dir: Path | None,
) -> None:
    if image_output_dir is None:
        return
    if not (analysis.needs_ocr or analysis.needs_vlm):
        return
    target_dir = _document_image_dir(image_output_dir, document)
    target_dir.mkdir(parents=True, exist_ok=True)
    image_path = target_dir / f"page_{page_number:03d}.png"
    if not image_path.exists():
        pix = page.get_pixmap(dpi=PAGE_IMAGE_DPI, alpha=False)
        pix.save(str(image_path))
    analysis.rendered_image_path = image_path.as_posix()
    analysis.rendered_image_dpi = PAGE_IMAGE_DPI
    analysis.signals.append(f"rendered_image={analysis.rendered_image_path}")


def _ocr_blocks_from_page(page, page_number: int) -> list[SourceRegion]:
    textpage = page.get_textpage_ocr(
        flags=fitz.TEXTFLAGS_TEXT,
        language=OCR_LANGUAGE,
        dpi=OCR_DPI,
        full=True,
    )
    regions = []
    for raw in textpage.extractDICT().get("blocks", []):
        if "lines" not in raw:
            continue
        text = "\n".join(
            "".join(span.get("text", "") for span in line.get("spans", [])).strip()
            for line in raw.get("lines", [])
        ).strip()
        text = clean_region_text(text)
        if text:
            regions.append(SourceRegion(
                page_number,
                list(map(float, raw.get("bbox", []))) or None,
                text,
                "ocr_text",
            ))
    return regions


def _dedupe_ocr_regions(
    ocr_regions: list[SourceRegion],
    existing_blocks: list[_Block],
) -> list[SourceRegion]:
    existing_texts = {
        clean_region_text(block.region.text).lower()
        for block in existing_blocks
        if clean_region_text(block.region.text)
    }
    unique = []
    seen = set()
    for region in ocr_regions:
        normalized = clean_region_text(region.text).lower()
        if not normalized or normalized in seen or normalized in existing_texts:
            continue
        seen.add(normalized)
        unique.append(region)
    return unique


def _add_ocr_regions(
    page,
    page_number: int,
    blocks: list[_Block],
    analysis: PageAnalysis,
) -> list[_Block]:
    if not analysis.needs_ocr:
        return blocks
    if not OCR_ENABLED:
        analysis.ocr_status = "disabled"
        analysis.signals.append("ocr_disabled")
        return blocks
    try:
        ocr_regions = _dedupe_ocr_regions(
            _ocr_blocks_from_page(page, page_number),
            blocks,
        )
    except Exception as exc:
        analysis.ocr_status = "failed"
        analysis.ocr_error = str(exc)
        analysis.signals.append("ocr_failed")
        return blocks
    analysis.ocr_text_chars = sum(len(region.text) for region in ocr_regions)
    if not ocr_regions:
        analysis.ocr_status = "no_text"
        analysis.signals.append("ocr_no_text")
        return blocks
    analysis.ocr_status = "success"
    analysis.signals.append(f"ocr_text_chars={analysis.ocr_text_chars}")
    return blocks + [
        _Block(region, 0.0, False, max(1, region.text.count("\n") + 1))
        for region in ocr_regions
    ]


def _segments_from_pdf(
    doc,
    document: str,
    image_output_dir: Path | None = None,
) -> tuple[list[_Segment], dict[int, list[dict]], dict[int, PageAnalysis]]:
    toc = sorted(
        [(int(level), str(title).strip(), int(page))
         for level, title, page, *rest in doc.get_toc(False) if page > 0],
        key=lambda item: (item[2], item[0]),
    )
    primary_level = min((level for level, _, _ in toc), default=1)
    page_data = []
    images_by_page: dict[int, list[dict]] = {}
    page_analysis_by_page: dict[int, PageAnalysis] = {}
    for page_index, page in enumerate(doc):
        page_number = page_index + 1
        blocks, _sizes = _page_blocks(page, page_number)
        page_width = float(page.rect.width)
        page_height = float(page.rect.height)
        page_data.append((page_number, blocks, page_height))
        images_by_page[page_number] = [
            {"page": page_number, "xref": image.get("xref", 0),
             "coordinates": list(map(float, image["bbox"]))}
            for image in page.get_image_info(xrefs=True)
        ]
        page_analysis_by_page[page_number] = analyze_page(
            page_number,
            page_width,
            page_height,
            [block.region for block in blocks],
            images_by_page[page_number],
            _page_drawings(page),
        )
        _render_page_image(
            page,
            document,
            page_number,
            page_analysis_by_page[page_number],
            image_output_dir,
        )
        blocks = _add_ocr_regions(
            page,
            page_number,
            blocks,
            page_analysis_by_page[page_number],
        )
        page_data[-1] = (page_number, blocks, page_height)
    page_data = _suppress_page_furniture(page_data)
    _classify_captions(page_data, images_by_page)
    segments: list[_Segment] = []
    current_key: tuple[str, str | None] | None = None
    for page_number, blocks, _page_height in page_data:
        toc_section, toc_subsection = _toc_context(toc, page_number, primary_level)
        section = toc_section or PurePosixPath(document).stem
        subsection = toc_subsection
        if not blocks and images_by_page[page_number]:
            blocks = [_Block(
                SourceRegion(
                    page_number,
                    None,
                    "[Image-only PDF page]",
                    "image_placeholder",
                ),
                0.0,
                False,
                1,
            )]
        for block in blocks:
            if _matches_toc_heading(block.region.text, toc_section, toc_subsection):
                block.region.kind = "heading"
            key = (section, subsection)
            if key != current_key:
                segments.append(_Segment(section, subsection, []))
                current_key = key
            segments[-1].regions.append(block.region)
    return segments, images_by_page, page_analysis_by_page


def _chunks_from_segments(segments: list[_Segment], document: str,
                          images_by_page: dict[int, list[dict]],
                          page_analysis_by_page: dict[int, PageAnalysis],
                          max_tokens: int, overlap_tokens: int) -> list[Chunk]:
    chunks: list[Chunk] = []
    for segment in segments:
        for group in _pack_regions(segment.regions, max_tokens, overlap_tokens):
            content = "\n".join(region.text for region in group).strip()
            if not content:
                continue
            pages = sorted({region.page for region in group if region.page is not None})
            images = [image for page in pages for image in images_by_page.get(page, [])]
            page_analysis = [
                page_analysis_by_page[page]
                for page in pages
                if page in page_analysis_by_page
            ]
            headings = [segment.section]
            if segment.subsection:
                headings.append(segment.subsection)
            chunk = Chunk(
                id=_chunk_id(document, segment.section, segment.subsection, len(chunks)),
                document=document, category=_category(document), content=content,
                summary=_summary(content), pages=pages, headings=headings,
                regions=group, images=images, page_analysis=page_analysis,
                section=segment.section, subsection=segment.subsection,
                token_count=_token_count(content),
            )
            chunks.append(chunk)
    for index, chunk in enumerate(chunks):
        chunk.previous_chunk_id = chunks[index - 1].id if index else None
        chunk.next_chunk_id = chunks[index + 1].id if index + 1 < len(chunks) else None
    return chunks


def _pdf_chunks(data: bytes, document: str, max_tokens: int,
                overlap_tokens: int,
                image_output_dir: Path | None = None) -> list[Chunk]:
    doc = fitz.open(stream=data, filetype="pdf")
    try:
        segments, images_by_page, page_analysis_by_page = _segments_from_pdf(
            doc, document, image_output_dir,
        )
        return _chunks_from_segments(
            segments,
            document,
            images_by_page,
            page_analysis_by_page,
            max_tokens,
            overlap_tokens,
        )
    finally:
        doc.close()


def _xml_text(data: bytes) -> str:
    root = ElementTree.fromstring(data)
    return "\n".join(x.strip() for x in root.itertext() if x.strip())


def _xml_regions(data: bytes, kind: str = "body_text") -> list[SourceRegion]:
    text = _xml_text(data)
    return [SourceRegion(None, None, text, kind)] if text else []


def _docx_paragraph_text(paragraph) -> str:
    parts = []
    for node in paragraph.iter():
        if node.tag == f"{W_NS}t" and node.text:
            parts.append(node.text)
        elif node.tag == f"{W_NS}tab":
            parts.append("\t")
        elif node.tag == f"{W_NS}br":
            parts.append("\n")
    return clean_region_text("".join(parts))


def _docx_paragraph_style(paragraph) -> str:
    style = paragraph.find(f"./{W_NS}pPr/{W_NS}pStyle")
    if style is None:
        return ""
    return str(style.attrib.get(f"{W_NS}val", ""))


def _docx_region_kind(paragraph) -> str:
    normalized_style = re.sub(r"[\s_-]+", "", _docx_paragraph_style(paragraph)).lower()
    return "heading" if re.fullmatch(r"heading\d*", normalized_style) else "body_text"


def _docx_body_regions(data: bytes) -> list[SourceRegion]:
    root = ElementTree.fromstring(data)
    regions = []
    for paragraph in root.iter(f"{W_NS}p"):
        text = _docx_paragraph_text(paragraph)
        if text:
            regions.append(SourceRegion(None, None, text, _docx_region_kind(paragraph)))
    return regions or _xml_regions(data)


def _docx_regions(data: bytes) -> list[SourceRegion]:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        regions = []
        if "word/document.xml" in archive.namelist():
            regions.extend(_docx_body_regions(archive.read("word/document.xml")))
        for name in archive.namelist():
            if name.startswith("word/header"):
                regions.extend(_xml_regions(archive.read(name)))
            elif name.startswith("word/footer"):
                regions.extend(_xml_regions(archive.read(name), "footer"))
        return regions


def _kmz_text(data: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return "\n".join(_xml_text(archive.read(n)) for n in archive.namelist()
                         if n.lower().endswith(".kml"))


def _markdown_regions(text: str) -> list[SourceRegion]:
    regions = []
    for paragraph in re.split(r"\n\s*\n", text):
        clean = paragraph.strip()
        if not clean:
            continue
        kind = "heading" if MARKDOWN_HEADING_RE.match(clean) else "body_text"
        regions.append(SourceRegion(None, None, clean, kind))
    return regions


def _plain_text_regions(text: str) -> list[SourceRegion]:
    regions = [SourceRegion(None, None, paragraph.strip(), "body_text")
               for paragraph in re.split(r"\n\s*\n", text) if paragraph.strip()]
    if not regions and text.strip():
        regions = [SourceRegion(None, None, text.strip(), "body_text")]
    return regions


def _text_chunks(data: bytes, document: str, suffix: str, max_tokens: int,
                 overlap_tokens: int) -> list[Chunk]:
    if suffix == ".docx":
        regions = _docx_regions(data)
    elif suffix == ".kmz":
        regions = _plain_text_regions(_kmz_text(data))
    elif suffix == ".kml":
        regions = _xml_regions(data)
    elif suffix == ".md":
        text = data.decode("utf-8", errors="replace")
        text = re.sub(r"[ \t]+", " ", text)
        regions = _markdown_regions(text)
    else:
        text = data.decode("utf-8", errors="replace")
        text = re.sub(r"[ \t]+", " ", text)
        regions = _plain_text_regions(text)
    section = PurePosixPath(document).stem
    return _chunks_from_segments([_Segment(section, None, regions)], document, {}, {},
                                 max_tokens, overlap_tokens)


def _ingest_bytes(data: bytes, document: str, suffix: str, max_tokens: int,
                  image_output_dir: Path | None,
                  overlap_tokens: int) -> list[Chunk]:
    if suffix == ".pdf":
        return _pdf_chunks(data, document, max_tokens, overlap_tokens, image_output_dir)
    return _text_chunks(data, document, suffix, max_tokens, overlap_tokens)


def ingest_directory(root: str | Path, max_tokens: int = 400,
                     overlap_tokens: int = 50,
                     max_chars: int | None = None,
                     image_output_dir: str | Path | None = None) -> tuple[list[Chunk], list[dict]]:
    """Ingest files using section/subsection-aware, token-sized chunking.

    ``max_chars`` is accepted for backward call compatibility but token limits are
    authoritative. New callers should configure ``max_tokens``.
    """
    if max_tokens <= 0:
        raise ValueError("max_tokens must be positive")
    if overlap_tokens < 0 or overlap_tokens >= max_tokens:
        raise ValueError("overlap_tokens must be >= 0 and less than max_tokens")
    root = Path(root)
    image_output = Path(image_output_dir) if image_output_dir is not None else None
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
                                    max_tokens, image_output, overlap_tokens,
                                ))
                            except Exception as exc:
                                errors.append({"document": virtual, "error": str(exc)})
            elif suffix in SUPPORTED:
                chunks.extend(_ingest_bytes(path.read_bytes(), rel, suffix,
                                            max_tokens, image_output, overlap_tokens))
        except Exception as exc:
            errors.append({"document": rel, "error": str(exc)})
    return chunks, errors
