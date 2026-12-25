"""
Sheet music folder scanner & combined-PDF part auto-detector.
Supports:
  1) Root folder -> Song subfolders -> Split part PDFs
  2) Root folder -> Song subfolders -> Combined (Full Score + Parts) PDF
  3) Flat PDFs directly inside root folder
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pymupdf

from core.instruments import PartSpec, score_match


@dataclass
class PdfInfo:
    path: Path
    page_count: int = 0
    is_combined_candidate: bool = False


@dataclass
class SongFolder:
    title: str
    folder_path: Path
    pdf_files: List[PdfInfo] = field(default_factory=list)
    mode: str = "split"  # "split" | "combined" | "mixed"

    @property
    def summary_badge(self) -> str:
        n = len(self.pdf_files)
        if self.mode == "combined":
            pages = self.pdf_files[0].page_count if self.pdf_files else 0
            return f"합본 PDF ({pages}쪽)"
        if self.mode == "mixed":
            return f"혼합 ({n}개 PDF)"
        return f"파트별 ({n}개 PDF)"


@dataclass
class PartMatchItem:
    song_title: str
    song_folder: Path
    part: PartSpec
    pdf_path: Optional[Path] = None
    start_page: int = 1      # 1-based inclusive
    end_page: int = 1        # 1-based inclusive
    total_pdf_pages: int = 0
    status: str = "missing"  # "matched" | "combined_auto" | "combined_manual" | "missing"
    note: str = ""

    @property
    def page_count(self) -> int:
        if not self.pdf_path or self.status == "missing":
            return 0
        return max(0, self.end_page - self.start_page + 1)

    @property
    def range_label(self) -> str:
        if not self.pdf_path or self.status == "missing":
            return "-"
        if self.start_page == 1 and self.end_page == self.total_pdf_pages:
            return f"전체 ({self.total_pdf_pages}쪽)"
        return f"p.{self.start_page}~{self.end_page} ({self.page_count}쪽)"

    @property
    def status_label(self) -> str:
        mapping = {
            "matched": "자동 매칭",
            "combined_auto": "합본 자동 인식",
            "combined_manual": "수동 범위 지정",
            "missing": "파일/범위 필요",
        }
        return mapping.get(self.status, self.status)


STAGING_DIR_NAME = "_임시수집"


def get_pdf_page_count(pdf_path: Path) -> int:
    try:
        with pymupdf.open(pdf_path) as doc:
            return len(doc)
    except Exception:
        return 0


def scan_library(root_dir: Path) -> List[SongFolder]:
    """Scan a root sheet music directory and return discovered songs."""
    if not root_dir.exists() or not root_dir.is_dir():
        return []

    songs: List[SongFolder] = []

    # 1. Subfolders = Songs
    subfolders = sorted(
        [
            p for p in root_dir.iterdir()
            if p.is_dir() and not p.name.startswith(".") and p.name != STAGING_DIR_NAME
        ],
        key=lambda p: p.name.lower(),
    )
    for folder in subfolders:
        pdfs = sorted(
            [p for p in folder.rglob("*.pdf") if p.is_file()],
            key=lambda p: p.name.lower(),
        )
        if not pdfs:
            continue

        pdf_infos: List[PdfInfo] = []
        for pdf_p in pdfs:
            pc = get_pdf_page_count(pdf_p)
            is_comb = len(pdfs) == 1 and pc >= 6
            pdf_infos.append(PdfInfo(path=pdf_p, page_count=pc, is_combined_candidate=is_comb))

        if len(pdf_infos) == 1:
            mode = "combined" if pdf_infos[0].page_count >= 6 else "split"
        else:
            has_large = any(info.page_count >= 25 for info in pdf_infos)
            mode = "mixed" if has_large else "split"

        songs.append(SongFolder(title=folder.name, folder_path=folder, pdf_files=pdf_infos, mode=mode))

    # 2. Direct PDFs inside root_dir (fallback if user didn't put them in subfolders)
    direct_pdfs = sorted(
        [p for p in root_dir.iterdir() if p.is_file() and p.suffix.lower() == ".pdf"],
        key=lambda p: p.name.lower(),
    )
    for pdf_p in direct_pdfs:
        pc = get_pdf_page_count(pdf_p)
        info = PdfInfo(path=pdf_p, page_count=pc, is_combined_candidate=(pc >= 6))
        songs.append(
            SongFolder(
                title=pdf_p.stem,
                folder_path=root_dir,
                pdf_files=[info],
                mode="combined" if pc >= 6 else "split",
            )
        )

    return songs


def _detect_part_in_combined_pdf(pdf_path: Path, part: PartSpec) -> Optional[Tuple[int, int, str]]:
    """
    Attempt to locate a part's (start_page, end_page, note) inside a combined PDF.
    Strategy 1: PDF Table of Contents (Bookmarks)
    Strategy 2: Top-of-page header text matching
    Returns 1-based inclusive (start_page, end_page, note) or None.
    """
    try:
        doc = pymupdf.open(pdf_path)
    except Exception:
        return None

    try:
        total_pages = len(doc)
        if total_pages == 0:
            return None

        # Strategy 1: Bookmarks / TOC
        toc = doc.get_toc()  # list of [level, title, page_1based]
        if toc:
            best_idx = -1
            best_score = 0
            for idx, entry in enumerate(toc):
                if len(entry) < 3:
                    continue
                title, page_num = str(entry[1]), int(entry[2])
                if page_num < 1 or page_num > total_pages:
                    continue
                sc = score_match(title, part)
                if sc > best_score:
                    best_score = sc
                    best_idx = idx

            if best_idx >= 0 and best_score >= 50:
                start_p = int(toc[best_idx][2])
                level = int(toc[best_idx][0])
                end_p = total_pages
                for next_entry in toc[best_idx + 1:]:
                    if len(next_entry) >= 3 and int(next_entry[0]) <= level:
                        next_p = int(next_entry[2])
                        if next_p > start_p:
                            end_p = next_p - 1
                            break
                return (start_p, max(start_p, end_p), f"북마크 인식: {toc[best_idx][1]}")

        # Strategy 2: Page-top header text scan (for digital/text-embedded PDFs)
        # Look at top 22% of each page to detect where parts begin.
        matched_pages: List[int] = []
        for pno in range(total_pages):
            page = doc[pno]
            rect = page.rect
            clip = pymupdf.Rect(rect.x0, rect.y0, rect.x1, rect.y0 + rect.height * 0.24)
            header_text = page.get_text("text", clip=clip).strip()
            if not header_text:
                continue
            # Check each line of the header
            lines = [ln.strip() for ln in header_text.splitlines() if ln.strip()][:5]
            if any(score_match(ln, part) >= 75 for ln in lines):
                matched_pages.append(pno + 1)

        if matched_pages:
            # Group contiguous or near-contiguous matched pages (allow 1-page gap for blank/title)
            start_p = matched_pages[0]
            end_p = matched_pages[0]
            for p in matched_pages[1:]:
                if p <= end_p + 2:
                    end_p = p
                else:
                    break
            return (start_p, end_p, "페이지 상단 텍스트 자동 인식")

        return None
    finally:
        doc.close()


def match_part_for_song(song: SongFolder, part: PartSpec) -> PartMatchItem:
    """
    Find the best PDF & page range for a given (SongFolder, PartSpec).
    1) Try matching individual PDF filenames in the song folder.
    2) If no filename match, inspect combined PDF candidate(s) via TOC/header scan.
    3) If still not found, attach the combined PDF (if present) with 'missing' status
       so the user can easily pick the page range visually.
    """
    # Step 1: Match by filename among split PDFs
    best_pdf: Optional[PdfInfo] = None
    best_score = 0
    for info in song.pdf_files:
        sc = score_match(info.path.stem, part)
        if sc > best_score:
            best_score = sc
            best_pdf = info

    if best_pdf is not None and best_score >= 50:
        pc = max(1, best_pdf.page_count)
        return PartMatchItem(
            song_title=song.title,
            song_folder=song.folder_path,
            part=part,
            pdf_path=best_pdf.path,
            start_page=1,
            end_page=pc,
            total_pdf_pages=pc,
            status="matched",
            note="파일명 자동 매칭",
        )

    # Step 2: Check combined PDF candidates (largest PDF first)
    candidates = sorted(song.pdf_files, key=lambda x: x.page_count, reverse=True)
    for info in candidates:
        if info.page_count < 2:
            continue
        detected = _detect_part_in_combined_pdf(info.path, part)
        if detected:
            sp, ep, note = detected
            return PartMatchItem(
                song_title=song.title,
                song_folder=song.folder_path,
                part=part,
                pdf_path=info.path,
                start_page=sp,
                end_page=ep,
                total_pdf_pages=info.page_count,
                status="combined_auto",
                note=note,
            )

    # Step 3: Not automatically matched; if there's a combined PDF, pre-link it for manual picking
    if len(song.pdf_files) == 1 and song.pdf_files[0].page_count > 0:
        only_pdf = song.pdf_files[0]
        return PartMatchItem(
            song_title=song.title,
            song_folder=song.folder_path,
            part=part,
            pdf_path=only_pdf.path,
            start_page=1,
            end_page=only_pdf.page_count,
            total_pdf_pages=only_pdf.page_count,
            status="missing",
            note="합본 PDF — 페이지 범위 직접 지정 필요",
        )

    return PartMatchItem(
        song_title=song.title,
        song_folder=song.folder_path,
        part=part,
        pdf_path=None,
        start_page=1,
        end_page=1,
        total_pdf_pages=0,
        status="missing",
        note="일치하는 파트 PDF 없음 (직접 선택 가능)",
    )
