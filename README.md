# python-study

[![실험 재현 검증](https://github.com/sta2026/python-sketchbook/actions/workflows/verify-experiment.yml/badge.svg?branch=main)](https://github.com/sta2026/python-sketchbook/actions/workflows/verify-experiment.yml) [![사이트 배포](https://github.com/sta2026/python-sketchbook/actions/workflows/pages/pages-build-deployment/badge.svg?branch=gh-pages)](https://github.com/sta2026/python-sketchbook/actions/workflows/pages/pages-build-deployment)

NumPy 선형 회귀 튜닝 실험의 설치 및 검증 방법입니다. 첫 배지는 실험 재현 검증, 두 번째 배지는 [작업 노트](https://sta2026.github.io/python-sketchbook/notebook/)의 GitHub Pages 배포 상태입니다.

## 같은 소스로 검증하기

Git과 Python 3.14(64비트)가 설치된 새 Windows 환경에서는 PowerShell에서 다음을 실행한다. 가상환경을 활성화할 필요 없이 해당 Python을 직접 호출한다.

```powershell
git clone https://github.com/sta2026/python-sketchbook.git
cd python-sketchbook
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip --isolated install --index-url https://pypi.org/simple --only-binary=:all: -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe verify.py
```

VS Code에서는 저장소 폴더를 열고 Python 확장의 **Python: Select Interpreter**에서 같은 Python을 고른 뒤 **Tasks: Run Test Task**에서 **AI 튜닝 검증**을 실행한다.

검사 대상은 [AI.py](Python%20Basics/AI.py)이며, 기대 결과는 [검증 기록](docs/task-handoff.md)에 있습니다.

## 작업 상태 보기

PowerShell에서 저장소 루트의 `py work_status.py`를 실행하거나 VS Code의 **Tasks: Run Task → 작업 상태 보기**를 선택한다. 저장소 경로, 커밋, 브랜치와 변경 파일을 로컬에서 표시한다. 원격 브랜치와의 비교는 마지막 동기화 기준이다.

## Languages

![Python 100% language bar](docs/languages.svg)

[Python 100%](https://api.github.com/repos/sta2026/python-sketchbook/languages) · GitHub 집계 (2026.12.06 기준)

---

## 🛠 사용 언어
- ![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
