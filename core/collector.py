from __future__ import annotations

from dataclasses import dataclass, field
from difflib import SequenceMatcher
import hashlib
import os
from pathlib import Path
import re
import shutil
from typing import Callable, Dict, Iterable, List, Optional, Tuple
import unicodedata

import pymupdf

from core.instruments import ORCHESTRA_PARTS, PartSpec, normalize_text, score_match
from core.scanner import STAGING_DIR_NAME, get_pdf_page_count


SKIP_DIR_NAMES = {
    "$recycle.bin",
    "system volume information",
    "windows",
    "program files",
    "program files (x86)",
    "programdata",
    "appdata",
    "node_modules",
    ".git",
    "__pycache__",
    ".venv",
    "venv",
    "site-packages",
    "perflogs",
    "recovery",
}

SHEET_KEYWORDS = (
    "악보",
    "총보",
    "파트보",
    "관현악",
    "관악파트",
    "현악파트",
    "교향곡",
    "협주곡",
    "서곡",
    "행진곡",
    "소나타",
    "모음곡",
    "찬양",
    "찬송가",
    "합창",
    "콘티",
    "보잉",
    "오케",
    "오케스트라",
    "엑섭",
    "excerpt",
    "score",
    "sheet music",
    "parts",
    "partitura",
    "partitur",
    "symphony",
    "sinfonie",
    "concerto",
    "konzert",
    "overture",
    "ouverture",
    "march",
    "sonata",
    "suite",
    "quartet",
    "quintet",
    "trio",
    "etude",
    "nocturne",
    "waltz",
    "prelude",
    "fugue",
    "cantata",
    "requiem",
    "canon",
    "czardas",
    "orchestra",
    "philharmonic",
    "imslp",
    "bwv",
    "hob",
)

NOTATOR_SIGNATURES = (
    "musescore",
    "finale",
    "sibelius",
    "dorico",
    "lilypond",
    "noteworthy",
    "guitar pro",
    "capella",
    "encore",
    "notion",
    "imslp",
    "scorecloud",
    "flat.io",
)

TEMPO_AND_MUSIC_TERMS = (
    "allegro",
    "andante",
    "adagio",
    "moderato",
    "presto",
    "largo",
    "vivace",
    "maestoso",
    "allegretto",
    "andantino",
    "tacet",
    "pizz",
    "arco",
    "cresc",
    "ritard",
    "fermata",
    "da capo",
    "dal segno",
    "fine",
    "dolce",
    "espressivo",
    "marcato",
    "staccato",
    "legato",
)

NON_SHEET_KEYWORDS = (
    "이력서",
    "계약서",
    "영수증",
    "세금계산서",
    "명세서",
    "보고서",
    "강의자료",
    "매뉴얼",
    "안내문",
    "신청서",
    "견적서",
    "배치도",
    "예배배치",
    "출결보고",
    "플래너",
    "교재",
    "상담지",
    "필사본",
    "시험",
    "숙제",
    "운영평가서",
    "공고문",
    "채용 공고",
    "직무기술서",
    "가이드북",
    "포트폴리오",
    "기획안",
    "invoice",
    "receipt",
    "resume",
    "contract",
    "manual",
    "syllabus",
)

EXTRA_PART_TOKENS = (
    "clarinet in bb",
    "clarinet in a",
    "clarinet in b",
    "bass trombone",
    "english horn",
    "french horn",
    "double bass",
    "violoncello",
    "clarinetto",
    "violin i",
    "violin ii",
    "violin 1",
    "violin 2",
    "flute",
    "oboe",
    "bassoon",
    "clarinet",
    "trumpet",
    "trombone",
    "tuba",
    "timpani",
    "viola",
    "cello",
    "horn",
    "piano",
    "harp",
    "percussion",
    "cla 1 2 3",
    "cla 1 2",
    "cl 1",
    "cl 2",
    "cl1",
    "cl2",
    "cl3",
)

