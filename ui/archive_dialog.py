from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import List, Optional, Sequence

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.archive import SongInventoryRow, build_song_inventory, export_inventory_csv
from core.scanner import SongFolder


class ArchiveCsvDialog(QDialog):
    def __init__(
        self,
        all_songs: Sequence[SongFolder],
        preselected_songs: Sequence[SongFolder] = (),
        default_save_dir: str = "",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.all_songs = list(all_songs)
        self.preselected_titles = {s.title for s in preselected_songs}
        self.default_save_dir = default_save_dir
        self.inventory_rows: List[SongInventoryRow] = []

        self.setWindowTitle("곡별 보유 파트 현황표 (CSV) 만들기")
        self.resize(1180, 720)
        self._build_ui()
        self._populate_song_list()
        if self.preselected_titles:
            self._build_preview()

    def _build_ui(self) -> None:
        root_lay = QVBoxLayout(self)
        root_lay.setContentsMargins(16, 14, 16, 14)
        root_lay.setSpacing(10)

        hdr = QLabel("📊 선택한 곡들의 보유 파트 · 페이지 현황표 만들기 (CSV)")
        hdr.setObjectName("SectionHeader")
        root_lay.addWidget(hdr)

        sub = QLabel("왼쪽에서 현황표에 넣을 곡들을 체크한 뒤 [현황표 미리보기] → [CSV 저장]을 누르세요.")
        sub.setObjectName("SubtitleLabel")
        root_lay.addWidget(sub)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        left = QFrame()
        left.setObjectName("ClassicalCard")
        l_lay = QVBoxLayout(left)
        l_lay.setContentsMargins(10, 10, 10, 10)
        l_lay.setSpacing(8)

        l_lay.addWidget(QLabel("1. 현황표에 포함할 곡 선택"))
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("곡 제목 검색...")
        self.search_edit.textChanged.connect(self._filter_song_list)
        l_lay.addWidget(self.search_edit)

        self.song_list = QListWidget()
        l_lay.addWidget(self.song_list, stretch=1)

        l_btns = QHBoxLayout()
        b_all = QPushButton("전체 선택")
        b_all.clicked.connect(lambda: self._set_all_checked(True))
        l_btns.addWidget(b_all)

        b_none = QPushButton("전체 해제")
        b_none.clicked.connect(lambda: self._set_all_checked(False))
        l_btns.addWidget(b_none)

        b_prev = QPushButton("현황표 미리보기 →")
        b_prev.setObjectName("PrimaryButton")
        b_prev.clicked.connect(self._build_preview)
        l_btns.addWidget(b_prev)
        l_lay.addLayout(l_btns)

        splitter.addWidget(left)

        right = QFrame()
        right.setObjectName("ClassicalCard")
        r_lay = QVBoxLayout(right)
        r_lay.setContentsMargins(10, 10, 10, 10)
        r_lay.setSpacing(8)

        self.preview_lbl = QLabel("2. 보유 현황표 미리보기 (선택된 곡: 0곡)")
        r_lay.addWidget(self.preview_lbl)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["곡 제목", "구성 방식", "PDF 수", "총 페이지", "보유 파트 수", "보유 파트 목록"]
        )
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        self.table.setColumnWidth(0, 220)
        r_lay.addWidget(self.table, stretch=1)

        splitter.addWidget(right)
        splitter.setSizes([380, 760])
        root_lay.addWidget(splitter, stretch=1)

        bottom = QHBoxLayout()
        bottom.addStretch()

        self.save_btn = QPushButton("💾 CSV 파일로 저장 (엑셀 호환)")
        self.save_btn.setObjectName("PrimaryButton")
        self.save_btn.clicked.connect(self._save_csv)
        bottom.addWidget(self.save_btn)

        close_btn = QPushButton("닫기")
        close_btn.clicked.connect(self.accept)
        bottom.addWidget(close_btn)
        root_lay.addLayout(bottom)

    def _populate_song_list(self) -> None:
        self.song_list.clear()
        for song in self.all_songs:
            item = QListWidgetItem(f"{song.title}  [{song.summary_badge}]")
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            checked = song.title in self.preselected_titles
            item.setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
            item.setData(Qt.ItemDataRole.UserRole, song)
            self.song_list.addItem(item)

    def _filter_song_list(self, text: str) -> None:
        q = text.strip().lower()
        for i in range(self.song_list.count()):
            item = self.song_list.item(i)
            song: SongFolder = item.data(Qt.ItemDataRole.UserRole)
            item.setHidden(bool(q) and q not in song.title.lower())

    def _set_all_checked(self, checked: bool) -> None:
        state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        for i in range(self.song_list.count()):
            item = self.song_list.item(i)
            if not item.isHidden():
                item.setCheckState(state)

    def _checked_songs(self) -> List[SongFolder]:
        selected: List[SongFolder] = []
        for i in range(self.song_list.count()):
            item = self.song_list.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                selected.append(item.data(Qt.ItemDataRole.UserRole))
        return selected

    def _build_preview(self) -> None:
        selected = self._checked_songs()
        if not selected:
            QMessageBox.information(self, "안내", "현황표를 만들 곡을 1개 이상 체크해 주세요.")
            return

        self.inventory_rows = build_song_inventory(selected)
        self.preview_lbl.setText(f"2. 보유 현황표 미리보기 (선택된 곡: {len(self.inventory_rows)}곡)")
        self.table.setRowCount(len(self.inventory_rows))
        for r, row in enumerate(self.inventory_rows):
            self.table.setItem(r, 0, QTableWidgetItem(row.song_title))
            self.table.setItem(r, 1, QTableWidgetItem(row.mode_label))
            self.table.setItem(r, 2, QTableWidgetItem(str(row.pdf_count)))
            self.table.setItem(r, 3, QTableWidgetItem(str(row.total_pages)))
            self.table.setItem(r, 4, QTableWidgetItem(f"{len(row.matched_parts)}개"))
            self.table.setItem(
                r, 5, QTableWidgetItem(", ".join(row.matched_parts) if row.matched_parts else "-")
            )

    def _save_csv(self) -> None:
        if not self.inventory_rows:
            self._build_preview()
            if not self.inventory_rows:
                return

        default_name = f"악보_보유현황표_{datetime.now().strftime('%Y%m%d')}.csv"
        initial = str(Path(self.default_save_dir) / default_name) if self.default_save_dir else default_name
        save_path, _ = QFileDialog.getSaveFileName(
            self, "곡별 보유 현황표 CSV 저장", initial, "CSV Files (*.csv)"
        )
        if not save_path:
            return

        try:
            out = export_inventory_csv(self.inventory_rows, Path(save_path))
            QMessageBox.information(
                self,
                "저장 완료",
                f"선택한 {len(self.inventory_rows)}곡의 보유 현황표를 저장했습니다.\n{out}",
            )
        except Exception as exc:
            QMessageBox.critical(self, "저장 실패", f"CSV 저장 중 오류가 발생했습니다.\n{exc}")
