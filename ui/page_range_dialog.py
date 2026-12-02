"""
Visual PDF Page-Range Picker Dialog for Combined Orchestra Scores/Parts PDFs.
Lets the user browse pages of a combined PDF and visually pick start & end pages.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import pymupdf
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QSplitter,
    QVBoxLayout,
    QWidget,
)


class PageRangeDialog(QDialog):
    def __init__(
        self,
        pdf_path: Path,
        part_label: str,
        song_title: str,
        initial_start: int = 1,
        initial_end: int = 1,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.pdf_path = pdf_path
        self.setWindowTitle(f"페이지 범위 지정 — {song_title} [{part_label}]")
        self.resize(960, 680)

        self._doc = pymupdf.open(pdf_path)
        self.total_pages = max(1, len(self._doc))
        self._start_page = max(1, min(initial_start, self.total_pages))
        self._end_page = max(self._start_page, min(initial_end, self.total_pages))

        self._build_ui(part_label, song_title)
        self._populate_pages()
        self.page_list.setCurrentRow(self._start_page - 1)

    @property
    def start_page(self) -> int:
        return self.start_spin.value()

    @property
    def end_page(self) -> int:
        return self.end_spin.value()

    def _build_ui(self, part_label: str, song_title: str) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        top = QLabel(
            f"📄 {song_title}  |  대상 파트: {part_label}  |  파일: {self.pdf_path.name} (총 {self.total_pages}쪽)"
        )
        top.setObjectName("SectionHeader")
        root.addWidget(top)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left: Page list
        left = QWidget()
        left_lay = QVBoxLayout(left)
        left_lay.setContentsMargins(0, 0, 6, 0)
        left_lay.addWidget(QLabel("페이지 목록 (클릭하여 미리보기)"))
        self.page_list = QListWidget()
        self.page_list.currentRowChanged.connect(self._render_preview)
        left_lay.addWidget(self.page_list)
        splitter.addWidget(left)

        # Right: Large page preview
        right = QWidget()
        right_lay = QVBoxLayout(right)
        right_lay.setContentsMargins(6, 0, 0, 0)

        quick_row = QHBoxLayout()
        self.cur_page_lbl = QLabel("현재 미리보기: 1쪽")
        self.cur_page_lbl.setStyleSheet("font-weight: bold;")
        quick_row.addWidget(self.cur_page_lbl)
        quick_row.addStretch()

        set_start_btn = QPushButton("이 페이지를 시작 페이지로")
        set_start_btn.clicked.connect(self._set_current_as_start)
        quick_row.addWidget(set_start_btn)

        set_end_btn = QPushButton("이 페이지를 끝 페이지로")
        set_end_btn.clicked.connect(self._set_current_as_end)
        quick_row.addWidget(set_end_btn)
        right_lay.addLayout(quick_row)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.preview_label = QLabel("페이지를 선택하세요")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.scroll.setWidget(self.preview_label)
        right_lay.addWidget(self.scroll, stretch=1)

        splitter.addWidget(right)
        splitter.setSizes([240, 680])
        root.addWidget(splitter, stretch=1)

        # Range selector bar
        bottom = QHBoxLayout()
        bottom.addWidget(QLabel("시작 페이지:"))
        self.start_spin = QSpinBox()
        self.start_spin.setRange(1, self.total_pages)
        self.start_spin.setValue(self._start_page)
        self.start_spin.valueChanged.connect(self._sync_spins)
        bottom.addWidget(self.start_spin)

        bottom.addWidget(QLabel(" ~  끝 페이지:"))
        self.end_spin = QSpinBox()
        self.end_spin.setRange(1, self.total_pages)
        self.end_spin.setValue(self._end_page)
        self.end_spin.valueChanged.connect(self._sync_spins)
        bottom.addWidget(self.end_spin)

        self.count_badge = QLabel("")
        self.count_badge.setObjectName("BadgeLabel")
        bottom.addWidget(self.count_badge)
        self._update_count_badge()

        bottom.addStretch()

        cancel_btn = QPushButton("취소")
        cancel_btn.clicked.connect(self.reject)
        bottom.addWidget(cancel_btn)

        ok_btn = QPushButton("이 범위로 확정")
        ok_btn.setObjectName("PrimaryButton")
        ok_btn.clicked.connect(self.accept)
        bottom.addWidget(ok_btn)

        root.addLayout(bottom)

    def _populate_pages(self) -> None:
        # Also include TOC bookmark hints next to page numbers if present
        toc_map: dict[int, str] = {}
        try:
            for entry in self._doc.get_toc():
                if len(entry) >= 3:
                    p = int(entry[2])
                    if p not in toc_map:
                        toc_map[p] = str(entry[1]).strip()
        except Exception:
            pass

        for i in range(1, self.total_pages + 1):
            hint = f"  [{toc_map[i]}]" if i in toc_map else ""
            it = QListWidgetItem(f"{i:>3} 페이지{hint}")
            self.page_list.addItem(it)

    def _render_preview(self, row: int) -> None:
        if row < 0 or row >= self.total_pages:
            return
        self.cur_page_lbl.setText(f"현재 미리보기: {row + 1} / {self.total_pages}쪽")
        page = self._doc[row]
        mat = pymupdf.Matrix(1.25, 1.25)
        pix = page.get_pixmap(matrix=mat, alpha=False)
        qimg = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888)
        self.preview_label.setPixmap(QPixmap.fromImage(qimg.copy()))

    def _set_current_as_start(self) -> None:
        p = self.page_list.currentRow() + 1
        if p >= 1:
            self.start_spin.setValue(p)
            if self.end_spin.value() < p:
                self.end_spin.setValue(p)

    def _set_current_as_end(self) -> None:
        p = self.page_list.currentRow() + 1
        if p >= 1:
            if p < self.start_spin.value():
                self.start_spin.setValue(p)
            self.end_spin.setValue(p)

    def _sync_spins(self) -> None:
        if self.end_spin.value() < self.start_spin.value():
            self.end_spin.setValue(self.start_spin.value())
        self._update_count_badge()

    def _update_count_badge(self) -> None:
        cnt = self.end_spin.value() - self.start_spin.value() + 1
        self.count_badge.setText(f"선택: {cnt}쪽")

    def closeEvent(self, event) -> None:
        try:
            self._doc.close()
        except Exception:
            pass
        super().closeEvent(event)
