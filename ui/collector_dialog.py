from __future__ import annotations

from pathlib import Path
from typing import List, Optional, Tuple

import pymupdf
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.collector import (
    SheetCandidate,
    StagingItem,
    build_staging_plan,
    commit_staging_plan,
    get_default_scan_dirs,
    get_staging_dir,
    get_telegram_download_dir,
    list_existing_song_folders,
    scan_pc_for_sheets,
    stage_candidates,
)
from core.scanner import STAGING_DIR_NAME


class _ScanWorker(QThread):
    progress = pyqtSignal(int, int, str)
    finished_scan = pyqtSignal(list)

    def __init__(self, search_dirs: List[Path], library_dir: Path, include_all_pdfs: bool = False) -> None:
        super().__init__()
        self.search_dirs = search_dirs
        self.library_dir = library_dir
        self.include_all_pdfs = include_all_pdfs
        self._cancelled = False

    def cancel(self) -> None:
        self._cancelled = True

    def run(self) -> None:
        results = scan_pc_for_sheets(
            self.search_dirs,
            self.library_dir,
            progress_cb=lambda cur, tot, name: self.progress.emit(cur, tot, name),
            cancel_check=lambda: self._cancelled,
            include_all_pdfs=self.include_all_pdfs,
        )
        self.finished_scan.emit(results)


def _render_first_page(pdf_path: Path, max_w: int = 340) -> Optional[QPixmap]:
    try:
        with pymupdf.open(pdf_path) as doc:
            if len(doc) == 0:
                return None
            page = doc[0]
            scale = min(1.8, max_w / max(1.0, page.rect.width))
            pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
            img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888)
            return QPixmap.fromImage(img.copy())
    except Exception:
        return None


