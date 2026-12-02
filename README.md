# python-study

NumPy 선형 회귀 튜닝 실험의 설치 및 검증 방법입니다.

## 같은 소스로 검증하기

Git과 Python 3.14(64비트)가 설치된 새 Windows 환경에서는 PowerShell에서 다음을 실행한다. 가상환경을 활성화할 필요 없이 해당 Python을 직접 호출한다.

```powershell
git clone https://github.com/sta2026/python---study.git
cd python---study
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip --isolated install --index-url https://pypi.org/simple --only-binary=:all: -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe verify.py
```

VS Code에서는 저장소 폴더를 열고 Python 확장의 **Python: Select Interpreter**에서 같은 Python을 고른 뒤 **Tasks: Run Test Task**에서 **AI 튜닝 검증**을 실행한다.

검사 대상은 [AI.py](Python%20Basics/AI.py)이며, 기대 결과는 [검증 기록](docs/task-handoff.md)에 있습니다.
