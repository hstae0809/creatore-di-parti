<div align="center">

# 🎼 Creatore di Parti

**Symphony Orchestra Part Builder**  
오케스트라 파트별·합본 PDF를 자동 인식해 연주 순서대로 일괄 병합하는 데스크톱 앱

![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white)
![PyQt6](https://img.shields.io/badge/PyQt6-GUI-41CD52?style=flat-square&logo=qt&logoColor=white)
![PyMuPDF](https://img.shields.io/badge/PyMuPDF-PDF_Engine-D93025?style=flat-square)
![Windows](https://img.shields.io/badge/Platform-Windows-0078D4?style=flat-square&logo=windows&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-D4AF37?style=flat-square)

<br/>

<img src="docs/screenshots/main_symphony.png" alt="Creatore di Parti Main UI" width="900"/>

</div>

---

## ✨ Highlights

| 영역 | 핵심 구현 |
| :--- | :--- |
| **다국어 파트 매칭** | 34개 표준 파트 · 5개 언어(영/이/독/불/한) · 약어 스코어링 및 제외어 오탐 방지 |
| **합본 PDF 분리** | 총보+파트 합본 PDF 자동 페이지 범위 감지 + 수동 범위 지정 다이얼로그 |
| **사전 검증 & 병합** | 파트별 곡 순서·페이지 실시간 미리보기 후 순수 악보 PDF 일괄 출력 (`deflate`) |
| **클래식 테마 25종** | 5개 악기군(현악/목관/금관/타악/지휘)별 동적 QSS 팔레트 및 배경 테마 |
| **100% 로컬 처리** | 외부 전송 없는 오프라인 실행 · Windows Standalone(`.exe`) 패키징 |

---

## 🖼️ UI Showcase

| 생성 전 곡 순서 검증 & 악보 미리보기 | 악기별 클래식 테마 설정 (25종) |
| :---: | :---: |
| <img src="docs/screenshots/preview_dialog.png" alt="Preview Dialog" width="440"/> | <img src="docs/screenshots/theme_settings.png" alt="Theme Settings" width="440"/> |

<details>
<summary><b>🎺 테마 적용 예시 — French Horn (Hunter Green & Gold Brass)</b></summary>
<br/>
<img src="docs/screenshots/main_horn_theme.png" alt="French Horn Theme" width="880"/>
</details>

---

## 🏗️ Architecture

```text
Creatore di Parti/
├── main.py                  # Entry point (PyInstaller frozen 지원)
├── core/
│   ├── instruments.py       # 34개 오케스트라 파트 정의 · 다국어 매칭 엔진
│   ├── scanner.py           # 라이브러리 스캔 · 합본 PDF 파트 자동 감지
│   ├── pdf_builder.py       # 파트별 PDF 일괄 병합 · 파일명 정규화
│   └── themes.py            # 25종 악기 테마 팔레트 · 동적 QSS 생성
└── ui/
    ├── main_window.py       # 3단 클래식 메인 작업 화면
    ├── preview_dialog.py    # 파트별 곡 순서 검증 · 악보 미리보기 · 일괄 저장
    ├── page_range_dialog.py # 합본 PDF 수동 페이지 범위 지정
    └── settings_dialog.py   # 악기별 테마 실시간 미리보기 및 적용
```

---

## 🚀 Quick Start

```bash
git clone https://github.com/hstae0809/creatore-di-parti.git
cd creatore-di-parti
pip install -r requirements.txt
python main.py
```

- **Windows 실행 파일**: [Releases](../../releases)에서 다운로드 후 압축 해제 실행
- **보안 정책**: [SECURITY.md](SECURITY.md) · **라이선스**: [MIT](LICENSE)
