from __future__ import annotations

import re
from typing import Any

from .models import PageAnalysis, SourceRegion

CAPTION_RE = re.compile(
    r"^(?:fig(?:ure)?\.?|table|exhibit|map|photo|chart|source)\b[\s.:#-]*",
    re.IGNORECASE,
)
TABLE_CAPTION_RE = re.compile(r"^table\b[\s.:#-]*", re.IGNORECASE)
VISUAL_CAPTION_RE = re.compile(
    r"^(?:fig(?:ure)?\.?|exhibit|map|photo|chart)\b[\s.:#-]*",
    re.IGNORECASE,
)
CAPTION_IMAGE_MAX_GAP = 48.0
CAPTION_MIN_HORIZONTAL_OVERLAP = 0.15


def clean_region_text(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def bbox_area(coordinates: list[float] | tuple[float, ...] | None) -> float:
    if not coordinates or len(coordinates) != 4:
        return 0.0
    x0, y0, x1, y1 = coordinates
    return max(0.0, float(x1) - float(x0)) * max(0.0, float(y1) - float(y0))


def area_ratio(area: float, page_area: float) -> float:
    if page_area <= 0:
        return 0.0
    return round(min(1.0, max(0.0, area / page_area)), 4)


def horizontal_overlap_ratio(a: list[float], b: list[float]) -> float:
    overlap = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    narrower = max(1.0, min(a[2] - a[0], b[2] - b[0]))
    return overlap / narrower


def vertical_gap(a: list[float], b: list[float]) -> float:
    if a[3] < b[1]:
        return b[1] - a[3]
    if b[3] < a[1]:
        return a[1] - b[3]
    return 0.0


def near_image(coordinates: list[float] | None, images: list[dict[str, Any]]) -> bool:
    if not coordinates:
        return False
    for image in images:
        image_box = image.get("coordinates") or []
        if len(image_box) != 4:
            continue
        if horizontal_overlap_ratio(coordinates, image_box) < CAPTION_MIN_HORIZONTAL_OVERLAP:
            continue
        if vertical_gap(coordinates, image_box) <= CAPTION_IMAGE_MAX_GAP:
            return True
    return False


def is_image_caption(region: SourceRegion, images: list[dict[str, Any]]) -> bool:
    text = clean_region_text(region.text)
    return bool(CAPTION_RE.match(text) and near_image(region.coordinates, images))


def count_vector_shapes(drawings: list[dict[str, Any]]) -> tuple[int, int]:
    line_count = 0
    rect_count = 0
    for drawing in drawings:
        for item in drawing.get("items", []) or []:
            if not item:
                continue
            op = item[0]
            if op == "l":
                line_count += 1
            elif op in {"re", "qu"}:
                rect_count += 1
            else:
                line_count += 1
    return line_count, rect_count


def short_block_alignment_score(regions: list[SourceRegion]) -> tuple[int, int, int]:
    short_blocks = []
    for region in regions:
        text = clean_region_text(region.text)
        if not region.coordinates or not text:
            continue
        if len(text.split()) <= 8:
            short_blocks.append(region)
    x_positions = {
        round((region.coordinates or [0])[0] / 8) * 8
        for region in short_blocks
    }
    y_positions = {
        round((region.coordinates or [0, 0])[1] / 8) * 8
        for region in short_blocks
    }
    return len(short_blocks), len(x_positions), len(y_positions)


def analyze_page(
    page_number: int,
    page_width: float,
    page_height: float,
    regions: list[SourceRegion],
    images: list[dict[str, Any]],
    drawings: list[dict[str, Any]],
) -> PageAnalysis:
    page_area = max(1.0, page_width * page_height)
    text_regions = [
        region for region in regions
        if region.kind != "image_placeholder" and clean_region_text(region.text)
    ]
    text_chars = sum(len(clean_region_text(region.text)) for region in text_regions)
    text_block_count = len(text_regions)
    text_area = sum(bbox_area(region.coordinates) for region in text_regions)
    image_areas = [bbox_area(image.get("coordinates")) for image in images]
    image_area = sum(image_areas)
    largest_image_area = max(image_areas, default=0.0)
    vector_line_count, vector_rect_count = count_vector_shapes(drawings)
    text_area_ratio = area_ratio(text_area, page_area)
    image_area_ratio = area_ratio(image_area, page_area)
    largest_image_area_ratio = area_ratio(largest_image_area, page_area)
    short_blocks, repeated_x_positions, repeated_y_positions = short_block_alignment_score(
        text_regions
    )

    signals: list[str] = []
    page_kinds: list[str] = []

    if text_chars == 0 and not images and vector_line_count == 0 and vector_rect_count == 0:
        page_kinds.append("empty")
        signals.append("no_text_images_or_vectors")
    if text_chars >= 200 or text_block_count >= 4:
        page_kinds.append("text")
        signals.append(f"text_chars={text_chars}")
    if images or image_area_ratio >= 0.05:
        page_kinds.append("image")
        signals.append(f"image_count={len(images)}")
        signals.append(f"image_area_ratio={image_area_ratio}")
    if text_chars < 50 and largest_image_area_ratio >= 0.65:
        page_kinds.append("scanned")
        signals.append(f"largest_image_area_ratio={largest_image_area_ratio}")
    elif text_block_count == 0 and image_area_ratio >= 0.5:
        page_kinds.append("scanned")
        signals.append(f"image_only_area_ratio={image_area_ratio}")

    caption_texts = [clean_region_text(region.text) for region in text_regions]
    has_table_caption = any(TABLE_CAPTION_RE.match(text) for text in caption_texts)
    has_visual_caption = any(VISUAL_CAPTION_RE.match(text) for text in caption_texts)
    aligned_short_blocks = short_blocks >= 8 and repeated_x_positions >= 3
    vector_table_like = vector_line_count >= 20 or vector_rect_count >= 8
    if has_table_caption or aligned_short_blocks or vector_table_like:
        page_kinds.append("table_candidate")
        if has_table_caption:
            signals.append("caption:Table")
        if aligned_short_blocks:
            signals.append(
                f"short_block_alignment={short_blocks}/{repeated_x_positions}"
            )
        if vector_table_like:
            signals.append(
                f"vector_shapes={vector_line_count + vector_rect_count}"
            )

    if (
        image_area_ratio >= 0.2
        or largest_image_area_ratio >= 0.3
        or has_visual_caption
        or vector_line_count >= 50
    ):
        page_kinds.append("visual_candidate")
        if has_visual_caption:
            signals.append("visual_caption")
        if vector_line_count >= 50:
            signals.append(f"vector_line_count={vector_line_count}")

    if len({kind for kind in page_kinds if kind != "mixed"}) > 1:
        page_kinds.append("mixed")
    if not page_kinds:
        page_kinds.append("text")
        signals.append("fallback:text")

    needs_ocr = "scanned" in page_kinds or (
        text_chars < 100 and image_area_ratio >= 0.35
    )
    needs_table_extraction = "table_candidate" in page_kinds
    needs_vlm = "visual_candidate" in page_kinds or (
        "scanned" in page_kinds and image_area_ratio >= 0.5
    )
    confidence = "high" if signals else "low"
    if page_kinds == ["text"] and text_chars < 200:
        confidence = "medium"

    return PageAnalysis(
        page=page_number,
        page_kinds=page_kinds,
        text_chars=text_chars,
        text_block_count=text_block_count,
        text_area_ratio=text_area_ratio,
        image_count=len(images),
        image_area_ratio=image_area_ratio,
        largest_image_area_ratio=largest_image_area_ratio,
        vector_line_count=vector_line_count,
        vector_rect_count=vector_rect_count,
        needs_ocr=needs_ocr,
        needs_table_extraction=needs_table_extraction,
        needs_vlm=needs_vlm,
        confidence=confidence,
        signals=signals,
    )
