# 🎼 Creatore di Parti

**Symphony Orchestra Part Builder** — 오케스트라 합주 및 연주회를 위한 파트보 PDF 자동 수집·병합 데스크톱 애플리케이션

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![PyQt6](https://img.shields.io/badge/GUI-PyQt6-41CD52?logo=qt&logoColor=white)
![PyMuPDF](https://img.shields.io/badge/PDF-PyMuPDF-D93025)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D4?logo=windows&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow)

---

## 📖 프로젝트 소개

오케스트라 연주회나 정기 합주를 준비할 때, 여러 곡의 폴더에 흩어져 있는 파트별 악보(또는 총보+파트보 합본 PDF)에서 특정 악기 파트만 찾아 하나의 콘티 PDF로 묶는 작업은 많은 수작업이 필요합니다.

**Creatore di Parti**는 악보 라이브러리를 자동 스캔하고 다국어 악기명 매칭 알고리즘을 통해 **원하는 곡과 파트를 선택하면 파트별 단일 PDF로 일괄 생성**해 주는 데스크톱 유틸리티입니다.

---

## ✨ 주요 기능

- **다국어 지능형 파트 매칭 (34개 표준 오케스트라 파트 + 커스텀 파트)**
  - 영어, 이탈리아어, 독일어, 프랑스어, 한국어 및 오케스트라 표준 약어(`Fl 1`, `Ob I`, `Vn 1` 등) 자동 인식
  - 5개 섹션 분류: 총보(Partitura), 목관(Legni), 금관(Ottoni), 타악기·건반·하프(Percussioni), 현악(Archi)
  - 제외 키워드(`exclude_terms`) 기반 오탐 방지 (예: `Piccolo`와 `Flute` 구분)
- **다양한 악보 폴더 구조 자동 인식**
  - 곡별 폴더 내 분리된 파트 PDF
  - 총보와 파트보가 하나로 묶인 합본 PDF(자동 페이지 범위 감지 + 수동 페이지 범위 지정 다이얼로그)
  - 루트 폴더 내 평면(Flat) PDF 구조
- **미리보기 및 순수 악보 병합**
  - 저장 전 파트별 매칭 결과 확인, 페이지 미리보기 및 범위 미세 조정
  - 불필요한 표지/목차 없이 연주에 바로 사용할 수 있는 순수 악보 PDF 일괄 출력 (`deflate` 압축 최적화)
- **클래식 오케스트라 테마 시스템 (25종)**
  - 5개 악기군(오케스트라/현악/목관/금관/타악)별 25가지 클래식 컬러 팔레트 및 배경 테마 지원
- **100% 오프라인 로컬 동작**
  - 외부 네트워크 통신 없이 로컬 PC에서만 안전하게 악보 PDF를 처리

---

## 🖼️ 실행 화면

> 💡 *`docs/screenshots/` 폴더에 메인 화면, 미리보기, 페이지 범위 지정, 테마 설정 스크린샷을 추가하고 아래 주석을 해제하면 포트폴리오 가독성이 크게 높아집니다.*

<!--
| 메인 화면 | 미리보기 및 일괄 저장 |
| :---: | :---: |
| ![Main Window](docs/screenshots/main.png) | ![Preview Dialog](docs/screenshots/preview.png) |
-->

---

## 🛠️ 기술 스택

| 구분 | 기술 |
| --- | --- |
| Language | Python 3.13 |
| Desktop GUI | PyQt6 |
| PDF Engine | PyMuPDF (`pymupdf`) |
| Packaging | PyInstaller (Windows 실행 파일 배포) |

---

## 📂 프로젝트 구조

```text
Creatore di Parti/
├── main.py                  # 애플리케이션 진입점 (PyInstaller frozen 환경 대응)
├── Creatore di Parti.bat    # Windows 빠른 실행 스크립트
├── requirements.txt         # Python 의존성 목록
├── assets/
│   └── backgrounds/         # 섹션별 클래식 배경 이미지 (5종)
├── core/
│   ├── instruments.py       # 34개 오케스트라 파트 정의 및 다국어 매칭 스코어링
│   ├── scanner.py           # 악보 라이브러리 스캔 및 합본 PDF 파트 자동 감지
│   ├── pdf_builder.py       # 파트별 PDF 병합 및 파일명 정규화
│   └── themes.py            # 25종 악기별 클래식 UI 테마 및 QSS 생성기
└── ui/
    ├── main_window.py       # 메인 윈도우 (라이브러리 탐색, 곡/파트 선택)
    ├── preview_dialog.py    # 매칭 결과 미리보기 및 일괄 PDF 저장 다이얼로그
    ├── page_range_dialog.py # 합본 PDF 수동 페이지 범위 지정 다이얼로그
    └── settings_dialog.py   # 악기 테마 설정 다이얼로그
```

---

## 🚀 설치 및 실행 방법

### 1. Windows 실행 파일(.exe)로 바로 실행하기
- GitHub 우측 **[Releases](../../releases)** 페이지에서 `Creatore_di_Parti_배포용_v1.0.zip`을 다운로드 후 압축을 풀어 실행하세요.

### 2. 소스코드로 실행하기

```bash
# 저장소 클론
git clone https://github.com/hstae0809/creatore-di-parti.git
cd creatore-di-parti

# 가상환경 생성 및 활성화 (권장)
python -m venv .venv
.venv\Scripts\activate

# 의존성 설치
pip install -r requirements.txt

# 애플리케이션 실행
python main.py
```

---

## 📄 라이선스

이 프로젝트는 [MIT License](LICENSE)를 따릅니다.