class CollectorDialog(QDialog):
    def __init__(self, library_dir: Path, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.library_dir = library_dir
        self.staging_dir = get_staging_dir(library_dir)
        self.library_changed = False

        self.candidates: List[SheetCandidate] = []
        self.staging_items: List[StagingItem] = []
        self.worker: Optional[_ScanWorker] = None

        self.setWindowTitle("PC 악보 수집 및 같은 곡 폴더 정리")
        self.resize(1260, 780)
        self._build_ui()
        self._reload_staging_tab()

    def _build_ui(self) -> None:
        root_lay = QVBoxLayout(self)
        root_lay.setContentsMargins(16, 14, 16, 14)
        root_lay.setSpacing(10)

        hdr = QLabel(
            f"📥 PC 악보 수집 → 1차 임시 폴더({STAGING_DIR_NAME}) → 2차 같은 곡 폴더로 모으기"
        )
        hdr.setObjectName("SectionHeader")
        root_lay.addWidget(hdr)

        sub = QLabel(f"대상 라이브러리: {self.library_dir}   |   임시 폴더: {self.staging_dir}")
        sub.setObjectName("SubtitleLabel")
        root_lay.addWidget(sub)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_scan_tab(), "1단계 · PC 악보 찾기 → 임시 폴더 수집")
        self.tabs.addTab(self._build_staging_tab(), f"2단계 · {STAGING_DIR_NAME} 검토 → 같은 곡 폴더로 모으기")
        self.tabs.currentChanged.connect(self._on_tab_changed)
        root_lay.addWidget(self.tabs, stretch=1)

        bottom = QHBoxLayout()
        bottom.addStretch()
        close_btn = QPushButton("닫기")
        close_btn.clicked.connect(self.accept)
        bottom.addWidget(close_btn)
        root_lay.addLayout(bottom)

    def _build_scan_tab(self) -> QWidget:
        tab = QWidget()
        lay = QVBoxLayout(tab)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(10)

        top_card = QFrame()
        top_card.setObjectName("ClassicalCard")
        t_lay = QHBoxLayout(top_card)
        t_lay.setContentsMargins(12, 10, 12, 10)
        t_lay.setSpacing(12)

        dir_col = QVBoxLayout()
        dir_col.addWidget(QLabel("스캔할 PC 폴더 (체크된 폴더만 탐색, 현재 라이브러리 제외):"))
        self.dir_list = QListWidget()
        self.dir_list.setMaximumHeight(92)
        for p in get_default_scan_dirs():
            self._add_scan_dir_item(p, checked=True)
        dir_col.addWidget(self.dir_list)

        dir_btns = QHBoxLayout()
        add_dir_btn = QPushButton("+ 폴더 추가")
        add_dir_btn.clicked.connect(self._add_scan_dir)
        dir_btns.addWidget(add_dir_btn)

        rm_dir_btn = QPushButton("선택 제거")
        rm_dir_btn.clicked.connect(self._remove_scan_dir)
        dir_btns.addWidget(rm_dir_btn)

        tg_btn = QPushButton("⚡ 텔레그램 폴더만 바로 스캔")
        tg_btn.clicked.connect(self._scan_telegram_only)
        dir_btns.addWidget(tg_btn)
        dir_btns.addStretch()
        dir_col.addLayout(dir_btns)
        t_lay.addLayout(dir_col, stretch=1)

        ctrl_col = QVBoxLayout()
        ctrl_col.addWidget(QLabel("1차 수집 방식:"))
        self.radio_copy = QRadioButton("복사하여 가져오기 (원본 유지, 기본)")
        self.radio_move = QRadioButton("이동하여 가져오기 (원본 이동)")
        self.radio_copy.setChecked(True)
        mode_grp = QButtonGroup(self)
        mode_grp.addButton(self.radio_copy)
        mode_grp.addButton(self.radio_move)
        ctrl_col.addWidget(self.radio_copy)
        ctrl_col.addWidget(self.radio_move)

        self.include_all_chk = QCheckBox("모든 PDF 표시 (자동 필터 해제)")
        ctrl_col.addWidget(self.include_all_chk)

        scan_row = QHBoxLayout()
        self.scan_btn = QPushButton("🔍 악보 스캔 시작")
        self.scan_btn.setObjectName("PrimaryButton")
        self.scan_btn.clicked.connect(self._start_scan)
        scan_row.addWidget(self.scan_btn)

        self.cancel_btn = QPushButton("중단")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self._cancel_scan)
        scan_row.addWidget(self.cancel_btn)
        ctrl_col.addLayout(scan_row)
        ctrl_col.addStretch()
        t_lay.addLayout(ctrl_col)

        lay.addWidget(top_card)

        prog_row = QHBoxLayout()
        self.scan_progress = QProgressBar()
        self.scan_progress.setValue(0)
        self.scan_status = QLabel("스캔 대기 중")
        prog_row.addWidget(self.scan_progress, stretch=1)
        prog_row.addWidget(self.scan_status)
        lay.addLayout(prog_row)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        self.cand_table = QTableWidget(0, 7)
        self.cand_table.setHorizontalHeaderLabels(
            ["선택", "파일명", "신뢰도", "쪽수", "인식 파트", "판별 근거", "원본 경로"]
        )
        self.cand_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.cand_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.cand_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.cand_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        self.cand_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.cand_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.cand_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.cand_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.Interactive)
        self.cand_table.horizontalHeader().setSectionResizeMode(6, QHeaderView.ResizeMode.Stretch)
        self.cand_table.setColumnWidth(1, 220)
        self.cand_table.setColumnWidth(5, 190)
        self.cand_table.currentCellChanged.connect(self._preview_candidate_row)
        splitter.addWidget(self.cand_table)

        self.cand_preview = self._create_preview_panel()
        splitter.addWidget(self.cand_preview)
        splitter.setSizes([840, 360])
        lay.addWidget(splitter, stretch=1)

        act_row = QHBoxLayout()
        b_all = QPushButton("전체 선택")
        b_all.clicked.connect(lambda: self._check_candidates("all"))
        act_row.addWidget(b_all)

        b_high = QPushButton("신뢰도 '높음'만 선택")
        b_high.clicked.connect(lambda: self._check_candidates("high"))
        act_row.addWidget(b_high)

        b_none = QPushButton("전체 해제")
        b_none.clicked.connect(lambda: self._check_candidates("none"))
        act_row.addWidget(b_none)

        act_row.addStretch()

        self.stage_btn = QPushButton(f"📥 선택 악보를 {STAGING_DIR_NAME}으로 가져오기 →")
        self.stage_btn.setObjectName("PrimaryButton")
        self.stage_btn.clicked.connect(self._stage_selected)
        act_row.addWidget(self.stage_btn)
        lay.addLayout(act_row)

        return tab

    def _build_staging_tab(self) -> QWidget:
        tab = QWidget()
        lay = QVBoxLayout(tab)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(10)

        bar = QHBoxLayout()
        self.staging_summary = QLabel("임시 폴더 대기 중")
        bar.addWidget(self.staging_summary)
        bar.addStretch()

        ref_btn = QPushButton("🔄 임시 폴더 새로고침")
        ref_btn.clicked.connect(self._reload_staging_tab)
        bar.addWidget(ref_btn)

        del_btn = QPushButton("선택 파일 임시 폴더에서 삭제")
        del_btn.clicked.connect(self._delete_selected_staged)
        bar.addWidget(del_btn)
        lay.addLayout(bar)

        batch_row = QHBoxLayout()
        batch_row.addWidget(QLabel("체크한 파일 곡 폴더명 일괄 지정:"))
        self.batch_folder_combo = QComboBox()
        self.batch_folder_combo.setEditable(True)
        self.batch_folder_combo.setMinimumWidth(260)
        batch_row.addWidget(self.batch_folder_combo, stretch=1)

        apply_batch_btn = QPushButton("일괄 적용")
        apply_batch_btn.clicked.connect(self._apply_batch_folder_name)
        batch_row.addWidget(apply_batch_btn)
        lay.addLayout(batch_row)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        self.stage_table = QTableWidget(0, 6)
        self.stage_table.setHorizontalHeaderLabels(
            ["선택", "임시 폴더 파일명", "쪽수", "인식 파트", "매칭 상태", "대상 곡 폴더명 (수정 가능)"]
        )
        self.stage_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.stage_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.stage_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.stage_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)
        self.stage_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.stage_table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.stage_table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        self.stage_table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        self.stage_table.setColumnWidth(1, 260)
        self.stage_table.currentCellChanged.connect(self._preview_staging_row)
        splitter.addWidget(self.stage_table)

        self.stage_preview = self._create_preview_panel()
        splitter.addWidget(self.stage_preview)
        splitter.setSizes([840, 360])
        lay.addWidget(splitter, stretch=1)

        act_row = QHBoxLayout()
        s_all = QPushButton("전체 선택")
        s_all.clicked.connect(lambda: self._check_staging(True))
        act_row.addWidget(s_all)

        s_none = QPushButton("전체 해제")
        s_none.clicked.connect(lambda: self._check_staging(False))
        act_row.addWidget(s_none)

        act_row.addStretch()

        self.commit_btn = QPushButton("📁 체크한 악보를 같은 곡 폴더로 모으기")
        self.commit_btn.setObjectName("PrimaryButton")
        self.commit_btn.clicked.connect(self._commit_selected)
        act_row.addWidget(self.commit_btn)
        lay.addLayout(act_row)

        return tab

    def _create_preview_panel(self) -> QFrame:
        panel = QFrame()
        panel.setObjectName("ClassicalCard")
        v = QVBoxLayout(panel)
        v.setContentsMargins(10, 10, 10, 10)
        v.addWidget(QLabel("첫 페이지 미리보기"))

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        lbl = QLabel("목록에서 파일을 선택하면\n첫 페이지 미리보기가 표시됩니다.")
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        scroll.setWidget(lbl)
        v.addWidget(scroll, stretch=1)
        panel.preview_label = lbl
        return panel

    def _add_scan_dir_item(self, path: Path, checked: bool = True) -> None:
        text = str(path)
        for i in range(self.dir_list.count()):
            if self.dir_list.item(i).text().lower() == text.lower():
                self.dir_list.item(i).setCheckState(Qt.CheckState.Checked)
                return
        item = QListWidgetItem(text)
        item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
        item.setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
        self.dir_list.addItem(item)

    def _add_scan_dir(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "스캔할 폴더 추가")
        if folder:
            self._add_scan_dir_item(Path(folder), checked=True)

    def _remove_scan_dir(self) -> None:
        row = self.dir_list.currentRow()
        if row >= 0:
            self.dir_list.takeItem(row)

    def _checked_scan_dirs(self) -> List[Path]:
        dirs: List[Path] = []
        for i in range(self.dir_list.count()):
            item = self.dir_list.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                dirs.append(Path(item.text()))
        return dirs

    def _scan_telegram_only(self) -> None:
        tg = get_telegram_download_dir()
        if tg is None:
            QMessageBox.information(
                self,
                "안내",
                "기본 경로(Downloads\\Telegram Desktop)에서 텔레그램 폴더를 찾지 못했습니다.\n[+ 폴더 추가]로 직접 선택해 주세요.",
            )
            return
        self._add_scan_dir_item(tg, checked=True)
        tg_key = str(tg.resolve()).lower()
        for i in range(self.dir_list.count()):
            item = self.dir_list.item(i)
            is_tg = str(Path(item.text()).resolve()).lower() == tg_key
            item.setCheckState(Qt.CheckState.Checked if is_tg else Qt.CheckState.Unchecked)
        self._start_scan()

    def _start_scan(self) -> None:
        dirs = self._checked_scan_dirs()
        if not dirs:
            QMessageBox.information(self, "안내", "스캔할 폴더를 1개 이상 체크해 주세요.")
            return

        self.cand_table.setRowCount(0)
        self.candidates.clear()
        self.scan_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.scan_progress.setRange(0, 0)
        self.scan_status.setText("PDF 목록 수집 중...")

        self.worker = _ScanWorker(
            dirs,
            self.library_dir,
            include_all_pdfs=self.include_all_chk.isChecked(),
        )
        self.worker.progress.connect(self._on_scan_progress)
        self.worker.finished_scan.connect(self._on_scan_finished)
        self.worker.start()

    def _cancel_scan(self) -> None:
        if self.worker is not None:
            self.worker.cancel()
            self.scan_status.setText("스캔 중단 요청됨...")

    def _on_scan_progress(self, cur: int, tot: int, name: str) -> None:
        if tot > 0:
            self.scan_progress.setRange(0, tot)
            self.scan_progress.setValue(cur)
        self.scan_status.setText(f"검사 중 ({cur}/{tot}): {name}")

    def _on_scan_finished(self, results: List[SheetCandidate]) -> None:
        self.candidates = results
        self.scan_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        self.scan_progress.setRange(0, 1)
        self.scan_progress.setValue(1)
        self.scan_status.setText(f"악보 후보 {len(results)}개 발견")

        self.cand_table.setRowCount(len(results))
        for row, cand in enumerate(results):
            chk = QTableWidgetItem()
            chk.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
            chk.setCheckState(
                Qt.CheckState.Checked if cand.confidence == "높음" else Qt.CheckState.Unchecked
            )
            self.cand_table.setItem(row, 0, chk)
            self.cand_table.setItem(row, 1, QTableWidgetItem(cand.path.name))
            self.cand_table.setItem(row, 2, QTableWidgetItem(f"{cand.confidence} ({cand.score})"))
            self.cand_table.setItem(row, 3, QTableWidgetItem(f"{cand.page_count}쪽"))
            self.cand_table.setItem(row, 4, QTableWidgetItem(cand.detected_part or "-"))
            self.cand_table.setItem(row, 5, QTableWidgetItem(", ".join(cand.reasons)))
            self.cand_table.setItem(row, 6, QTableWidgetItem(str(cand.path.parent)))

    def _check_candidates(self, mode: str) -> None:
        for row, cand in enumerate(self.candidates):
            item = self.cand_table.item(row, 0)
            if item is None:
                continue
            if mode == "all":
                state = Qt.CheckState.Checked
            elif mode == "high":
                state = Qt.CheckState.Checked if cand.confidence == "높음" else Qt.CheckState.Unchecked
            else:
                state = Qt.CheckState.Unchecked
            item.setCheckState(state)

    def _preview_candidate_row(self, row: int, _col: int, _prev_r: int, _prev_c: int) -> None:
        if 0 <= row < len(self.candidates):
            pix = _render_first_page(self.candidates[row].path)
            if pix is not None:
                self.cand_preview.preview_label.setPixmap(pix)
            else:
                self.cand_preview.preview_label.setText("미리보기를 불러올 수 없습니다.")

    def _stage_selected(self) -> None:
        selected_paths: List[Path] = []
        for row, cand in enumerate(self.candidates):
            item = self.cand_table.item(row, 0)
            if item is not None and item.checkState() == Qt.CheckState.Checked:
                selected_paths.append(cand.path)

        if not selected_paths:
            QMessageBox.information(self, "안내", "임시 폴더로 가져올 악보를 1개 이상 체크해 주세요.")
            return

        move_mode = self.radio_move.isChecked()
        staged, skipped, errors = stage_candidates(selected_paths, self.library_dir, move=move_mode)

        lines = [
            f"임시 폴더({STAGING_DIR_NAME})로 {'이동' if move_mode else '복사'} 완료: {len(staged)}건"
        ]
        if skipped:
            lines.append(f"중복 건너뜀: {len(skipped)}건")
        if errors:
            lines.append(f"실패: {len(errors)}건\n" + "\n".join(errors[:5]))

        QMessageBox.information(self, "1차 수집 결과", "\n".join(lines))
        self._reload_staging_tab()
        if staged:
            self.tabs.setCurrentIndex(1)

    def _on_tab_changed(self, idx: int) -> None:
        if idx == 1:
            self._reload_staging_tab()

    def _reload_staging_tab(self) -> None:
        self.staging_items = build_staging_plan(self.library_dir)
        existing_folders = list_existing_song_folders(self.library_dir)
        all_suggestions = sorted(
            set(existing_folders) | {it.suggested_folder for it in self.staging_items},
            key=lambda s: s.lower(),
        )

        self.batch_folder_combo.clear()
        self.batch_folder_combo.addItems(all_suggestions)
        self.batch_folder_combo.setCurrentText("")

        unclassified_cnt = sum(1 for it in self.staging_items if it.needs_review)
        self.staging_summary.setText(
            f"{STAGING_DIR_NAME} 대기 파일: {len(self.staging_items)}개 (확인 필요: {unclassified_cnt}개)   |   기존 라이브러리 곡 폴더: {len(existing_folders)}개"
        )
        self.stage_table.setRowCount(len(self.staging_items))

        for row, item in enumerate(self.staging_items):
            chk = QTableWidgetItem()
            chk.setFlags(Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEnabled)
            chk.setCheckState(
                Qt.CheckState.Unchecked if item.needs_review else Qt.CheckState.Checked
            )
            self.stage_table.setItem(row, 0, chk)
            self.stage_table.setItem(row, 1, QTableWidgetItem(item.path.name))
            self.stage_table.setItem(row, 2, QTableWidgetItem(f"{item.page_count}쪽"))
            self.stage_table.setItem(row, 3, QTableWidgetItem(item.detected_part))
            self.stage_table.setItem(row, 4, QTableWidgetItem(item.match_reason))

            combo = QComboBox()
            combo.setEditable(True)
            combo.addItems(all_suggestions)
            combo.setCurrentText(item.suggested_folder)
            self.stage_table.setCellWidget(row, 5, combo)

    def _preview_staging_row(self, row: int, _col: int, _prev_r: int, _prev_c: int) -> None:
        if 0 <= row < len(self.staging_items):
            pix = _render_first_page(self.staging_items[row].path)
            if pix is not None:
                self.stage_preview.preview_label.setPixmap(pix)
            else:
                self.stage_preview.preview_label.setText("미리보기를 불러올 수 없습니다.")

    def _apply_batch_folder_name(self) -> None:
        target = self.batch_folder_combo.currentText().strip()
        if not target:
            QMessageBox.information(self, "안내", "적용할 곡 폴더명을 입력하거나 선택해 주세요.")
            return
        applied = 0
        for row in range(len(self.staging_items)):
            item = self.stage_table.item(row, 0)
            if item is not None and item.checkState() == Qt.CheckState.Checked:
                combo = self.stage_table.cellWidget(row, 5)
                if isinstance(combo, QComboBox):
                    combo.setCurrentText(target)
                    applied += 1
        if applied == 0:
            QMessageBox.information(self, "안내", "먼저 곡 폴더명을 바꿀 파일들을 체크해 주세요.")

    def _check_staging(self, checked: bool) -> None:
        state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        for row in range(len(self.staging_items)):
            item = self.stage_table.item(row, 0)
            if item is not None:
                item.setCheckState(state)

    def _delete_selected_staged(self) -> None:
        targets: List[Path] = []
        for row, st in enumerate(self.staging_items):
            item = self.stage_table.item(row, 0)
            if item is not None and item.checkState() == Qt.CheckState.Checked:
                targets.append(st.path)
        if not targets:
            QMessageBox.information(self, "안내", "삭제할 임시 파일을 체크해 주세요.")
            return
        ans = QMessageBox.question(
            self,
            "임시 파일 삭제 확인",
            f"체크한 {len(targets)}개 파일을 {STAGING_DIR_NAME} 폴더에서 삭제할까요?",
        )
        if ans != QMessageBox.StandardButton.Yes:
            return
        for p in targets:
            try:
                p.unlink(missing_ok=True)
            except Exception:
                pass
        self._reload_staging_tab()

    def _commit_selected(self) -> None:
        assignments: List[Tuple[Path, str]] = []
        for row, st in enumerate(self.staging_items):
            item = self.stage_table.item(row, 0)
            if item is None or item.checkState() != Qt.CheckState.Checked:
                continue
            combo = self.stage_table.cellWidget(row, 5)
            folder_name = combo.currentText().strip() if isinstance(combo, QComboBox) else st.suggested_folder
            if not folder_name:
                folder_name = st.suggested_folder
            assignments.append((st.path, folder_name))

        if not assignments:
            QMessageBox.information(self, "안내", "곡 폴더로 모을 파일을 1개 이상 체크해 주세요.")
            return

        moved, skipped, errors = commit_staging_plan(self.library_dir, assignments)
        if moved > 0:
            self.library_changed = True

        lines = [f"곡 폴더로 정리 완료: {moved}건"]
        if skipped:
            lines.append(f"중복 건너뜀: {len(skipped)}건")
        if errors:
            lines.append(f"실패: {len(errors)}건\n" + "\n".join(errors[:5]))

        QMessageBox.information(self, "정리 완료", "\n".join(lines))
        self._reload_staging_tab()

    def closeEvent(self, event) -> None:
        if self.worker is not None and self.worker.isRunning():
            self.worker.cancel()
            self.worker.wait(1500)
        super().closeEvent(event)