ALL_SORTED_ALIASES: Tuple[str, ...] = tuple(
    sorted(
        {
            normalize_text(alias)
            for part in ORCHESTRA_PARTS
            for alias in part.aliases
            if len(normalize_text(alias)) >= 3
        }
        | {normalize_text(tok) for tok in EXTRA_PART_TOKENS},
        key=len,
        reverse=True,
    )
)


UNCLASSIFIED_FOLDER_NAME = "_미분류"


@dataclass
class SheetCandidate:
    path: Path
    page_count: int
    score: int
    confidence: str
    reasons: List[str] = field(default_factory=list)
    detected_part: str = ""
    inferred_song: str = ""


@dataclass
class StagingItem:
    path: Path
    page_count: int
    detected_part: str
    inferred_song: str
    suggested_folder: str
    is_existing_folder: bool
    match_reason: str
    needs_review: bool = False


def get_telegram_download_dir() -> Optional[Path]:
    tg = Path.home() / "Downloads" / "Telegram Desktop"
    if tg.exists() and tg.is_dir():
        return tg
    return None


def get_default_scan_dirs() -> List[Path]:
    home = Path.home()
    candidates: List[Path] = []
    tg = get_telegram_download_dir()
    if tg is not None:
        candidates.append(tg)
    candidates.extend([home / "Downloads", home / "Desktop", home / "Documents"])
    result: List[Path] = []
    seen: set[str] = set()
    for p in candidates:
        if p.exists() and p.is_dir():
            key = str(p.resolve()).lower()
            if key not in seen:
                seen.add(key)
                result.append(p)
    return result


def get_staging_dir(library_dir: Path) -> Path:
    return library_dir / STAGING_DIR_NAME


def sanitize_folder_name(name: str) -> str:
    nfc = unicodedata.normalize("NFC", name)
    cleaned = re.sub(r'[\\/:*?"<>|]+', " ", nfc).strip()
    cleaned = re.sub(r"\s+", " ", cleaned).strip(". ")
    return cleaned or UNCLASSIFIED_FOLDER_NAME


def normalize_filename_nfc(filename: str) -> str:
    nfc = unicodedata.normalize("NFC", filename)
    cleaned = re.sub(r'[\\/:*?"<>|]+', "_", nfc).strip()
    return cleaned or "unnamed.pdf"


