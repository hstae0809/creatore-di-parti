"""
Main Window for Creatore di Parti (Symphony Orchestra Part Builder).
Flow:
  1. 악보 폴더 선택 -> 폴더명 기준 곡 자동 스캔 (파트별/합본 모두 지원)
  2. 파트 선택 (체크박스 - 다중 파트 동시 생성 + 커스텀 파트 지원)
  3. 필요 곡 리스트 및 곡 순서 구성
  4. 파일 생성 -> 내부 곡 순서 확인 & 미리보기 -> 저장 위치 선택 후 저장
  + 설정 버튼: 심포니 오케스트라 악기별 클래식 테마 전환
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QFileDialog,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from core.instruments import ORCHESTRA_PARTS, SECTIONS, PartSpec, create_custom_part
from core.scanner import SongFolder, match_part_for_song, scan_library
from core.themes import InstrumentTheme, build_stylesheet, get_theme
from ui.archive_dialog import ArchiveCsvDialog
from ui.collector_dialog import CollectorDialog
from ui.preview_dialog import PreviewSaveDialog
from ui.settings_dialog import SettingsDialog


class MainWindow(QMainWindow):
    def __init__(self, app_dir: Path, resource_dir: Optional[Path] = None) -> None:
        super().__init__()
        self.app_dir = app_dir
        self.resource_dir = resource_dir or app_dir
        self.settings_path = app_dir / "settings.json"
        self.bg_dir = self.resource_dir / "assets" / "backgrounds"

        self.settings_data = self._load_settings()
        self.current_theme_id: str = self.settings_data.get("theme_id", "symphony_hall")
        self.library_dir: str = self.settings_data.get("library_dir", "")
        self.last_save_dir: str = self.settings_data.get("last_save_dir", "")

        self.all_songs: List[SongFolder] = []
        self.program_songs: List[SongFolder] = []
        self.part_checkboxes: Dict[str, QCheckBox] = {}
        self.part_specs: Dict[str, PartSpec] = {p.id: p for p in ORCHESTRA_PARTS}

        self.setWindowTitle("Creatore di Parti — 오케스트라 파트보 생성기")
        self.resize(1320, 820)

        self._build_ui()
        self.apply_theme(get_theme(self.current_theme_id))

        if self.library_dir and Path(self.library_dir).exists():
            self._scan_folder(Path(self.library_dir))

    # ── Settings Persistence ───────────────────────────────────────────
    def _load_settings(self) -> dict:
        if self.settings_path.exists():
            try:
                return json.loads(self.settings_path.read_text(encoding="utf-8"))
            except Exception:
                return {}
        return {}

    def _save_settings(self) -> None:
        data = {
            "theme_id": self.current_theme_id,
            "library_dir": self.library_dir,
            "last_save_dir": self.last_save_dir,
        }
        try:
            self.settings_path.write_text(
                json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        except Exception:
            pass

    # ── Theme Application ──────────────────────────────────────────────
    def apply_theme(self, theme: InstrumentTheme) -> None:
        bg_path = self.bg_dir / theme.bg_file
        if not bg_path.exists():
            # Fallback to jpg if png not present
            alt = bg_path.with_suffix(".jpg")
            if alt.exists():
                bg_path = alt
        qss = build_stylesheet(theme, bg_path if bg_path.exists() else None)
        self.setStyleSheet(qss)
        self.theme_badge.setText(f"🎻 {theme.name_it} · {theme.name_ko}")

    # ── UI Construction ────────────────────────────────────────────────
    def _build_ui(self) -> None:
        backdrop = QWidget()
        backdrop.setObjectName("CentralBackdrop")
        self.setCentralWidget(backdrop)

        main_lay = QVBoxLayout(backdrop)
        main_lay.setContentsMargins(18, 14, 18, 14)
        main_lay.setSpacing(12)

        # ── Header Bar ─────────────────────────────────────────────────
        header_bar = QFrame()
        header_bar.setObjectName("HeaderBar")
        hdr_lay = QHBoxLayout(header_bar)
        hdr_lay.setContentsMargins(18, 12, 18, 12)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title_lbl = QLabel("𝄞  Creatore di Parti")
        title_lbl.setObjectName("TitleLabel")
        title_col.addWidget(title_lbl)

        sub_lbl = QLabel("오케스트라 파트보 생성기  ·  Symphony Orchestra Part Builder")
        sub_lbl.setObjectName("SubtitleLabel")
        title_col.addWidget(sub_lbl)
        hdr_lay.addLayout(title_col)

        hdr_lay.addStretch()

        self.theme_badge = QLabel("")
        self.theme_badge.setObjectName("BadgeLabel")
        hdr_lay.addWidget(self.theme_badge)

        settings_btn = QPushButton("⚙ 설정 (악기별 테마)")
        settings_btn.clicked.connect(self._open_settings)
        hdr_lay.addWidget(settings_btn)

        main_lay.addWidget(header_bar)

        # ── Folder Selection Bar ───────────────────────────────────────
        folder_card = QFrame()
        folder_card.setObjectName("ClassicalCard")
        f_lay = QHBoxLayout(folder_card)
        f_lay.setContentsMargins(14, 10, 14, 10)
        f_lay.setSpacing(10)

        f_lay.addWidget(QLabel("📂 악보 라이브러리 폴더:"))
        self.folder_edit = QLineEdit()
        self.folder_edit.setReadOnly(True)
        self.folder_edit.setPlaceholderText("곡별 폴더 또는 오케스트라 악보 PDF가 들어있는 폴더를 선택하세요")
        f_lay.addWidget(self.folder_edit, stretch=1)

        self.scan_badge = QLabel("대기 중")
        self.scan_badge.setObjectName("BadgeLabel")
        f_lay.addWidget(self.scan_badge)

        choose_btn = QPushButton("폴더 선택")
        choose_btn.clicked.connect(self._choose_library_folder)
        f_lay.addWidget(choose_btn)

        collect_btn = QPushButton("📥 PC 악보 수집 · 정리")
        collect_btn.clicked.connect(self._open_collector)
        f_lay.addWidget(collect_btn)

        csv_btn = QPushButton("📊 보유 현황표(CSV)")
        csv_btn.clicked.connect(self._open_archive_csv)
        f_lay.addWidget(csv_btn)

        refresh_btn = QPushButton("새로고침")
        refresh_btn.clicked.connect(self._refresh_library)
        f_lay.addWidget(refresh_btn)

        main_lay.addWidget(folder_card)

        # ── Main 3-Column Workspace ────────────────────────────────────
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Column 1: Part Selection (Checkboxes)
        col1 = QFrame()
        col1.setObjectName("ClassicalCard")
        c1_lay = QVBoxLayout(col1)
        c1_lay.setContentsMargins(12, 12, 12, 12)
        c1_lay.setSpacing(8)

        c1_hdr = QLabel("1단계 · 파트 선택 (다중 선택 가능)")
        c1_hdr.setObjectName("SectionHeader")
        c1_lay.addWidget(c1_hdr)

        self.part_search = QLineEdit()
        self.part_search.setPlaceholderText("파트 검색 (예: Violin, 호른, Flute...)")
        self.part_search.textChanged.connect(self._filter_parts)
        c1_lay.addWidget(self.part_search)

        quick_row = QHBoxLayout()
        quick_row.setSpacing(4)
        for lbl, sec in [("현악", "strings"), ("목관", "woodwinds"), ("금관", "brass"), ("타악", "percussion")]:
            b = QPushButton(lbl)
            b.setStyleSheet("padding: 4px 8px; font-size: 11px;")
            b.clicked.connect(lambda _=False, s=sec: self._toggle_section(s))
            quick_row.addWidget(b)
        b_clear = QPushButton("전체해제")
        b_clear.setStyleSheet("padding: 4px 8px; font-size: 11px;")
        b_clear.clicked.connect(self._clear_all_parts)
        quick_row.addWidget(b_clear)
        c1_lay.addLayout(quick_row)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.parts_container = QWidget()
        self.parts_vlay = QVBoxLayout(self.parts_container)
        self.parts_vlay.setContentsMargins(2, 2, 6, 2)
        self.parts_vlay.setSpacing(8)

        self.section_groups: Dict[str, QGroupBox] = {}
        for sec_id, sec_title, sec_icon in SECTIONS:
            grp = QGroupBox(f"{sec_icon} {sec_title}")
            g_lay = QVBoxLayout(grp)
            g_lay.setContentsMargins(8, 12, 8, 8)
            g_lay.setSpacing(2)
            for p in ORCHESTRA_PARTS:
                if p.section == sec_id:
                    cb = QCheckBox(p.display_label)
                    cb.stateChanged.connect(self._update_status_summary)
                    g_lay.addWidget(cb)
                    self.part_checkboxes[p.id] = cb
            self.parts_vlay.addWidget(grp)
            self.section_groups[sec_id] = grp

        # Custom part group
        self.custom_grp = QGroupBox("✦ 사용자 추가 파트")
        self.custom_lay = QVBoxLayout(self.custom_grp)
        self.custom_lay.setContentsMargins(8, 12, 8, 8)
        self.custom_grp.setVisible(False)
        self.parts_vlay.addWidget(self.custom_grp)
        self.parts_vlay.addStretch()

        scroll.setWidget(self.parts_container)
        c1_lay.addWidget(scroll, stretch=1)

        custom_row = QHBoxLayout()
        self.custom_part_input = QLineEdit()
        self.custom_part_input.setPlaceholderText("직접 파트 추가 (예: Saxophone)")
        custom_row.addWidget(self.custom_part_input, stretch=1)
        add_custom_btn = QPushButton("+ 추가")
        add_custom_btn.clicked.connect(self._add_custom_part)
        custom_row.addWidget(add_custom_btn)
        c1_lay.addLayout(custom_row)

        splitter.addWidget(col1)

        # Column 2: Available Songs (from Folder Names)
        col2 = QFrame()
        col2.setObjectName("ClassicalCard")
        c2_lay = QVBoxLayout(col2)
        c2_lay.setContentsMargins(12, 12, 12, 12)
        c2_lay.setSpacing(8)

        c2_hdr = QLabel("2단계 · 발견된 곡 목록 (폴더명 기준)")
        c2_hdr.setObjectName("SectionHeader")
        c2_lay.addWidget(c2_hdr)

        self.song_search = QLineEdit()
        self.song_search.setPlaceholderText("곡 제목 검색...")
        self.song_search.textChanged.connect(self._refresh_available_songs_view)
        c2_lay.addWidget(self.song_search)

        self.avail_list = QListWidget()
        self.avail_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.avail_list.itemDoubleClicked.connect(lambda _: self._add_selected_songs())
        c2_lay.addWidget(self.avail_list, stretch=1)

        c2_btns = QHBoxLayout()
        add_song_btn = QPushButton("선택 곡 추가 →")
        add_song_btn.clicked.connect(self._add_selected_songs)
        c2_btns.addWidget(add_song_btn)

        add_all_btn = QPushButton("전체 추가 →")
        add_all_btn.clicked.connect(self._add_all_songs)
        c2_btns.addWidget(add_all_btn)
        c2_lay.addLayout(c2_btns)

        splitter.addWidget(col2)

        # Column 3: Concert Program Song Order
        col3 = QFrame()
        col3.setObjectName("ClassicalCard")
        c3_lay = QVBoxLayout(col3)
        c3_lay.setContentsMargins(12, 12, 12, 12)
        c3_lay.setSpacing(8)

        c3_hdr = QLabel("3단계 · 필요 곡 리스트 (연주 순서)")
        c3_hdr.setObjectName("SectionHeader")
        c3_lay.addWidget(c3_hdr)

        c3_hint = QLabel("드래그 또는 아래 버튼으로 파트보 내부 곡 순서를 조정하세요.")
        c3_hint.setObjectName("SubtitleLabel")
        c3_lay.addWidget(c3_hint)

        self.program_list = QListWidget()
        self.program_list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.program_list.model().rowsMoved.connect(self._sync_program_order_from_widget)
        c3_lay.addWidget(self.program_list, stretch=1)

        c3_btns = QHBoxLayout()
        up_btn = QPushButton("▲ 위로")
        up_btn.clicked.connect(lambda: self._move_program_song(-1))
        c3_btns.addWidget(up_btn)

        down_btn = QPushButton("▼ 아래로")
        down_btn.clicked.connect(lambda: self._move_program_song(1))
        c3_btns.addWidget(down_btn)

        rm_btn = QPushButton("✕ 제거")
        rm_btn.clicked.connect(self._remove_program_song)
        c3_btns.addWidget(rm_btn)

        clr_btn = QPushButton("비우기")
        clr_btn.clicked.connect(self._clear_program_songs)
        c3_btns.addWidget(clr_btn)
        c3_lay.addLayout(c3_btns)

        splitter.addWidget(col3)
        splitter.setSizes([380, 420, 440])
        main_lay.addWidget(splitter, stretch=1)

        # ── Bottom Action Bar ──────────────────────────────────────────
        action_bar = QFrame()
        action_bar.setObjectName("ClassicalCard")
        act_lay = QHBoxLayout(action_bar)
        act_lay.setContentsMargins(16, 10, 16, 10)

        self.summary_lbl = QLabel("선택된 파트: 0개  |  선택된 곡: 0곡")
        self.summary_lbl.setStyleSheet("font-size: 13px; font-weight: bold;")
        act_lay.addWidget(self.summary_lbl)

        act_lay.addStretch()

        self.generate_btn = QPushButton("🎼 4단계 · 파트보 생성 및 곡 순서 확인 →")
        self.generate_btn.setObjectName("PrimaryButton")
        self.generate_btn.clicked.connect(self._open_preview_and_generate)
        act_lay.addWidget(self.generate_btn)

        main_lay.addWidget(action_bar)
        self._update_status_summary()

    # ── Folder Scanning ────────────────────────────────────────────────
    def _choose_library_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(
            self, "오케스트라 악보 라이브러리 폴더 선택", self.library_dir
        )
        if folder:
            self.library_dir = folder
            self._save_settings()
            self._scan_folder(Path(folder))

    def _refresh_library(self) -> None:
        if self.library_dir and Path(self.library_dir).exists():
            self._scan_folder(Path(self.library_dir))
        else:
            self._choose_library_folder()

    def _scan_folder(self, root: Path) -> None:
        self.folder_edit.setText(str(root))
        self.all_songs = scan_library(root)
        self.scan_badge.setText(f"총 {len(self.all_songs)}곡 발견")
        self._refresh_available_songs_view()

    def _refresh_available_songs_view(self) -> None:
        q = self.song_search.text().strip().lower()
        self.avail_list.clear()
        for song in self.all_songs:
            if q and q not in song.title.lower():
                continue
            item = QListWidgetItem(f"🎵  {song.title}   [{song.summary_badge}]")
            item.setData(Qt.ItemDataRole.UserRole, song)
            self.avail_list.addItem(item)

    # ── Part Checkboxes ────────────────────────────────────────────────
    def _filter_parts(self, text: str) -> None:
        q = text.strip().lower()
        for pid, cb in self.part_checkboxes.items():
            spec = self.part_specs[pid]
            visible = (
                not q
                or q in spec.name_en.lower()
                or q in spec.name_ko.lower()
                or q in spec.name_it.lower()
            )
            cb.setVisible(visible)

    def _toggle_section(self, section_id: str) -> None:
        cbs = [
            self.part_checkboxes[p.id]
            for p in self.part_specs.values()
            if p.section == section_id and p.id in self.part_checkboxes
        ]
        if not cbs:
            return
        all_checked = all(cb.isChecked() for cb in cbs)
        for cb in cbs:
            cb.setChecked(not all_checked)

    def _clear_all_parts(self) -> None:
        for cb in self.part_checkboxes.values():
            cb.setChecked(False)

    def _add_custom_part(self) -> None:
        name = self.custom_part_input.text().strip()
        if not name:
            return
        spec = create_custom_part(name)
        if spec.id in self.part_checkboxes:
            self.part_checkboxes[spec.id].setChecked(True)
            self.custom_part_input.clear()
            return
        self.part_specs[spec.id] = spec
        cb = QCheckBox(spec.name_en)
        cb.setChecked(True)
        cb.stateChanged.connect(self._update_status_summary)
        self.custom_lay.addWidget(cb)
        self.custom_grp.setVisible(True)
        self.part_checkboxes[spec.id] = cb
        self.custom_part_input.clear()
        self._update_status_summary()

    def _selected_parts(self) -> List[PartSpec]:
        return [
            self.part_specs[pid]
            for pid, cb in self.part_checkboxes.items()
            if cb.isChecked()
        ]

    # ── Program Song List ──────────────────────────────────────────────
    def _add_selected_songs(self) -> None:
        for item in self.avail_list.selectedItems():
            song: SongFolder = item.data(Qt.ItemDataRole.UserRole)
            self.program_songs.append(song)
        self._refresh_program_list()

    def _add_all_songs(self) -> None:
        for i in range(self.avail_list.count()):
            song: SongFolder = self.avail_list.item(i).data(Qt.ItemDataRole.UserRole)
            self.program_songs.append(song)
        self._refresh_program_list()

    def _refresh_program_list(self, select_row: int = -1) -> None:
        self.program_list.clear()
        for idx, song in enumerate(self.program_songs, start=1):
            it = QListWidgetItem(f"{idx:02d}.  {song.title}   ({song.summary_badge})")
            it.setData(Qt.ItemDataRole.UserRole, song)
            self.program_list.addItem(it)
        if 0 <= select_row < self.program_list.count():
            self.program_list.setCurrentRow(select_row)
        self._update_status_summary()

    def _sync_program_order_from_widget(self) -> None:
        reordered: List[SongFolder] = []
        for i in range(self.program_list.count()):
            song = self.program_list.item(i).data(Qt.ItemDataRole.UserRole)
            if song is not None:
                reordered.append(song)
        self.program_songs = reordered
        self._refresh_program_list()

    def _move_program_song(self, delta: int) -> None:
        row = self.program_list.currentRow()
        nxt = row + delta
        if row < 0 or nxt < 0 or nxt >= len(self.program_songs):
            return
        self.program_songs[row], self.program_songs[nxt] = (
            self.program_songs[nxt],
            self.program_songs[row],
        )
        self._refresh_program_list(select_row=nxt)

    def _remove_program_song(self) -> None:
        row = self.program_list.currentRow()
        if 0 <= row < len(self.program_songs):
            self.program_songs.pop(row)
            self._refresh_program_list(select_row=min(row, len(self.program_songs) - 1))

    def _clear_program_songs(self) -> None:
        self.program_songs.clear()
        self._refresh_program_list()

    def _update_status_summary(self) -> None:
        p_cnt = len(self._selected_parts())
        s_cnt = len(self.program_songs)
        self.summary_lbl.setText(f"선택된 파트: {p_cnt}개  |  선택된 곡: {s_cnt}곡")
        self.generate_btn.setEnabled(p_cnt > 0 and s_cnt > 0)

    # ── Settings & Generation ──────────────────────────────────────────
    def _open_collector(self) -> None:
        if not self.library_dir or not Path(self.library_dir).exists():
            QMessageBox.information(
                self, "안내", "먼저 1차로 사용할 악보 라이브러리 폴더를 선택해 주세요."
            )
            self._choose_library_folder()
            if not self.library_dir or not Path(self.library_dir).exists():
                return

        dlg = CollectorDialog(Path(self.library_dir), parent=self)
        dlg.setStyleSheet(self.styleSheet())
        dlg.exec()
        if dlg.library_changed:
            self._scan_folder(Path(self.library_dir))

    def _open_archive_csv(self) -> None:
        if not self.all_songs:
            QMessageBox.information(
                self, "안내", "먼저 악보 라이브러리 폴더를 선택해 곡 목록을 불러와 주세요."
            )
            return

        preselected = list(self.program_songs)
        if not preselected:
            for item in self.avail_list.selectedItems():
                song = item.data(Qt.ItemDataRole.UserRole)
                if song is not None:
                    preselected.append(song)

        dlg = ArchiveCsvDialog(
            all_songs=self.all_songs,
            preselected_songs=preselected,
            default_save_dir=self.last_save_dir or self.library_dir,
            parent=self,
        )
        dlg.setStyleSheet(self.styleSheet())
        dlg.exec()

    def _open_settings(self) -> None:
        dlg = SettingsDialog(
            current_theme_id=self.current_theme_id,
            on_preview_theme=self.apply_theme,
            parent=self,
        )
        if dlg.exec() == dlg.DialogCode.Accepted:
            self.current_theme_id = dlg.selected_theme_id
            self.apply_theme(get_theme(self.current_theme_id))
            self._save_settings()

    def _open_preview_and_generate(self) -> None:
        parts = self._selected_parts()
        if not parts or not self.program_songs:
            QMessageBox.information(self, "안내", "파트와 곡을 각각 1개 이상 선택해 주세요.")
            return

        # Build matching plan for each selected part across selected songs in order
        part_plans = []
        for part in parts:
            matched_items = [match_part_for_song(song, part) for song in self.program_songs]
            part_plans.append((part, matched_items))

        dlg = PreviewSaveDialog(
            part_plans=part_plans,
            last_save_dir=self.last_save_dir,
            parent=self,
        )
        dlg.setStyleSheet(self.styleSheet())
        dlg.exec()
        if dlg.last_save_dir:
            self.last_save_dir = dlg.last_save_dir
            self._save_settings()
