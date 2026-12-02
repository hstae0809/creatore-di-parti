"""
Final Verification, Song-Order Confirmation & Save Dialog.
Matches user workflow:
  (파일 생성) -> 파일 내부 곡 순서 확인 후 저장 -> 저장 위치 선택 후 저장
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional, Tuple

import pymupdf
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage, QPixmap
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
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.instruments import PartSpec
from core.pdf_builder import build_all_parts
from core.scanner import PartMatchItem, get_pdf_page_count
from ui.page_range_dialog import PageRangeDialog


class PreviewSaveDialog(QDialog):
    def __init__(
        self,
        part_plans: List[Tuple[PartSpec, List[PartMatchItem]]],
        last_save_dir: str = "",
        parent: Optional[QWidget] = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("파트보 내부 곡 순서 확인 및 저장 — Creatore di Parti")
        self.resize(1180, 740)

        self.part_plans: List[Tuple[PartSpec, List[PartMatchItem]]] = part_plans
        self.last_save_dir = last_save_dir
        self._preview_doc: Optional[pymupdf.Document] = None
        self._preview_doc_path: Optional[Path] = None
        self._preview_page_num: int = 1
        self._preview_start: int = 1
        self._preview_end: int = 1

        self._build_ui()
        self._refresh_part_list(select_row=0)

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        header = QLabel("🎼 생성될 파트보 내부 곡 순서 확인 및 미리보기")
        header.setObjectName("SectionHeader")
        root.addWidget(header)

        desc = QLabel(
            "좌측에서 파트를 선택해 각 PDF 내부에 들어갈 곡 순서·페이지 범위를 확인하고 수정할 수 있습니다. "
            "확인이 끝나면 하단에서 저장 위치를 선택해 일괄 저장하세요."
        )
        desc.setObjectName("SubtitleLabel")
        root.addWidget(desc)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # ── Left: Selected Parts List ──────────────────────────────────
        left_card = QFrame()
        left_card.setObjectName("ClassicalCard")
        left_lay = QVBoxLayout(left_card)
        left_lay.setContentsMargins(10, 10, 10, 10)
        left_lay.addWidget(QLabel("생성 대상 파트 목록"))

        self.part_list = QListWidget()
        self.part_list.currentRowChanged.connect(self._on_part_selected)
        left_lay.addWidget(self.part_list)
        splitter.addWidget(left_card)

        # ── Center: Song Order Table for Selected Part ─────────────────
        center_card = QFrame()
        center_card.setObjectName("ClassicalCard")
        center_lay = QVBoxLayout(center_card)
        center_lay.setContentsMargins(10, 10, 10, 10)
        center_lay.setSpacing(8)

        self.center_title = QLabel("내부 곡 순서")
        self.center_title.setStyleSheet("font-weight: bold; font-size: 14px;")
        center_lay.addWidget(self.center_title)

        self.song_table = QTableWidget(0, 5)
        self.song_table.setHorizontalHeaderLabels(["순서", "곡 제목", "원본 파일", "페이지 범위", "상태"])
        self.song_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.song_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.song_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.song_table.verticalHeader().setVisible(False)
        hdr = self.song_table.horizontalHeader()
        hdr.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        hdr.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        hdr.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.song_table.currentCellChanged.connect(self._on_song_row_changed)
        center_lay.addWidget(self.song_table, stretch=1)

        ctrl_row = QHBoxLayout()
        btn_up = QPushButton("▲ 위로")
        btn_up.clicked.connect(lambda: self._move_song(-1))
        ctrl_row.addWidget(btn_up)

        btn_down = QPushButton("▼ 아래로")
        btn_down.clicked.connect(lambda: self._move_song(1))
        ctrl_row.addWidget(btn_down)

        btn_del = QPushButton("✕ 이 파트에서 제외")
        btn_del.clicked.connect(self._remove_song_from_part)
        ctrl_row.addWidget(btn_del)

        ctrl_row.addStretch()

        btn_range = QPushButton("📖 페이지 범위 지정 (합본)")
        btn_range.clicked.connect(self._pick_page_range)
        ctrl_row.addWidget(btn_range)

        btn_browse = QPushButton("📂 PDF 파일 직접 지정")
        btn_browse.clicked.connect(self._browse_replacement_pdf)
        ctrl_row.addWidget(btn_browse)

        center_lay.addLayout(ctrl_row)
        splitter.addWidget(center_card)

        # ── Right: Live PDF Page Preview ───────────────────────────────
        right_card = QFrame()
        right_card.setObjectName("ClassicalCard")
        right_lay = QVBoxLayout(right_card)
        right_lay.setContentsMargins(10, 10, 10, 10)
        right_lay.setSpacing(6)

        nav_row = QHBoxLayout()
        self.preview_info = QLabel("악보 미리보기")
        self.preview_info.setStyleSheet("font-weight: bold;")
        nav_row.addWidget(self.preview_info)
        nav_row.addStretch()

        self.btn_prev_page = QPushButton("◀")
        self.btn_prev_page.setFixedWidth(34)
        self.btn_prev_page.clicked.connect(lambda: self._step_preview(-1))
        nav_row.addWidget(self.btn_prev_page)

        self.btn_next_page = QPushButton("▶")
        self.btn_next_page.setFixedWidth(34)
        self.btn_next_page.clicked.connect(lambda: self._step_preview(1))
        nav_row.addWidget(self.btn_next_page)
        right_lay.addLayout(nav_row)

        self.preview_scroll = QScrollArea()
        self.preview_scroll.setWidgetResizable(True)
        self.preview_lbl = QLabel("곡을 선택하면 첫 페이지 악보가 표시됩니다.")
        self.preview_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_scroll.setWidget(self.preview_lbl)
        right_lay.addWidget(self.preview_scroll, stretch=1)
        splitter.addWidget(right_card)

        splitter.setSizes([230, 560, 360])
        root.addWidget(splitter, stretch=1)

        # ── Bottom Bar: Prefix + Save Location & Export ────────────────
        bottom_card = QFrame()
        bottom_card.setObjectName("ClassicalCard")
        bot_lay = QHBoxLayout(bottom_card)
        bot_lay.setContentsMargins(12, 10, 12, 10)
        bot_lay.setSpacing(10)

        bot_lay.addWidget(QLabel("파일명 접두사 (선택):"))
        self.prefix_edit = QLineEdit()
        self.prefix_edit.setPlaceholderText("예: 2026_정기연주회 (비우면 파트명.pdf)")
        self.prefix_edit.setFixedWidth(260)
        bot_lay.addWidget(self.prefix_edit)

        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        bot_lay.addWidget(self.progress_bar, stretch=1)

        close_btn = QPushButton("닫기")
        close_btn.clicked.connect(self.reject)
        bot_lay.addWidget(close_btn)

        self.save_btn = QPushButton("💾 저장 위치 선택 및 PDF 저장")
        self.save_btn.setObjectName("PrimaryButton")
        self.save_btn.clicked.connect(self._save_all_pdfs)
        bot_lay.addWidget(self.save_btn)

        root.addWidget(bottom_card)

    def _refresh_part_list(self, select_row: int = 0) -> None:
        self.part_list.blockSignals(True)
        self.part_list.clear()
        for part, items in self.part_plans:
            ready = [it for it in items if it.status != "missing" and it.pdf_path]
            total_pages = sum(it.page_count for it in ready)
            missing_cnt = len(items) - len(ready)
            warn = f" ⚠미매칭 {missing_cnt}" if missing_cnt > 0 else ""
            text = f"{part.name_en} ({part.name_ko})\n  {len(ready)}/{len(items)}곡 · {total_pages}쪽{warn}"
            self.part_list.addItem(QListWidgetItem(text))
        self.part_list.blockSignals(False)

        if self.part_list.count() > 0:
            row = max(0, min(select_row, self.part_list.count() - 1))
            self.part_list.setCurrentRow(row)
            self._on_part_selected(row)

    def _current_plan(self) -> Optional[Tuple[PartSpec, List[PartMatchItem]]]:
        row = self.part_list.currentRow()
        if 0 <= row < len(self.part_plans):
            return self.part_plans[row]
        return None

    def _on_part_selected(self, row: int) -> None:
        if row < 0 or row >= len(self.part_plans):
            return
        part, items = self.part_plans[row]
        ready_pages = sum(it.page_count for it in items if it.status != "missing")
        self.center_title.setText(
            f"🎻 {part.display_label} — 내부 곡 순서 (총 {len(items)}곡, {ready_pages}쪽)"
        )

        self.song_table.blockSignals(True)
        self.song_table.setRowCount(len(items))
        for idx, it in enumerate(items):
            self.song_table.setItem(idx, 0, QTableWidgetItem(f"{idx + 1:02d}"))
            self.song_table.setItem(idx, 1, QTableWidgetItem(it.song_title))
            fname = it.pdf_path.name if it.pdf_path else "(없음)"
            self.song_table.setItem(idx, 2, QTableWidgetItem(fname))
            self.song_table.setItem(idx, 3, QTableWidgetItem(it.range_label))
            status_item = QTableWidgetItem(it.status_label)
            if it.status == "missing":
                status_item.setToolTip(it.note)
            self.song_table.setItem(idx, 4, status_item)
        self.song_table.blockSignals(False)

        if items:
            self.song_table.selectRow(0)
            self._show_song_preview(items[0])
        else:
            self._clear_preview("이 파트에 포함된 곡이 없습니다.")

    def _on_song_row_changed(self, row: int, _col: int, _pr: int, _pc: int) -> None:
        plan = self._current_plan()
        if not plan or row < 0 or row >= len(plan[1]):
            return
        self._show_song_preview(plan[1][row])

    def _show_song_preview(self, item: PartMatchItem) -> None:
        if not item.pdf_path or not item.pdf_path.exists():
            self._clear_preview("연결된 PDF 파일이 없습니다.\n하단의 'PDF 파일 직접 지정'을 눌러 파일을 선택하세요.")
            return

        if self._preview_doc_path != item.pdf_path:
            self._close_preview_doc()
            try:
                self._preview_doc = pymupdf.open(item.pdf_path)
                self._preview_doc_path = item.pdf_path
            except Exception as exc:
                self._clear_preview(f"PDF 열기 오류: {exc}")
                return

        self._preview_start = max(1, item.start_page)
        self._preview_end = max(self._preview_start, min(item.end_page, len(self._preview_doc)))
        self._preview_page_num = self._preview_start
        self._render_current_preview_page()

    def _render_current_preview_page(self) -> None:
        if not self._preview_doc:
            return
        p_idx = max(0, min(self._preview_page_num - 1, len(self._preview_doc) - 1))
        page = self._preview_doc[p_idx]
        pix = page.get_pixmap(matrix=pymupdf.Matrix(0.95, 0.95), alpha=False)
        qimg = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888)
        self.preview_lbl.setPixmap(QPixmap.fromImage(qimg.copy()))
        self.preview_info.setText(
            f"미리보기: p.{self._preview_page_num} (범위 {self._preview_start}~{self._preview_end})"
        )
        self.btn_prev_page.setEnabled(self._preview_page_num > self._preview_start)
        self.btn_next_page.setEnabled(self._preview_page_num < self._preview_end)

    def _step_preview(self, delta: int) -> None:
        if not self._preview_doc:
            return
        nxt = self._preview_page_num + delta
        if self._preview_start <= nxt <= self._preview_end:
            self._preview_page_num = nxt
            self._render_current_preview_page()

    def _clear_preview(self, msg: str) -> None:
        self.preview_lbl.setPixmap(QPixmap())
        self.preview_lbl.setText(msg)
        self.preview_info.setText("악보 미리보기")
        self.btn_prev_page.setEnabled(False)
        self.btn_next_page.setEnabled(False)

    def _move_song(self, delta: int) -> None:
        plan = self._current_plan()
        if not plan:
            return
        items = plan[1]
        row = self.song_table.currentRow()
        new_row = row + delta
        if row < 0 or new_row < 0 or new_row >= len(items):
            return
        items[row], items[new_row] = items[new_row], items[row]
        p_row = self.part_list.currentRow()
        self._on_part_selected(p_row)
        self.song_table.selectRow(new_row)

    def _remove_song_from_part(self) -> None:
        plan = self._current_plan()
        if not plan:
            return
        items = plan[1]
        row = self.song_table.currentRow()
        if 0 <= row < len(items):
            items.pop(row)
            p_row = self.part_list.currentRow()
            self._refresh_part_list(select_row=p_row)

    def _pick_page_range(self) -> None:
        plan = self._current_plan()
        if not plan:
            return
        part, items = plan
        row = self.song_table.currentRow()
        if row < 0 or row >= len(items):
            return
        item = items[row]
        if not item.pdf_path or not item.pdf_path.exists():
            self._browse_replacement_pdf()
            if not item.pdf_path or not item.pdf_path.exists():
                return

        dlg = PageRangeDialog(
            pdf_path=item.pdf_path,
            part_label=part.display_label,
            song_title=item.song_title,
            initial_start=item.start_page,
            initial_end=item.end_page,
            parent=self,
        )
        if dlg.exec() == QDialog.DialogCode.Accepted:
            item.start_page = dlg.start_page
            item.end_page = dlg.end_page
            item.total_pdf_pages = dlg.total_pages
            item.status = "combined_manual"
            item.note = "사용자 페이지 범위 지정"
            p_row = self.part_list.currentRow()
            self._refresh_part_list(select_row=p_row)
            self.song_table.selectRow(row)

    def _browse_replacement_pdf(self) -> None:
        plan = self._current_plan()
        if not plan:
            return
        _, items = plan
        row = self.song_table.currentRow()
        if row < 0 or row >= len(items):
            return
        item = items[row]
        start_dir = str(item.song_folder) if item.song_folder.exists() else ""
        file_str, _ = QFileDialog.getOpenFileName(
            self, f"{item.song_title} — 파트 PDF 선택", start_dir, "PDF 파일 (*.pdf)"
        )
        if not file_str:
            return
        p = Path(file_str)
        pc = max(1, get_pdf_page_count(p))
        item.pdf_path = p
        item.start_page = 1
        item.end_page = pc
        item.total_pdf_pages = pc
        item.status = "matched"
        item.note = "사용자 직접 파일 지정"
        p_row = self.part_list.currentRow()
        self._refresh_part_list(select_row=p_row)
        self.song_table.selectRow(row)

    def _save_all_pdfs(self) -> None:
        # Warn if any part has missing items
        missing_count = sum(
            1 for _, items in self.part_plans for it in items if it.status == "missing" or not it.pdf_path
        )
        if missing_count > 0:
            ans = QMessageBox.question(
                self,
                "미매칭 항목 안내",
                f"아직 파일 또는 페이지 범위가 지정되지 않은 항목이 {missing_count}건 있습니다.\n"
                "미지정 항목은 건너뛰고 매칭된 악보만으로 PDF를 저장할까요?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if ans != QMessageBox.StandardButton.Yes:
                return

        save_dir = QFileDialog.getExistingDirectory(
            self, "파트보 PDF 저장 폴더 선택", self.last_save_dir
        )
        if not save_dir:
            return

        self.last_save_dir = save_dir
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, max(1, len(self.part_plans)))
        self.progress_bar.setValue(0)
        self.save_btn.setEnabled(False)

        def on_progress(cur: int, total: int, msg: str) -> None:
            self.progress_bar.setMaximum(total)
            self.progress_bar.setValue(cur)
            self.progress_bar.setFormat(f"{msg} ({cur}/{total})")

        try:
            results = build_all_parts(
                self.part_plans,
                Path(save_dir),
                file_prefix=self.prefix_edit.text().strip(),
                progress_cb=on_progress,
            )
        except Exception as exc:
            QMessageBox.critical(self, "저장 오류", f"PDF 생성 중 오류가 발생했습니다:\n{exc}")
            self.save_btn.setEnabled(True)
            return

        self.save_btn.setEnabled(True)
        created = [r for r in results if r[3] > 0]
        lines = [f"• {lbl} → {path.name} ({songs}곡, {pages}쪽)" for lbl, path, songs, pages in created]
        summary = "\n".join(lines) if lines else "(생성된 페이지가 없습니다)"

        box = QMessageBox(self)
        box.setWindowTitle("저장 완료 — Creatore di Parti")
        box.setText(f"총 {len(created)}개의 파트보 PDF 저장이 완료되었습니다!")
        box.setInformativeText(summary)
        open_btn = box.addButton("저장 폴더 열기", QMessageBox.ButtonRole.ActionRole)
        box.addButton("확인", QMessageBox.ButtonRole.AcceptRole)
        box.exec()

        if box.clickedButton() == open_btn:
            os.startfile(save_dir)
        self.accept()

    def _close_preview_doc(self) -> None:
        if self._preview_doc is not None:
            try:
                self._preview_doc.close()
            except Exception:
                pass
            self._preview_doc = None
            self._preview_doc_path = None

    def closeEvent(self, event) -> None:
        self._close_preview_doc()
        super().closeEvent(event)
