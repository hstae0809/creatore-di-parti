from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Sequence

from core.instruments import ORCHESTRA_PARTS, PartSpec
from core.scanner import SongFolder, match_part_for_song


@dataclass
class SongInventoryRow:
    song_title: str
    mode_label: str
    pdf_count: int
    total_pages: int
    matched_parts: List[str] = field(default_factory=list)
    part_status: Dict[str, str] = field(default_factory=dict)


def build_song_inventory(
    songs: Sequence[SongFolder],
    parts: Sequence[PartSpec] = ORCHESTRA_PARTS,
) -> List[SongInventoryRow]:
    rows: List[SongInventoryRow] = []
    for song in songs:
        total_pages = sum(info.page_count for info in song.pdf_files)
        matched_names: List[str] = []
        status_map: Dict[str, str] = {}
        for part in parts:
            res = match_part_for_song(song, part)
            if res.status != "missing":
                matched_names.append(part.name_ko)
                status_map[part.id] = f"O ({res.page_count}p)"
            else:
                status_map[part.id] = "-"
        rows.append(
            SongInventoryRow(
                song_title=song.title,
                mode_label=song.summary_badge,
                pdf_count=len(song.pdf_files),
                total_pages=total_pages,
                matched_parts=matched_names,
                part_status=status_map,
            )
        )
    return rows


def export_inventory_csv(
    rows: Sequence[SongInventoryRow],
    out_path: Path,
    parts: Sequence[PartSpec] = ORCHESTRA_PARTS,
) -> Path:
    headers = [
        "곡 제목",
        "구성 방식",
        "PDF 수",
        "총 페이지",
        "보유 파트 수",
        "보유 파트 목록",
    ] + [p.name_ko for p in parts]

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for row in rows:
            base = [
                row.song_title,
                row.mode_label,
                row.pdf_count,
                row.total_pages,
                len(row.matched_parts),
                ", ".join(row.matched_parts) if row.matched_parts else "-",
            ]
            per_part = [row.part_status.get(p.id, "-") for p in parts]
            writer.writerow(base + per_part)
    return out_path
