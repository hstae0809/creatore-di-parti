"""
Full Symphony Orchestra part definitions & intelligent multi-language matching.
Supports English, Italian, German, French, Korean, and standard orchestral abbreviations.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class PartSpec:
    id: str
    name_en: str
    name_it: str
    name_ko: str
    section: str
    aliases: Tuple[str, ...] = field(default_factory=tuple)
    exclude_terms: Tuple[str, ...] = field(default_factory=tuple)

    @property
    def display_label(self) -> str:
        return f"{self.name_en} ({self.name_ko})"


SECTIONS: List[Tuple[str, str, str]] = [
    ("score", "총보 (Partitura)", "𝄞"),
    ("woodwinds", "목관악기 (Legni)", "🪈"),
    ("brass", "금관악기 (Ottoni)", "🎺"),
    ("percussion", "타악기 · 건반 · 하프 (Percussioni)", "🥁"),
    ("strings", "현악기 (Archi)", "🎻"),
]


ORCHESTRA_PARTS: List[PartSpec] = [
    # Full Score
    PartSpec(
        "full_score", "Full Score", "Partitura", "총보", "score",
        aliases=(
            "full score", "score", "partitura", "partitur", "conductor",
            "conductors score", "총보", "스코어", "지휘자", "지휘보",
        ),
    ),

    # Woodwinds
    PartSpec(
        "piccolo", "Piccolo", "Ottavino", "피콜로", "woodwinds",
        aliases=("piccolo", "ottavino", "picc", "피콜로"),
    ),
    PartSpec(
        "flute_1", "Flute 1", "Flauto I", "플루트 1", "woodwinds",
        aliases=(
            "flute 1", "flute i", "1st flute", "flauto 1", "flauto i",
            "flote 1", "flote i", "fl 1", "fl i", "flute 1 2", "flutes",
            "플루트 1", "플루트1", "플룻 1", "플룻1",
        ),
        exclude_terms=("piccolo", "alto flute", "bass flute"),
    ),
    PartSpec(
        "flute_2", "Flute 2", "Flauto II", "플루트 2", "woodwinds",
        aliases=(
            "flute 2", "flute ii", "2nd flute", "flauto 2", "flauto ii",
            "flote 2", "flote ii", "fl 2", "fl ii", "flute 1 2",
            "플루트 2", "플루트2", "플룻 2", "플룻2",
        ),
        exclude_terms=("piccolo", "alto flute", "bass flute"),
    ),
    PartSpec(
        "oboe_1", "Oboe 1", "Oboe I", "오보에 1", "woodwinds",
        aliases=(
            "oboe 1", "oboe i", "1st oboe", "ob 1", "ob i", "oboe 1 2",
            "oboes", "오보에 1", "오보에1",
        ),
        exclude_terms=("english horn", "cor anglais", "corno inglese"),
    ),
    PartSpec(
        "oboe_2", "Oboe 2", "Oboe II", "오보에 2", "woodwinds",
        aliases=(
            "oboe 2", "oboe ii", "2nd oboe", "ob 2", "ob ii", "oboe 1 2",
            "오보에 2", "오보에2",
        ),
        exclude_terms=("english horn", "cor anglais", "corno inglese"),
    ),
    PartSpec(
        "english_horn", "English Horn", "Corno Inglese", "잉글리시 호른", "woodwinds",
        aliases=(
            "english horn", "corno inglese", "cor anglais", "englischhorn",
            "eng horn", "eh", "잉글리시 호른", "잉글리쉬 호른", "잉글리시호른",
        ),
    ),
    PartSpec(
        "clarinet_1", "Clarinet 1", "Clarinetto I", "클라리넷 1", "woodwinds",
        aliases=(
            "clarinet 1", "clarinet i", "1st clarinet", "clarinetto 1",
            "clarinetto i", "klarinette 1", "cl 1", "cl i", "bb clarinet 1",
            "clarinet in bb 1", "clarinet in a 1", "clarinet 1 2", "clarinets",
            "클라리넷 1", "클라리넷1",
        ),
        exclude_terms=("bass clarinet", "clarinetto basso", "bcl", "eb clarinet"),
    ),
    PartSpec(
        "clarinet_2", "Clarinet 2", "Clarinetto II", "클라리넷 2", "woodwinds",
        aliases=(
            "clarinet 2", "clarinet ii", "2nd clarinet", "clarinetto 2",
            "clarinetto ii", "klarinette 2", "cl 2", "cl ii", "bb clarinet 2",
            "clarinet in bb 2", "clarinet in a 2", "clarinet 1 2",
            "클라리넷 2", "클라리넷2",
        ),
        exclude_terms=("bass clarinet", "clarinetto basso", "bcl", "eb clarinet"),
    ),
    PartSpec(
        "bass_clarinet", "Bass Clarinet", "Clarinetto Basso", "베이스 클라리넷", "woodwinds",
        aliases=(
            "bass clarinet", "clarinetto basso", "bassklarinette",
            "clarinette basse", "bcl", "b cl", "베이스 클라리넷", "베이스클라리넷",
        ),
    ),
    PartSpec(
        "bassoon_1", "Bassoon 1", "Fagotto I", "바순 1", "woodwinds",
        aliases=(
            "bassoon 1", "bassoon i", "1st bassoon", "fagotto 1", "fagotto i",
            "fagott 1", "bsn 1", "bn 1", "fg 1", "bassoon 1 2", "bassoons",
            "바순 1", "바순1", "파곳 1",
        ),
        exclude_terms=("contrabassoon", "controfagotto", "kontrafagott"),
    ),
    PartSpec(
        "bassoon_2", "Bassoon 2", "Fagotto II", "바순 2", "woodwinds",
        aliases=(
            "bassoon 2", "bassoon ii", "2nd bassoon", "fagotto 2", "fagotto ii",
            "fagott 2", "bsn 2", "bn 2", "fg 2", "bassoon 1 2",
            "바순 2", "바순2", "파곳 2",
        ),
        exclude_terms=("contrabassoon", "controfagotto", "kontrafagott"),
    ),
    PartSpec(
        "contrabassoon", "Contrabassoon", "Controfagotto", "콘트라바순", "woodwinds",
        aliases=(
            "contrabassoon", "controfagotto", "kontrafagott", "contrebasson",
            "cbn", "cbsn", "콘트라바순", "콘트라파곳",
        ),
    ),

    # Brass
    PartSpec(
        "horn_1", "Horn 1", "Corno I", "호른 1", "brass",
        aliases=(
            "horn 1", "horn i", "1st horn", "french horn 1", "corno 1", "corno i",
            "cor 1", "hn 1", "hrn 1", "horn in f 1", "horn 1 2", "horns 1 2",
            "호른 1", "호른1",
        ),
        exclude_terms=("english horn", "corno inglese"),
    ),
    PartSpec(
        "horn_2", "Horn 2", "Corno II", "호른 2", "brass",
        aliases=(
            "horn 2", "horn ii", "2nd horn", "french horn 2", "corno 2", "corno ii",
            "cor 2", "hn 2", "hrn 2", "horn in f 2", "horn 1 2", "horns 1 2",
            "호른 2", "호른2",
        ),
        exclude_terms=("english horn", "corno inglese"),
    ),
    PartSpec(
        "horn_3", "Horn 3", "Corno III", "호른 3", "brass",
        aliases=(
            "horn 3", "horn iii", "3rd horn", "french horn 3", "corno 3", "corno iii",
            "cor 3", "hn 3", "hrn 3", "horn in f 3", "horn 3 4", "horns 3 4",
            "호른 3", "호른3",
        ),
        exclude_terms=("english horn", "corno inglese"),
    ),
    PartSpec(
        "horn_4", "Horn 4", "Corno IV", "호른 4", "brass",
        aliases=(
            "horn 4", "horn iv", "4th horn", "french horn 4", "corno 4", "corno iv",
            "cor 4", "hn 4", "hrn 4", "horn in f 4", "horn 3 4", "horns 3 4",
            "호른 4", "호른4",
        ),
        exclude_terms=("english horn", "corno inglese"),
    ),
    PartSpec(
        "trumpet_1", "Trumpet 1", "Tromba I", "트럼펫 1", "brass",
        aliases=(
            "trumpet 1", "trumpet i", "1st trumpet", "tromba 1", "tromba i",
            "trompete 1", "tpt 1", "trp 1", "tr 1", "trumpet 1 2", "trumpets",
            "트럼펫 1", "트럼펫1",
        ),
    ),
    PartSpec(
        "trumpet_2", "Trumpet 2", "Tromba II", "트럼펫 2", "brass",
        aliases=(
            "trumpet 2", "trumpet ii", "2nd trumpet", "tromba 2", "tromba ii",
            "trompete 2", "tpt 2", "trp 2", "tr 2", "trumpet 1 2",
            "트럼펫 2", "트럼펫2",
        ),
    ),
    PartSpec(
        "trumpet_3", "Trumpet 3", "Tromba III", "트럼펫 3", "brass",
        aliases=(
            "trumpet 3", "trumpet iii", "3rd trumpet", "tromba 3", "tromba iii",
            "trompete 3", "tpt 3", "trp 3", "tr 3",
            "트럼펫 3", "트럼펫3",
        ),
    ),
    PartSpec(
        "trombone_1", "Trombone 1", "Trombone I", "트롬본 1", "brass",
        aliases=(
            "trombone 1", "trombone i", "1st trombone", "posaune 1",
            "tbn 1", "trb 1", "trombone 1 2", "trombones",
            "트롬본 1", "트롬본1",
        ),
        exclude_terms=("bass trombone", "trombone basso", "bassposaune"),
    ),
    PartSpec(
        "trombone_2", "Trombone 2", "Trombone II", "트롬본 2", "brass",
        aliases=(
            "trombone 2", "trombone ii", "2nd trombone", "posaune 2",
            "tbn 2", "trb 2", "trombone 1 2",
            "트롬본 2", "트롬본2",
        ),
        exclude_terms=("bass trombone", "trombone basso", "bassposaune"),
    ),
    PartSpec(
        "bass_trombone", "Bass Trombone", "Trombone Basso", "베이스 트롬본", "brass",
        aliases=(
            "bass trombone", "trombone basso", "bassposaune", "trombone 3",
            "trombone iii", "3rd trombone", "btbn", "b tbn",
            "베이스 트롬본", "베이스트롬본", "트롬본 3",
        ),
    ),
    PartSpec(
        "tuba", "Tuba", "Tuba", "튜바", "brass",
        aliases=("tuba", "bass tuba", "tba", "튜바"),
    ),

    # Percussion & Keyboard & Harp
    PartSpec(
        "timpani", "Timpani", "Timpani", "팀파니", "percussion",
        aliases=("timpani", "pauken", "timbales", "timp", "팀파니"),
    ),
    PartSpec(
        "percussion", "Percussion", "Percussioni", "타악기", "percussion",
        aliases=(
            "percussion", "percussioni", "schlagzeug", "perc", "drums",
            "cymbals", "snare", "bass drum", "타악기", "퍼커션",
        ),
    ),
    PartSpec(
        "harp", "Harp", "Arpa", "하프", "percussion",
        aliases=("harp", "arpa", "harfe", "harpe", "hp", "하프"),
    ),
    PartSpec(
        "piano", "Piano", "Pianoforte", "피아노", "percussion",
        aliases=("piano", "pianoforte", "klavier", "pno", "pf", "피아노"),
    ),
    PartSpec(
        "celesta", "Celesta", "Celesta", "첼레스타", "percussion",
        aliases=("celesta", "celeste", "첼레스타"),
    ),

    # Strings
    PartSpec(
        "violin_1", "Violin 1", "Violino I", "바이올린 1", "strings",
        aliases=(
            "violin 1", "violin i", "1st violin", "violino 1", "violino i",
            "violine 1", "violine i", "violon 1", "violon i",
            "vln 1", "vln i", "vn 1", "vn i", "vl 1", "vl i",
            "바이올린 1", "바이올린1", "제1바이올린", "1바이올린",
        ),
        exclude_terms=("viola", "violoncello"),
    ),
    PartSpec(
        "violin_2", "Violin 2", "Violino II", "바이올린 2", "strings",
        aliases=(
            "violin 2", "violin ii", "2nd violin", "violino 2", "violino ii",
            "violine 2", "violine ii", "violon 2", "violon ii",
            "vln 2", "vln ii", "vn 2", "vn ii", "vl 2", "vl ii",
            "바이올린 2", "바이올린2", "제2바이올린", "2바이올린",
        ),
        exclude_terms=("viola", "violoncello"),
    ),
    PartSpec(
        "viola", "Viola", "Viola", "비올라", "strings",
        aliases=("viola", "bratsche", "alto", "vla", "va", "비올라"),
        exclude_terms=("violin", "violino", "violoncello"),
    ),
    PartSpec(
        "cello", "Cello", "Violoncello", "첼로", "strings",
        aliases=("cello", "violoncello", "violoncelle", "vc", "vcl", "vlc", "첼로"),
    ),
    PartSpec(
        "double_bass", "Double Bass", "Contrabbasso", "더블베이스", "strings",
        aliases=(
            "double bass", "contrabass", "contrabbasso", "kontrabass",
            "contrebasse", "string bass", "cb", "db", "kb", "bass",
            "더블베이스", "콘트라베이스", "베이스",
        ),
        exclude_terms=(
            "bass clarinet", "bass trombone", "bassoon", "contrabassoon",
            "bass drum", "bass flute", "bass tuba",
        ),
    ),
]


PARTS_BY_ID: Dict[str, PartSpec] = {p.id: p for p in ORCHESTRA_PARTS}


def normalize_text(text: str) -> str:
    """Normalize filename or header text for robust part matching."""
    t = unicodedata.normalize("NFC", text).lower()
    # Replace punctuation and separators with spaces
    t = re.sub(r"[_\-\.\(\)\[\]\{\},/:;&]+", " ", t)
    # Normalize unicode umlauts/accents commonly found in scores
    t = (
        t.replace("ö", "o")
        .replace("ü", "u")
        .replace("ä", "a")
        .replace("é", "e")
        .replace("è", "e")
    )
    t = re.sub(r"\s+", " ", t).strip()
    return t


def score_match(text: str, part: PartSpec) -> int:
    """
    Return a confidence score (0 = no match, higher = better match)
    for matching a filename or PDF header/bookmark against a PartSpec.
    """
    norm = normalize_text(text)
    if not norm:
        return 0

    padded = f" {norm} "

    for excl in part.exclude_terms:
        if f" {excl} " in padded:
            return 0

    best = 0
    for alias in part.aliases:
        alias_norm = normalize_text(alias)
        if not alias_norm:
            continue
        # Exact whole-string match
        if norm == alias_norm:
            best = max(best, 100 + len(alias_norm))
        # Token-bounded match
        elif f" {alias_norm} " in padded:
            best = max(best, 75 + len(alias_norm))
        # Substring match for Korean or multi-char names (>= 4 chars)
        elif len(alias_norm) >= 4 and alias_norm in norm:
            # Guard against 'violin 1' matching 'violin 10' or 'violin 1 2' confusion
            idx = norm.find(alias_norm)
            after = norm[idx + len(alias_norm): idx + len(alias_norm) + 1]
            if after.isdigit():
                continue
            best = max(best, 50 + len(alias_norm))

    return best


def create_custom_part(name: str) -> PartSpec:
    """Create a PartSpec dynamically for a user-defined custom instrument part."""
    clean = name.strip()
    slug = "custom_" + re.sub(r"[^a-z0-9가-힣]+", "_", clean.lower()).strip("_")
    return PartSpec(
        id=slug or "custom_part",
        name_en=clean,
        name_it=clean,
        name_ko=clean,
        section="score",
        aliases=(clean.lower(),),
    )
