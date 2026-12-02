"""
Classical Instrument Theme Settings Dialog.
Allows choosing from 25 symphony orchestra instrument themes organized by family.
"""

from __future__ import annotations

from typing import Callable, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from core.themes import THEME_FAMILIES, THEMES, InstrumentTheme, get_theme


class SettingsDialog(QDialog):
    def __init__(
        self,
        current_theme_id: str,
        on_preview_theme: Optional[Callable[[InstrumentTheme], None]] = None,
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("테마 설정 — 오케스트라 악기별 클래식 테마")
        self.resize(760, 540)
        self._initial_theme_id = current_theme_id
        self._selected_theme_id = current_theme_id
        self._on_preview = on_preview_theme

        self._build_ui()
        self._select_current_theme()

    @property
    def selected_theme_id(self) -> str:
        return self._selected_theme_id

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(12)

        header = QLabel("🎻 심포니 오케스트라 악기별 클래식 테마")
        header.setObjectName("SectionHeader")
        root.addWidget(header)

        desc = QLabel(
            "원하는 악기를 선택하면 색감과 클래식 배경 분위기가 즉시 미리보기 적용됩니다."
        )
        desc.setObjectName("SubtitleLabel")
        root.addWidget(desc)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left: Family selector
        left_box = QWidget()
        left_lay = QVBoxLayout(left_box)
        left_lay.setContentsMargins(0, 0, 6, 0)
        left_lbl = QLabel("악기군 (Sezione)")
        left_lbl.setStyleSheet("font-weight: bold;")
        left_lay.addWidget(left_lbl)

        self.family_list = QListWidget()
        for fam_id, fam_label in THEME_FAMILIES:
            it = QListWidgetItem(fam_label)
            it.setData(Qt.ItemDataRole.UserRole, fam_id)
            self.family_list.addItem(it)
        self.family_list.currentRowChanged.connect(self._on_family_changed)
        left_lay.addWidget(self.family_list)
        splitter.addWidget(left_box)

        # Right: Instruments in selected family + color swatch preview
        right_box = QWidget()
        right_lay = QVBoxLayout(right_box)
        right_lay.setContentsMargins(6, 0, 0, 0)
        right_lbl = QLabel("악기 테마 (Strumento)")
        right_lbl.setStyleSheet("font-weight: bold;")
        right_lay.addWidget(right_lbl)

        self.theme_list = QListWidget()
        self.theme_list.currentItemChanged.connect(self._on_theme_item_changed)
        right_lay.addWidget(self.theme_list, stretch=1)

        # Live palette swatch card
        self.swatch_card = QFrame()
        self.swatch_card.setObjectName("ClassicalCard")
        swatch_lay = QVBoxLayout(self.swatch_card)
        swatch_lay.setContentsMargins(12, 10, 12, 10)
        swatch_lay.setSpacing(6)

        self.swatch_title = QLabel("")
        self.swatch_title.setStyleSheet("font-weight: bold; font-size: 14px;")
        swatch_lay.addWidget(self.swatch_title)

        self.swatch_row = QHBoxLayout()
        self.swatch_chips: list[QLabel] = []
        for _ in range(4):
            chip = QLabel("  ")
            chip.setFixedHeight(22)
            chip.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.swatch_chips.append(chip)
            self.swatch_row.addWidget(chip)
        swatch_lay.addLayout(self.swatch_row)

        right_lay.addWidget(self.swatch_card)
        splitter.addWidget(right_box)

        splitter.setSizes([240, 480])
        root.addWidget(splitter, stretch=1)

        # Bottom buttons
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        cancel_btn = QPushButton("취소")
        cancel_btn.clicked.connect(self._on_cancel)
        btn_row.addWidget(cancel_btn)

        apply_btn = QPushButton("테마 적용")
        apply_btn.setObjectName("PrimaryButton")
        apply_btn.clicked.connect(self.accept)
        btn_row.addWidget(apply_btn)

        root.addLayout(btn_row)

    def _select_current_theme(self) -> None:
        theme = get_theme(self._initial_theme_id)
        for i in range(self.family_list.count()):
            if self.family_list.item(i).data(Qt.ItemDataRole.UserRole) == theme.family:
                self.family_list.setCurrentRow(i)
                break
        for i in range(self.theme_list.count()):
            if self.theme_list.item(i).data(Qt.ItemDataRole.UserRole) == theme.id:
                self.theme_list.setCurrentRow(i)
                break

    def _on_family_changed(self, row: int) -> None:
        if row < 0:
            return
        fam_id = self.family_list.item(row).data(Qt.ItemDataRole.UserRole)
        self.theme_list.clear()
        for t in THEMES:
            if t.family == fam_id:
                label = f"{t.name_ko}  —  {t.name_it} ({t.name_en})"
                it = QListWidgetItem(label)
                it.setData(Qt.ItemDataRole.UserRole, t.id)
                self.theme_list.addItem(it)

        # Select matching theme if in this family, else first
        selected_idx = 0
        for i in range(self.theme_list.count()):
            if self.theme_list.item(i).data(Qt.ItemDataRole.UserRole) == self._selected_theme_id:
                selected_idx = i
                break
        if self.theme_list.count() > 0:
            self.theme_list.setCurrentRow(selected_idx)

    def _on_theme_item_changed(
        self, current: Optional[QListWidgetItem], _prev: Optional[QListWidgetItem]
    ) -> None:
        if current is None:
            return
        tid = current.data(Qt.ItemDataRole.UserRole)
        self._selected_theme_id = tid
        theme = get_theme(tid)
        self._update_swatch(theme)
        if self._on_preview:
            self._on_preview(theme)

    def _update_swatch(self, theme: InstrumentTheme) -> None:
        self.swatch_title.setText(f"{theme.name_it} · {theme.name_ko}")
        colors = [
            ("배경", theme.bg_dark, theme.text_primary),
            ("패널", theme.panel_solid, theme.text_primary),
            ("테두리", theme.border, theme.text_primary),
            ("포인트", theme.accent, theme.accent_text),
        ]
        for chip, (name, bg, fg) in zip(self.swatch_chips, colors):
            chip.setText(name)
            chip.setStyleSheet(
                f"background-color: {bg}; color: {fg}; border: 1px solid {theme.border}; "
                "border-radius: 4px; font-size: 11px; font-weight: bold;"
            )

    def _on_cancel(self) -> None:
        if self._on_preview:
            self._on_preview(get_theme(self._initial_theme_id))
        self.reject()