def _is_meaningless_title(text: str) -> bool:
    norm = normalize_text(text)
    if not norm or len(norm) < 2:
        return True
    if re.fullmatch(r"[\d\s_\-\.]+", norm):
        return True
    if re.fullmatch(r"(notes?|img|scan|doc|document|file|copy|new|untitled|pdf)\s*[\d\s_\-]*", norm):
        return True
    if re.fullmatch(r"[0-9a-f]{8,}", norm.replace(" ", "")):
        return True
    if detect_best_part(norm) is not None:
        rem = f" {norm} "
        for alias in ALL_SORTED_ALIASES:
            rem = re.sub(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", " ", rem)
        rem = re.sub(r"\b(in|bb|eb|f|c|a|no|part|parts|score|solo|1|2|3|4|i|ii|iii|iv)\b", " ", rem)
        rem = re.sub(r"\s+", " ", rem).strip()
        if len(rem) < 2:
            return True
    return False


def _extract_pdf_title(pdf_path: Path) -> Optional[str]:
    try:
        with pymupdf.open(pdf_path) as doc:
            if len(doc) == 0:
                return None
            page = doc[0]
            top_limit = page.rect.height * 0.36
            data = page.get_text("dict")
            candidates: List[Tuple[float, float, str]] = []
            for block in data.get("blocks", []):
                if block.get("type") != 0:
                    continue
                for line in block.get("lines", []):
                    bbox = line.get("bbox", (0, 0, 0, 0))
                    if bbox[1] > top_limit:
                        continue
                    spans = line.get("spans", [])
                    if not spans:
                        continue
                    text = "".join(str(sp.get("text", "")) for sp in spans).strip()
                    text = unicodedata.normalize("NFC", text)
                    if len(text) < 2 or len(text) > 70:
                        continue
                    if _is_meaningless_title(text):
                        continue
                    if re.search(r"(?i)^(arr\.|arranged|composed|words|music|copyright|©|page\s*\d+|p\.\s*\d+)", text):
                        continue
                    max_size = max(float(sp.get("size", 0.0)) for sp in spans)
                    if max_size >= 11.0:
                        candidates.append((max_size, -bbox[1], text))
            if not candidates:
                return None
            candidates.sort(reverse=True)
            return sanitize_folder_name(candidates[0][2])
    except Exception:
        return None


def compute_sha256(file_path: Path) -> str:
    h = hashlib.sha256()
    with file_path.open("rb") as f:
        while True:
            chunk = f.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def detect_best_part(text: str) -> Optional[PartSpec]:
    best_part: Optional[PartSpec] = None
    best_score = 0
    for part in ORCHESTRA_PARTS:
        sc = score_match(text, part)
        if sc > best_score:
            best_score = sc
            best_part = part
    if best_part is not None and best_score >= 50:
        return best_part
    return None


def _has_vector_staff_lines(page: pymupdf.Page) -> bool:
    try:
        drawings = page.get_drawings()
    except Exception:
        return False
    if not drawings:
        return False
    min_width = page.rect.width * 0.42
    ys: List[float] = []
    for d in drawings:
        rect = d.get("rect")
        if rect is None:
            continue
        w = rect.width
        h = rect.height
        if w >= min_width and h <= 2.5:
            ys.append(round(rect.y0, 1))
    if len(ys) < 15:
        return False
    ys.sort()
    staff_groups = 0
    run = 1
    for i in range(1, len(ys)):
        gap = ys[i] - ys[i - 1]
        if 1.0 <= gap <= 12.0:
            run += 1
            if run == 5:
                staff_groups += 1
        elif gap > 12.0:
            run = 1
    return staff_groups >= 2


def _has_raster_staff_lines(page: pymupdf.Page) -> bool:
    try:
        pix = page.get_pixmap(matrix=pymupdf.Matrix(0.5, 0.5), colorspace=pymupdf.csGRAY, alpha=False)
    except Exception:
        return False
    w = pix.width
    h = pix.height
    if w < 100 or h < 100:
        return False
    samples = pix.samples
    threshold_px = int(w * 0.36)
    dark_rows: List[int] = []
    for y in range(h):
        row_start = y * w
        row_slice = samples[row_start: row_start + w]
        dark_cnt = sum(1 for b in row_slice if b < 170)
        if dark_cnt >= threshold_px:
            dark_rows.append(y)

    if len(dark_rows) < 15:
        return False

    line_centers: List[float] = []
    grp_start = dark_rows[0]
    grp_end = dark_rows[0]
    for y in dark_rows[1:]:
        if y <= grp_end + 1:
            grp_end = y
        else:
            if grp_end - grp_start <= 3:
                line_centers.append((grp_start + grp_end) / 2.0)
            grp_start = y
            grp_end = y
    if grp_end - grp_start <= 3:
        line_centers.append((grp_start + grp_end) / 2.0)

    if len(line_centers) < 10:
        return False

    staff_groups = 0
    i = 0
    n = len(line_centers)
    while i + 4 < n:
        g1 = line_centers[i + 1] - line_centers[i]
        g2 = line_centers[i + 2] - line_centers[i + 1]
        g3 = line_centers[i + 3] - line_centers[i + 2]
        g4 = line_centers[i + 4] - line_centers[i + 3]
        gaps = (g1, g2, g3, g4)
        if all(2.0 <= g <= 12.0 for g in gaps) and (max(gaps) - min(gaps) <= 2.5):
            staff_groups += 1
            i += 5
        else:
            i += 1
    return staff_groups >= 2


def infer_song_title(pdf_path: Path) -> str:
    stem = unicodedata.normalize("NFC", pdf_path.stem)

    if " - " in stem:
        left, right = stem.rsplit(" - ", 1)
        if detect_best_part(right) is not None or any(tok in normalize_text(right) for tok in EXTRA_PART_TOKENS):
            if not _is_meaningless_title(left):
                return sanitize_folder_name(left)

    norm = normalize_text(stem)
    work = f" {norm} "
    for alias in ALL_SORTED_ALIASES:
        pattern = r"(?<!\w)" + re.escape(alias) + r"(?!\w)"
        work = re.sub(pattern, " ", work)
    work = re.sub(r"\b(part|parts|score|full|pdf|imslp\d*|pmlp\d*|solo|sheet|music|for|in|bb|and)\b", " ", work)
    work = re.sub(r"\s+", " ", work).strip()

    if not _is_meaningless_title(work):
        pretty = re.sub(r"[_\-]+", " ", stem)
        for alias in ALL_SORTED_ALIASES:
            if len(alias) >= 4:
                pretty = re.sub(r"(?i)(?<!\w)" + re.escape(alias) + r"(?!\w)", " ", pretty)
        pretty = re.sub(r"(?i)\b(parts?|cl\s*\d|cla\s*[\d,\s]+|in\s+b[b♭]?)\b", " ", pretty)
        pretty = re.sub(r"[\(\[\{]\s*[\)\]\}]", " ", pretty)
        pretty = re.sub(r"\s+", " ", pretty).strip(" -_.")
        if not _is_meaningless_title(pretty):
            return sanitize_folder_name(pretty)
        return sanitize_folder_name(work)

    pdf_title = _extract_pdf_title(pdf_path)
    if pdf_title:
        return pdf_title

    parent_name = unicodedata.normalize("NFC", pdf_path.parent.name)
    skip_parents = {STAGING_DIR_NAME.lower(), "telegram desktop", "downloads", "desktop", "documents"}
    if parent_name and parent_name.lower() not in skip_parents and not _is_meaningless_title(parent_name):
        return sanitize_folder_name(parent_name)

    return UNCLASSIFIED_FOLDER_NAME


def inspect_pdf_as_sheet(pdf_path: Path, include_all_pdfs: bool = False) -> Optional[SheetCandidate]:
    stem_norm = normalize_text(pdf_path.stem)
    parent_norm = normalize_text(pdf_path.parent.name)
    combined_name = f"{parent_norm} {stem_norm}".strip()

    score = 0
    reasons: List[str] = []

    matched_part = detect_best_part(pdf_path.stem)
    if matched_part is not None:
        score += 45
        reasons.append(f"파일명 파트({matched_part.name_ko})")

    kw_hits = sum(1 for kw in SHEET_KEYWORDS if kw in combined_name)
    if re.search(r"\b(op|kv)\s*\d+", combined_name):
        kw_hits += 1
    if kw_hits >= 2:
        score += 50
        reasons.append("악보·클래식 키워드(복수)")
    elif kw_hits == 1:
        score += 35
        reasons.append("악보·클래식 키워드")

    if re.search(r"\b(cla|cl)\s*[1-3]\b", stem_norm):
        score += 35
        reasons.append("클라리넷 약어")

    is_explicit_non_sheet = any(kw in stem_norm for kw in NON_SHEET_KEYWORDS)

    page_count = 0
    has_notator = False
    has_staff = False
    header_part: Optional[PartSpec] = None
    header_music_hits = 0
    sample_text = ""

    try:
        with pymupdf.open(pdf_path) as doc:
            page_count = len(doc)
            if page_count == 0:
                return None

            meta = doc.metadata or {}
            meta_blob = " ".join(
                str(meta.get(k, "") or "") for k in ("creator", "producer", "title", "subject", "keywords")
            ).lower()
            for sig in NOTATOR_SIGNATURES:
                if sig in meta_blob:
                    has_notator = True
                    score += 50
                    reasons.append(f"악보 제작기({sig})")
                    break

            check_pages = min(2, page_count)
            for idx in range(check_pages):
                page = doc[idx]
                if not has_staff and _has_vector_staff_lines(page):
                    has_staff = True
                    score += 45
                    reasons.append("벡터 오선 감지")

                rect = page.rect
                clip = pymupdf.Rect(rect.x0, rect.y0, rect.x1, rect.y0 + rect.height * 0.30)
                txt = page.get_text("text", clip=clip).strip()
                if txt:
                    sample_text += " " + unicodedata.normalize("NFC", txt).lower()
                    if header_part is None:
                        for ln in txt.splitlines()[:6]:
                            hp = detect_best_part(ln)
                            if hp is not None:
                                header_part = hp
                                break
                    for term in TEMPO_AND_MUSIC_TERMS:
                        if re.search(r"\b" + re.escape(term) + r"\b", txt.lower()):
                            header_music_hits += 1

            if not has_staff and not is_explicit_non_sheet and score < 70:
                for idx in range(min(2, page_count)):
                    if _has_raster_staff_lines(doc[idx]):
                        has_staff = True
                        score += 45
                        reasons.append("스캔 오선 감지")
                        break
    except Exception:
        return None

    if header_part is not None:
        score += 30
        reasons.append(f"상단 파트({header_part.name_ko})")
        if matched_part is None:
            matched_part = header_part

    if header_music_hits >= 1:
        score += min(25, header_music_hits * 12)
        reasons.append("음악 용어 감지")

    non_sheet_blob = f"{stem_norm} {sample_text[:300]}"
    if is_explicit_non_sheet:
        score -= 70
    elif not has_notator and not has_staff and any(kw in non_sheet_blob for kw in NON_SHEET_KEYWORDS):
        score -= 45

    if score < 45:
        if not include_all_pdfs:
            return None
        return SheetCandidate(
            path=pdf_path,
            page_count=page_count,
            score=max(0, score),
            confidence="직접확인",
            reasons=reasons or ["전체 PDF 표시 모드"],
            detected_part=matched_part.display_label if matched_part else "",
            inferred_song=infer_song_title(pdf_path),
        )

    final_score = min(100, score)
    confidence = "높음" if final_score >= 70 else "보통"
    return SheetCandidate(
        path=pdf_path,
        page_count=page_count,
        score=final_score,
        confidence=confidence,
        reasons=reasons,
        detected_part=matched_part.display_label if matched_part else "",
        inferred_song=infer_song_title(pdf_path),
    )


def _is_subpath(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except Exception:
        return False


def scan_pc_for_sheets(
    search_dirs: Iterable[Path],
    library_dir: Path,
    progress_cb: Optional[Callable[[int, int, str], None]] = None,
    cancel_check: Optional[Callable[[], bool]] = None,
    include_all_pdfs: bool = False,
) -> List[SheetCandidate]:
    pdf_paths: List[Path] = []
    seen: set[Path] = set()
    lib_resolved = library_dir.resolve()

    for root in search_dirs:
        if not root.exists() or not root.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            if cancel_check and cancel_check():
                return []
            current = Path(dirpath)
            if _is_subpath(current, lib_resolved):
                dirnames[:] = []
                continue
            dirnames[:] = [
                d for d in dirnames
                if not d.startswith(".")
                and d.lower() not in SKIP_DIR_NAMES
                and d != STAGING_DIR_NAME
            ]
            for fn in filenames:
                if fn.lower().endswith(".pdf"):
                    p = current / fn
                    try:
                        rp = p.resolve()
                    except Exception:
                        rp = p
                    if rp not in seen:
                        seen.add(rp)
                        pdf_paths.append(p)

    total = len(pdf_paths)
    results: List[SheetCandidate] = []
    for idx, pdf_p in enumerate(pdf_paths, start=1):
        if cancel_check and cancel_check():
            break
        if progress_cb:
            progress_cb(idx, total, pdf_p.name)
        cand = inspect_pdf_as_sheet(pdf_p, include_all_pdfs=include_all_pdfs)
        if cand is not None:
            results.append(cand)

    results.sort(key=lambda c: (-c.score, c.path.name.lower()))
    return results


def _unique_target_path(target_dir: Path, filename: str) -> Path:
    safe_filename = normalize_filename_nfc(filename)
    dest = target_dir / safe_filename
    if not dest.exists():
        return dest
    stem = Path(safe_filename).stem
    suffix = Path(safe_filename).suffix
    counter = 1
    while True:
        cand = target_dir / f"{stem}_{counter}{suffix}"
        if not cand.exists():
            return cand
        counter += 1


def _folder_hashes(folder: Path) -> Dict[str, Path]:
    hashes: Dict[str, Path] = {}
    if not folder.exists():
        return hashes
    for p in folder.glob("*.pdf"):
        if p.is_file():
            try:
                hashes[compute_sha256(p)] = p
            except Exception:
                pass
    return hashes


def stage_candidates(
    candidate_paths: Iterable[Path],
    library_dir: Path,
    move: bool = False,
) -> Tuple[List[Path], List[str], List[str]]:
    staging_dir = get_staging_dir(library_dir)
    staging_dir.mkdir(parents=True, exist_ok=True)
    existing_hashes = _folder_hashes(staging_dir)

    staged: List[Path] = []
    skipped: List[str] = []
    errors: List[str] = []

    for src in candidate_paths:
        try:
            if not src.exists():
                errors.append(f"{src.name}: 원본 파일을 찾을 수 없음")
                continue
            digest = compute_sha256(src)
            if digest in existing_hashes:
                skipped.append(f"{src.name}: 임시 폴더에 동일 파일 존재")
                continue
            dest = _unique_target_path(staging_dir, src.name)
            if move:
                shutil.move(str(src), str(dest))
            else:
                shutil.copy2(str(src), str(dest))
            existing_hashes[digest] = dest
            staged.append(dest)
        except Exception as exc:
            errors.append(f"{src.name}: {exc}")

    return staged, skipped, errors


def list_existing_song_folders(library_dir: Path) -> List[str]:
    if not library_dir.exists() or not library_dir.is_dir():
        return []
    seen: Dict[str, str] = {}
    for p in library_dir.iterdir():
        if p.is_dir() and not p.name.startswith(".") and p.name != STAGING_DIR_NAME:
            nfc = unicodedata.normalize("NFC", p.name)
            key = nfc.lower()
            if key not in seen or p.name == nfc:
                seen[key] = nfc
    return sorted(seen.values(), key=lambda s: s.lower())


def _resolve_existing_folder_path(library_dir: Path, target_nfc_name: str) -> Path:
    target_key = unicodedata.normalize("NFC", target_nfc_name).lower()
    if library_dir.exists() and library_dir.is_dir():
        exact_nfc = library_dir / target_nfc_name
        if exact_nfc.exists() and exact_nfc.is_dir():
            return exact_nfc
        for p in library_dir.iterdir():
            if p.is_dir() and unicodedata.normalize("NFC", p.name).lower() == target_key:
                return p
    return library_dir / target_nfc_name


def _title_similarity(a: str, b: str) -> float:
    na = normalize_text(a)
    nb = normalize_text(b)
    if not na or not nb:
        return 0.0
    if na == nb:
        return 1.0
    if len(na) >= 4 and len(nb) >= 4 and (na in nb or nb in na):
        return 0.85
    toks_a = set(na.split())
    toks_b = set(nb.split())
    jaccard = len(toks_a & toks_b) / max(1, len(toks_a | toks_b))
    seq = SequenceMatcher(None, na, nb).ratio()
    return max(seq, jaccard)


def build_staging_plan(library_dir: Path) -> List[StagingItem]:
    staging_dir = get_staging_dir(library_dir)
    if not staging_dir.exists() or not staging_dir.is_dir():
        return []

    existing_folders = list_existing_song_folders(library_dir)
    pdfs = sorted(
        [p for p in staging_dir.glob("*.pdf") if p.is_file()],
        key=lambda p: p.name.lower(),
    )

    items: List[StagingItem] = []
    new_clusters: List[str] = []

    for pdf_p in pdfs:
        pc = get_pdf_page_count(pdf_p)
        part = detect_best_part(pdf_p.stem)
        inferred = infer_song_title(pdf_p)

        if inferred == UNCLASSIFIED_FOLDER_NAME:
            items.append(
                StagingItem(
                    path=pdf_p,
                    page_count=pc,
                    detected_part=part.display_label if part else "-",
                    inferred_song=inferred,
                    suggested_folder=UNCLASSIFIED_FOLDER_NAME,
                    is_existing_folder=False,
                    match_reason="곡명 미인식 (직접 지정 필요)",
                    needs_review=True,
                )
            )
            continue

        best_folder = ""
        best_sim = 0.0
        for folder_name in existing_folders:
            sim = _title_similarity(inferred, folder_name)
            if sim > best_sim:
                best_sim = sim
                best_folder = folder_name

        if best_folder and best_sim >= 0.58:
            items.append(
                StagingItem(
                    path=pdf_p,
                    page_count=pc,
                    detected_part=part.display_label if part else "-",
                    inferred_song=inferred,
                    suggested_folder=best_folder,
                    is_existing_folder=True,
                    match_reason=f"기존 곡 매칭 ({int(best_sim * 100)}%)",
                    needs_review=False,
                )
            )
            continue

        matched_cluster = ""
        cluster_sim = 0.0
        for rep in new_clusters:
            sim = _title_similarity(inferred, rep)
            if sim > cluster_sim:
                cluster_sim = sim
                matched_cluster = rep

        if matched_cluster and cluster_sim >= 0.65:
            items.append(
                StagingItem(
                    path=pdf_p,
                    page_count=pc,
                    detected_part=part.display_label if part else "-",
                    inferred_song=inferred,
                    suggested_folder=matched_cluster,
                    is_existing_folder=False,
                    match_reason=f"신규 곡 그룹 묶음 ({int(cluster_sim * 100)}%)",
                    needs_review=False,
                )
            )
        else:
            new_clusters.append(inferred)
            items.append(
                StagingItem(
                    path=pdf_p,
                    page_count=pc,
                    detected_part=part.display_label if part else "-",
                    inferred_song=inferred,
                    suggested_folder=inferred,
                    is_existing_folder=False,
                    match_reason="신규 곡 폴더 생성",
                    needs_review=False,
                )
            )

    return items


def commit_staging_plan(
    library_dir: Path,
    assignments: Iterable[Tuple[Path, str]],
) -> Tuple[int, List[str], List[str]]:
    moved_count = 0
    skipped: List[str] = []
    errors: List[str] = []
    folder_hash_cache: Dict[Path, Dict[str, Path]] = {}

    for src, folder_name in assignments:
        try:
            if not src.exists():
                errors.append(f"{src.name}: 임시 폴더에 파일이 없음")
                continue
            safe_name = sanitize_folder_name(folder_name)
            dest_dir = _resolve_existing_folder_path(library_dir, safe_name)
            dest_dir.mkdir(parents=True, exist_ok=True)

            if dest_dir not in folder_hash_cache:
                folder_hash_cache[dest_dir] = _folder_hashes(dest_dir)

            digest = compute_sha256(src)
            if digest in folder_hash_cache[dest_dir]:
                skipped.append(f"{src.name} → {safe_name}: 동일 파일이 이미 존재하여 건너뜀")
                continue

            dest = _unique_target_path(dest_dir, src.name)
            shutil.move(str(src), str(dest))
            folder_hash_cache[dest_dir][digest] = dest
            moved_count += 1
        except Exception as exc:
            errors.append(f"{src.name}: {exc}")

    return moved_count, skipped, errors
