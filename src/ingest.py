from __future__ import annotations

import hashlib
import io
import re
import zipfile
from pathlib import Path, PurePosixPath
from xml.etree import ElementTree

import fitz

from .models import Chunk, SourceRegion

SUPPORTED = {".pdf", ".docx", ".kmz", ".kml", ".txt", ".md"}


def _chunk_id(document: str, page: int | None, ordinal: int) -> str:
    raw = f"{document}|{page}|{ordinal}".encode()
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


def _pdf_chunks(data: bytes, document: str, max_chars: int) -> list[Chunk]:
    doc = fitz.open(stream=data, filetype="pdf")
    toc = sorted((page, title) for level, title, page, *rest in doc.get_toc(False) if page > 0)
    chunks: list[Chunk] = []
    for page_index, page in enumerate(doc):
        page_no = page_index + 1
        headings = [title for p, title in toc if p <= page_no]
        heading = headings[-1:] or []
        blocks = sorted(page.get_text("blocks"), key=lambda b: (round(b[1]), b[0]))
        text_blocks = [(list(map(float, b[:4])), re.sub(r"\s+", " ", b[4]).strip()) for b in blocks if b[4].strip()]
        # get_image_info obtains all displayed image bounding boxes in one pass.
        # Calling get_image_rects once per xref is prohibitively slow on scanned
        # reports with hundreds of repeated image objects.
        image_meta = [
            {"xref": image.get("xref", 0), "coordinates": list(image["bbox"])}
            for image in page.get_image_info(xrefs=True)
        ]
        group: list[tuple[list[float], str]] = []
        size = 0
        ordinal = 0
        for bbox, text in text_blocks:
            if group and size + len(text) > max_chars:
                chunks.append(_make_pdf_chunk(document, page_no, ordinal, heading, group, image_meta))
                ordinal += 1; group = []; size = 0
            group.append((bbox, text)); size += len(text) + 1
        if group:
            chunks.append(_make_pdf_chunk(document, page_no, ordinal, heading, group, image_meta))
        elif image_meta:
            chunks.append(Chunk(_chunk_id(document, page_no, 0), document, _category(document),
                                "[Image-only PDF page]", "Image-only PDF page", [page_no], heading,
                                [], image_meta))
    doc.close()
    return chunks


def _make_pdf_chunk(document: str, page: int, ordinal: int, headings: list[str],
                    group: list[tuple[list[float], str]], images: list[dict]) -> Chunk:
    text = "\n".join(item[1] for item in group)
    return Chunk(
        id=_chunk_id(document, page, ordinal), document=document, category=_category(document),
        content=text, summary=_summary(text), pages=[page], headings=headings,
        regions=[SourceRegion(page, bbox, value) for bbox, value in group], images=images,
    )


def _xml_text(data: bytes) -> str:
    root = ElementTree.fromstring(data)
    return "\n".join(x.strip() for x in root.itertext() if x.strip())


def _docx_text(data: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        names = [n for n in archive.namelist() if n == "word/document.xml" or n.startswith("word/header") or n.startswith("word/footer")]
        return "\n".join(_xml_text(archive.read(n)) for n in names)


def _kmz_text(data: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        return "\n".join(_xml_text(archive.read(n)) for n in archive.namelist() if n.lower().endswith(".kml"))


def _text_chunks(data: bytes, document: str, suffix: str, max_chars: int) -> list[Chunk]:
    if suffix == ".docx": text = _docx_text(data)
    elif suffix == ".kmz": text = _kmz_text(data)
    elif suffix == ".kml": text = _xml_text(data)
    else: text = data.decode("utf-8", errors="replace")
    text = re.sub(r"[ \t]+", " ", text)
    parts = [text[i:i + max_chars] for i in range(0, len(text), max_chars)]
    return [Chunk(_chunk_id(document, None, i), document, _category(document), part,
                  _summary(part), [], [], [SourceRegion(None, None, part)]) for i, part in enumerate(parts) if part.strip()]


def _ingest_bytes(data: bytes, document: str, suffix: str, max_chars: int) -> list[Chunk]:
    if suffix == ".pdf": return _pdf_chunks(data, document, max_chars)
    return _text_chunks(data, document, suffix, max_chars)


def ingest_directory(root: str | Path, max_chars: int = 5000) -> tuple[list[Chunk], list[dict]]:
    """Ingest supported files, including supported documents inside ordinary ZIPs."""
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
                            try: chunks.extend(_ingest_bytes(archive.read(name), virtual, inner_suffix, max_chars))
                            except Exception as exc: errors.append({"document": virtual, "error": str(exc)})
            elif suffix in SUPPORTED:
                chunks.extend(_ingest_bytes(path.read_bytes(), rel, suffix, max_chars))
        except Exception as exc:
            errors.append({"document": rel, "error": str(exc)})
    return chunks, errors
