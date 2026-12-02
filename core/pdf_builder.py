"""
PDF Builder for Creatore di Parti.
Merges selected songs' matched PDF pages into 1 pure sheet-music PDF per selected part.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import pymupdf

from core.instruments import PartSpec
from core.scanner import PartMatchItem


def sanitize_filename(name: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|]+', "_", name).strip()
    return cleaned or "Part"


def build_part_pdf(items: List[PartMatchItem], output_path: Path) -> Tuple[int, int]:
    """
    Merge all valid PartMatchItems (in exact list order) into a single PDF.
    Returns (merged_song_count, total_pages).
    Pure sheet music only (no cover or TOC pages).
    """
    out_doc = pymupdf.open()
    merged_songs = 0
    try:
        for item in items:
            if not item.pdf_path or not item.pdf_path.exists():
                continue
            if item.status == "missing":
                continue

            with pymupdf.open(item.pdf_path) as src:
                total = len(src)
                if total == 0:
                    continue
                s_idx = max(0, min(item.start_page - 1, total - 1))
                e_idx = max(s_idx, min(item.end_page - 1, total - 1))
                out_doc.insert_pdf(src, from_page=s_idx, to_page=e_idx)
                merged_songs += 1

        page_total = len(out_doc)
        if page_total > 0:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            out_doc.save(output_path, garbage=3, deflate=True)
        return merged_songs, page_total
    finally:
        out_doc.close()


def build_all_parts(
    part_plans: List[Tuple[PartSpec, List[PartMatchItem]]],
    output_dir: Path,
    file_prefix: str = "",
    progress_cb: Optional[Callable[[int, int, str], None]] = None,
) -> List[Tuple[str, Path, int, int]]:
    """
    Build one merged PDF per part in `part_plans`.
    Returns list of (part_label, output_path, merged_songs, total_pages).
    """
    results: List[Tuple[str, Path, int, int]] = []
    total_parts = len(part_plans)
    prefix = sanitize_filename(file_prefix) + "_" if file_prefix.strip() else ""

    for idx, (part, items) in enumerate(part_plans, start=1):
        if progress_cb:
            progress_cb(idx, total_parts, f"{part.name_en} 생성 중...")

        filename = f"{prefix}{sanitize_filename(part.name_en)}.pdf"
        out_path = output_dir / filename
        merged_songs, total_pages = build_part_pdf(items, out_path)
        results.append((part.display_label, out_path, merged_songs, total_pages))

    return results
