"""
Classical Symphony Orchestra Instrument Themes for Creatore di Parti.
Covers all standard symphony orchestra instruments grouped by family,
each with curated classical color palettes and matching atmospheric backgrounds.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class InstrumentTheme:
    id: str
    name_en: str
    name_it: str
    name_ko: str
    family: str  # orchestra | strings | woodwinds | brass | percussion
    bg_file: str
    bg_dark: str
    panel_bg: str         # rgba string for translucent classical cards
    panel_solid: str      # solid fallback / dialog background
    surface_alt: str      # list/input background
    text_primary: str
    text_secondary: str
    accent: str
    accent_hover: str
    accent_text: str
    border: str
    badge_bg: str


THEME_FAMILIES: List[Tuple[str, str]] = [
    ("orchestra", "오케스트라 · 지휘 (Orchestra)"),
    ("strings", "현악기 (Archi)"),
    ("woodwinds", "목관악기 (Legni)"),
    ("brass", "금관악기 (Ottoni)"),
    ("percussion", "타악기 · 건반 · 하프 (Percussioni & Tastiere)"),
]


THEMES: List[InstrumentTheme] = [
    # ── Orchestra / Conductor ──────────────────────────────────────────
    InstrumentTheme(
        id="symphony_hall", name_en="Symphony Hall", name_it="Sala Sinfonica",
        name_ko="심포니 홀 (기본)", family="orchestra", bg_file="bg_orchestra.png",
        bg_dark="#17110D", panel_bg="rgba(26, 19, 15, 0.86)", panel_solid="#1C1410",
        surface_alt="#261B15", text_primary="#F5ECD7", text_secondary="#C9B79C",
        accent="#D4AF37", accent_hover="#E6C55A", accent_text="#1A120B",
        border="#5C4428", badge_bg="#3A281A",
    ),
    InstrumentTheme(
        id="conductor_score", name_en="Conductor's Score", name_it="Partitura",
        name_ko="지휘자 총보 (클래식 양피지)", family="orchestra", bg_file="bg_orchestra.png",
        bg_dark="#1E1414", panel_bg="rgba(34, 21, 22, 0.88)", panel_solid="#241617",
        surface_alt="#2F1D1E", text_primary="#FAF3E3", text_secondary="#D4BFA8",
        accent="#C9963B", accent_hover="#DEB057", accent_text="#1E120C",
        border="#6B423D", badge_bg="#422224",
    ),

    # ── Strings (Archi) ────────────────────────────────────────────────
    InstrumentTheme(
        id="violin", name_en="Violin", name_it="Violino",
        name_ko="바이올린 (크레모나 앰버)", family="strings", bg_file="bg_strings.png",
        bg_dark="#1B100A", panel_bg="rgba(31, 18, 11, 0.86)", panel_solid="#22130C",
        surface_alt="#2E1A10", text_primary="#FBF0DC", text_secondary="#D8B994",
        accent="#D9822B", accent_hover="#EB9942", accent_text="#1A0E07",
        border="#734522", badge_bg="#452613",
    ),
    InstrumentTheme(
        id="viola", name_en="Viola", name_it="Viola",
        name_ko="비올라 (딥 버건디 메이플)", family="strings", bg_file="bg_strings.png",
        bg_dark="#1B0E12", panel_bg="rgba(32, 16, 22, 0.87)", panel_solid="#241218",
        surface_alt="#311921", text_primary="#F8ECE8", text_secondary="#D4B0B8",
        accent="#C87A5B", accent_hover="#DD9172", accent_text="#1C0D10",
        border="#6B3744", badge_bg="#421E29",
    ),
    InstrumentTheme(
        id="cello", name_en="Cello", name_it="Violoncello",
        name_ko="첼로 (앤틱 월넛 & 골드)", family="strings", bg_file="bg_strings.png",
        bg_dark="#160F0B", panel_bg="rgba(26, 17, 12, 0.87)", panel_solid="#1E130D",
        surface_alt="#2A1C13", text_primary="#F6EBD8", text_secondary="#CBB394",
        accent="#C59341", accent_hover="#DBA854", accent_text="#19100A",
        border="#634527", badge_bg="#3B2616",
    ),
    InstrumentTheme(
        id="double_bass", name_en="Double Bass", name_it="Contrabbasso",
        name_ko="더블베이스 (에스프레소 코퍼)", family="strings", bg_file="bg_strings.png",
        bg_dark="#120E0C", panel_bg="rgba(21, 16, 14, 0.88)", panel_solid="#181210",
        surface_alt="#241B17", text_primary="#F2E7DC", text_secondary="#BCA898",
        accent="#B87344", accent_hover="#CF8959", accent_text="#150E0B",
        border="#543B2B", badge_bg="#332319",
    ),
    InstrumentTheme(
        id="harp", name_en="Harp", name_it="Arpa",
        name_ko="하프 (셀레스티얼 골드 & 아이보리)", family="percussion", bg_file="bg_orchestra.png",
        bg_dark="#1A1610", panel_bg="rgba(30, 25, 18, 0.85)", panel_solid="#211C14",
        surface_alt="#2D261B", text_primary="#FFF8E7", text_secondary="#DFCFAF",
        accent="#E5C158", accent_hover="#F4D372", accent_text="#1C160B",
        border="#7A6538", badge_bg="#42361D",
    ),

    # ── Woodwinds (Legni) ──────────────────────────────────────────────
    InstrumentTheme(
        id="piccolo", name_en="Piccolo", name_it="Ottavino",
        name_ko="피콜로 (그레나딜라 & 실버)", family="woodwinds", bg_file="bg_woodwinds.png",
        bg_dark="#101318", panel_bg="rgba(18, 22, 29, 0.87)", panel_solid="#141921",
        surface_alt="#1E2530", text_primary="#F2F5F9", text_secondary="#B2C0D0",
        accent="#C8D6E5", accent_hover="#DFE9F3", accent_text="#10141A",
        border="#4A586B", badge_bg="#283240",
    ),
    InstrumentTheme(
        id="flute", name_en="Flute", name_it="Flauto",
        name_ko="플루트 (스털링 실버 & 사파이어)", family="woodwinds", bg_file="bg_woodwinds.png",
        bg_dark="#0F151C", panel_bg="rgba(17, 25, 34, 0.86)", panel_solid="#141D28",
        surface_alt="#1E2B3A", text_primary="#F0F6FC", text_secondary="#A9C0D6",
        accent="#9EC5E8", accent_hover="#B9D8F4", accent_text="#0E1720",
        border="#46607A", badge_bg="#233447",
    ),
    InstrumentTheme(
        id="oboe", name_en="Oboe", name_it="Oboe",
        name_ko="오보에 (블랙우드 & 로즈골드)", family="woodwinds", bg_file="bg_woodwinds.png",
        bg_dark="#161114", panel_bg="rgba(26, 20, 24, 0.87)", panel_solid="#1E171C",
        surface_alt="#2A2027", text_primary="#F9EFF2", text_secondary="#CCB7BF",
        accent="#D49B8E", accent_hover="#E6B0A4", accent_text="#1A1114",
        border="#634851", badge_bg="#3B2930",
    ),
    InstrumentTheme(
        id="english_horn", name_en="English Horn", name_it="Corno Inglese",
        name_ko="잉글리시 호른 (로즈우드 앰버)", family="woodwinds", bg_file="bg_woodwinds.png",
        bg_dark="#18120F", panel_bg="rgba(29, 21, 18, 0.87)", panel_solid="#211814",
        surface_alt="#2E221C", text_primary="#FAF0E6", text_secondary="#D1B9A7",
        accent="#CF8E55", accent_hover="#E3A46B", accent_text="#1A110C",
        border="#6B4B36", badge_bg="#3F2B1F",
    ),
    InstrumentTheme(
        id="clarinet", name_en="Clarinet", name_it="Clarinetto",
        name_ko="클라리넷 (에보니 & 플래티넘)", family="woodwinds", bg_file="bg_woodwinds.png",
        bg_dark="#111316", panel_bg="rgba(20, 22, 27, 0.88)", panel_solid="#16181E",
        surface_alt="#21252E", text_primary="#F4F5F7", text_secondary="#B5BCC8",
        accent="#B8C4D4", accent_hover="#D0DAE8", accent_text="#121418",
        border="#4C5463", badge_bg="#292E38",
    ),
    InstrumentTheme(
        id="bass_clarinet", name_en="Bass Clarinet", name_it="Clarinetto Basso",
        name_ko="베이스 클라리넷 (옵시디언 & 퓨터)", family="woodwinds", bg_file="bg_woodwinds.png",
        bg_dark="#0E1013", panel_bg="rgba(17, 19, 23, 0.89)", panel_solid="#13151A",
        surface_alt="#1D2028", text_primary="#ECEFF4", text_secondary="#9FA8B7",
        accent="#8FA3B8", accent_hover="#A8BCD0", accent_text="#0E1116",
        border="#404957", badge_bg="#242933",
    ),
    InstrumentTheme(
        id="bassoon", name_en="Bassoon", name_it="Fagotto",
        name_ko="바순 (레드 메이플 & 브라스)", family="woodwinds", bg_file="bg_woodwinds.png",
        bg_dark="#1A100E", panel_bg="rgba(31, 19, 16, 0.87)", panel_solid="#231512",
        surface_alt="#301E19", text_primary="#FBF0E6", text_secondary="#D6B9A8",
        accent="#C98A4B", accent_hover="#DEA162", accent_text="#1A0F0B",
        border="#6E4433", badge_bg="#42261C",
    ),
    InstrumentTheme(
        id="contrabassoon", name_en="Contrabassoon", name_it="Controfagotto",
        name_ko="콘트라바순 (다크 마호가니)", family="woodwinds", bg_file="bg_woodwinds.png",
        bg_dark="#150E0C", panel_bg="rgba(25, 16, 14, 0.88)", panel_solid="#1C1210",
        surface_alt="#291A16", text_primary="#F5EAE2", text_secondary="#C4ABA0",
        accent="#B37B44", accent_hover="#C9915A", accent_text="#160E0B",
        border="#5C3B2E", badge_bg="#36211A",
    ),

    # ── Brass (Ottoni) ─────────────────────────────────────────────────
    InstrumentTheme(
        id="french_horn", name_en="French Horn", name_it="Corno",
        name_ko="호른 (헌터 그린 & 골드 브라스)", family="brass", bg_file="bg_brass.png",
        bg_dark="#0E1712", panel_bg="rgba(16, 28, 21, 0.87)", panel_solid="#122018",
        surface_alt="#1B2E23", text_primary="#F5F3E8", text_secondary="#B8C9BA",
        accent="#D9B34C", accent_hover="#ECC968", accent_text="#111A13",
        border="#4B664F", badge_bg="#233B2C",
    ),
    InstrumentTheme(
        id="trumpet", name_en="Trumpet", name_it="Tromba",
        name_ko="트럼펫 (로열 크림슨 & 브릴리언트 골드)", family="brass", bg_file="bg_brass.png",
        bg_dark="#1C0D10", panel_bg="rgba(34, 15, 19, 0.86)", panel_solid="#261115",
        surface_alt="#34181E", text_primary="#FDF4E3", text_secondary="#DEC0B8",
        accent="#E8BE4A", accent_hover="#F7D269", accent_text="#1F0E10",
        border="#783D44", badge_bg="#471E25",
    ),
    InstrumentTheme(
        id="trombone", name_en="Trombone", name_it="Trombone",
        name_ko="트롬본 (앤틱 브라스 & 와인)", family="brass", bg_file="bg_brass.png",
        bg_dark="#19100F", panel_bg="rgba(30, 19, 17, 0.87)", panel_solid="#221513",
        surface_alt="#2F1E1B", text_primary="#FAF0E1", text_secondary="#D3BAAC",
        accent="#D6A146", accent_hover="#E8B65E", accent_text="#1B110D",
        border="#6D4838", badge_bg="#402821",
    ),
    InstrumentTheme(
        id="bass_trombone", name_en="Bass Trombone", name_it="Trombone Basso",
        name_ko="베이스 트롬본 (스모크 브론즈)", family="brass", bg_file="bg_brass.png",
        bg_dark="#15100E", panel_bg="rgba(26, 19, 16, 0.88)", panel_solid="#1D1512",
        surface_alt="#2A1F1A", text_primary="#F5EBE0", text_secondary="#C4B0A2",
        accent="#BC884A", accent_hover="#D19D60", accent_text="#16100C",
        border="#5D4433", badge_bg="#36261D",
    ),
    InstrumentTheme(
        id="tuba", name_en="Tuba", name_it="Tuba",
        name_ko="튜바 (임페리얼 네이비 & 골드)", family="brass", bg_file="bg_brass.png",
        bg_dark="#0E121C", panel_bg="rgba(16, 22, 34, 0.87)", panel_solid="#131927",
        surface_alt="#1C2538", text_primary="#F4F1E8", text_secondary="#B2BCD0",
        accent="#D4AD49", accent_hover="#E7C262", accent_text="#101520",
        border="#465370", badge_bg="#232E45",
    ),

    # ── Percussion & Keyboard ──────────────────────────────────────────
    InstrumentTheme(
        id="timpani", name_en="Timpani", name_it="Timpani",
        name_ko="팀파니 (해머드 코퍼 & 파치먼트)", family="percussion", bg_file="bg_percussion.png",
        bg_dark="#19110D", panel_bg="rgba(30, 20, 15, 0.87)", panel_solid="#221611",
        surface_alt="#2F1F18", text_primary="#FAF0E4", text_secondary="#D4BAA8",
        accent="#CF7A48", accent_hover="#E3905E", accent_text="#1A100B",
        border="#704731", badge_bg="#42291C",
    ),
    InstrumentTheme(
        id="percussion", name_en="Percussion", name_it="Percussioni",
        name_ko="타악기 (심벌 브론즈 & 월넛)", family="percussion", bg_file="bg_percussion.png",
        bg_dark="#151310", panel_bg="rgba(25, 22, 18, 0.87)", panel_solid="#1D1A15",
        surface_alt="#29251E", text_primary="#F6F0E4", text_secondary="#C9BEAC",
        accent="#C8A252", accent_hover="#DDB86A", accent_text="#17140E",
        border="#5E523A", badge_bg="#383022",
    ),
    InstrumentTheme(
        id="piano", name_en="Piano", name_it="Pianoforte",
        name_ko="피아노 (콘서트 그랜드 에보니 & 아이보리)", family="percussion", bg_file="bg_percussion.png",
        bg_dark="#101012", panel_bg="rgba(18, 18, 21, 0.88)", panel_solid="#151518",
        surface_alt="#202026", text_primary="#FAF7F0", text_secondary="#BEB9AE",
        accent="#DFC27D", accent_hover="#F0D695", accent_text="#12110E",
        border="#4F4A3E", badge_bg="#2B2924",
    ),
    InstrumentTheme(
        id="celesta", name_en="Celesta", name_it="Celesta",
        name_ko="첼레스타 (미드나잇 인디고 & 펄)", family="percussion", bg_file="bg_percussion.png",
        bg_dark="#111220", panel_bg="rgba(20, 21, 38, 0.87)", panel_solid="#16172A",
        surface_alt="#21233D", text_primary="#F4F3FA", text_secondary="#BAB9D4",
        accent="#D6C6E8", accent_hover="#E7DCF5", accent_text="#141322",
        border="#4D4C73", badge_bg="#2B2A4A",
    ),
    InstrumentTheme(
        id="organ", name_en="Organ", name_it="Organo",
        name_ko="오르간 (대성당 오크 & 파이프 골드)", family="percussion", bg_file="bg_orchestra.png",
        bg_dark="#171014", panel_bg="rgba(27, 18, 24, 0.87)", panel_solid="#1F141B",
        surface_alt="#2B1C26", text_primary="#F9EFEA", text_secondary="#CEB7C2",
        accent="#D9A84E", accent_hover="#EBBE68", accent_text="#1A1014",
        border="#634556", badge_bg="#3A2532",
    ),
]


THEMES_BY_ID: Dict[str, InstrumentTheme] = {t.id: t for t in THEMES}


def get_theme(theme_id: str) -> InstrumentTheme:
    return THEMES_BY_ID.get(theme_id, THEMES[0])


def build_stylesheet(theme: InstrumentTheme, bg_image_path: Path | None = None) -> str:
    """Build a refined classical PyQt6 stylesheet for the given InstrumentTheme."""
    bg_rule = f"background-color: {theme.bg_dark};"
    if bg_image_path and bg_image_path.exists():
        img_url = bg_image_path.resolve().as_posix()
        bg_rule = (
            f"background-color: {theme.bg_dark}; "
            f"border-image: url(\"{img_url}\") 0 0 0 0 stretch stretch;"
        )

    return f"""
    QMainWindow, QDialog {{
        background-color: {theme.panel_solid};
        color: {theme.text_primary};
        font-family: "Malgun Gothic", "Noto Sans KR", "Georgia", serif;
        font-size: 13px;
    }}

    QWidget#CentralBackdrop {{
        {bg_rule}
    }}

    QFrame#ClassicalCard {{
        background-color: {theme.panel_bg};
        border: 1px solid {theme.border};
        border-radius: 10px;
    }}

    QFrame#HeaderBar {{
        background-color: {theme.panel_bg};
        border: 1px solid {theme.border};
        border-radius: 10px;
    }}

    QLabel {{
        color: {theme.text_primary};
        background: transparent;
    }}

    QLabel#TitleLabel {{
        font-family: "Georgia", "Palatino Linotype", "Times New Roman", serif;
        font-size: 24px;
        font-weight: bold;
        color: {theme.accent};
        letter-spacing: 1px;
    }}

    QLabel#SubtitleLabel {{
        font-size: 12px;
        color: {theme.text_secondary};
    }}

    QLabel#SectionHeader {{
        font-size: 14px;
        font-weight: bold;
        color: {theme.accent};
        padding-bottom: 4px;
        border-bottom: 1px solid {theme.border};
    }}

    QLabel#BadgeLabel {{
        background-color: {theme.badge_bg};
        color: {theme.accent};
        border: 1px solid {theme.border};
        border-radius: 10px;
        padding: 3px 10px;
        font-size: 11px;
        font-weight: bold;
    }}

    QLineEdit {{
        background-color: {theme.surface_alt};
        color: {theme.text_primary};
        border: 1px solid {theme.border};
        border-radius: 6px;
        padding: 6px 10px;
        selection-background-color: {theme.accent};
        selection-color: {theme.accent_text};
    }}
    QLineEdit:focus {{
        border: 1px solid {theme.accent};
    }}

    QPushButton {{
        background-color: {theme.surface_alt};
        color: {theme.text_primary};
        border: 1px solid {theme.border};
        border-radius: 6px;
        padding: 7px 14px;
        font-weight: bold;
    }}
    QPushButton:hover {{
        border: 1px solid {theme.accent};
        background-color: {theme.badge_bg};
    }}
    QPushButton:pressed {{
        background-color: {theme.panel_solid};
    }}
    QPushButton:disabled {{
        color: #777777;
        border-color: #3A3A3A;
    }}

    QPushButton#PrimaryButton {{
        background-color: {theme.accent};
        color: {theme.accent_text};
        border: 1px solid {theme.accent_hover};
        border-radius: 7px;
        padding: 10px 20px;
        font-size: 14px;
        font-weight: bold;
    }}
    QPushButton#PrimaryButton:hover {{
        background-color: {theme.accent_hover};
    }}
    QPushButton#PrimaryButton:disabled {{
        background-color: #4A443B;
        color: #9A9388;
        border-color: #5A5349;
    }}

    QListWidget, QTreeWidget, QTableWidget {{
        background-color: {theme.surface_alt};
        color: {theme.text_primary};
        border: 1px solid {theme.border};
        border-radius: 6px;
        outline: none;
        padding: 4px;
    }}
    QListWidget::item, QTreeWidget::item {{
        padding: 6px 8px;
        border-radius: 4px;
    }}
    QListWidget::item:selected, QTreeWidget::item:selected {{
        background-color: {theme.badge_bg};
        color: {theme.accent};
        border: 1px solid {theme.accent};
    }}
    QListWidget::item:hover, QTreeWidget::item:hover {{
        background-color: rgba(255, 255, 255, 0.06);
    }}

    QHeaderView::section {{
        background-color: {theme.panel_solid};
        color: {theme.accent};
        border: none;
        border-bottom: 1px solid {theme.border};
        padding: 6px;
        font-weight: bold;
    }}

    QCheckBox {{
        color: {theme.text_primary};
        spacing: 7px;
        padding: 3px 2px;
    }}
    QCheckBox::indicator {{
        width: 16px;
        height: 16px;
        border-radius: 4px;
        border: 1px solid {theme.border};
        background-color: {theme.surface_alt};
    }}
    QCheckBox::indicator:hover {{
        border: 1px solid {theme.accent};
    }}
    QCheckBox::indicator:checked {{
        background-color: {theme.accent};
        border: 1px solid {theme.accent_hover};
    }}

    QScrollArea {{
        background: transparent;
        border: none;
    }}
    QScrollArea > QWidget > QWidget {{
        background: transparent;
    }}

    QScrollBar:vertical {{
        background: {theme.panel_solid};
        width: 10px;
        border-radius: 5px;
    }}
    QScrollBar::handle:vertical {{
        background: {theme.border};
        min-height: 28px;
        border-radius: 5px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {theme.accent};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}

    QSpinBox, QComboBox {{
        background-color: {theme.surface_alt};
        color: {theme.text_primary};
        border: 1px solid {theme.border};
        border-radius: 5px;
        padding: 4px 8px;
    }}

    QGroupBox {{
        color: {theme.accent};
        border: 1px solid {theme.border};
        border-radius: 8px;
        margin-top: 10px;
        padding-top: 10px;
        font-weight: bold;
    }}
    QGroupBox::title {{
        subcontrol-origin: margin;
        left: 10px;
        padding: 0 6px;
    }}

    QProgressBar {{
        background-color: {theme.surface_alt};
        border: 1px solid {theme.border};
        border-radius: 6px;
        text-align: center;
        color: {theme.text_primary};
        font-weight: bold;
    }}
    QProgressBar::chunk {{
        background-color: {theme.accent};
        border-radius: 5px;
    }}
    """
