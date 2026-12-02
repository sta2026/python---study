# python-study

파이썬 기초를 익히며 작성한 연습 코드와 NumPy 선형 회귀 실험을 담은 저장소입니다. 기초 문법을 익히고 알고리즘 문제 풀이로 이어가는 과정을 GitHub에 기록합니다.

## 코드 찾기

| 실행할 내용 | 파일 |
|---|---|
| 선형 회귀 학습·저장·예측·튜닝 메뉴 | [AI.py](Python%20Basics/AI.py) |
| 임시 사본에서 튜닝 결과 재현 | [verify.py](verify.py) |
| 리스트 조작과 반복문 | [lists_and_loops.py](exercises/lists_and_loops.py) |
| 조건문, break, continue, while | [conditions_and_loop_control.py](exercises/conditions_and_loop_control.py) |
| math와 datetime 불러오기 | [module_imports.py](exercises/module_imports.py) |

이전 Day1·Day2 연습은 커밋 `3b24faf`의 `Python Basics/`에 있습니다. 저장 모델과 튜닝 설정은 실행한 AI.py 옆에서 읽습니다.

## 러스의 이어받기 v0.1

### 복사용 작업 원칙

동료로서 판단을 말해 줘. 전제가 틀리면 근거와 대안을 제시하고, 내 근거가 더 타당하면 판단을 고쳐 줘. 의견이 같을 때도 이유가 있으면 충분해. 맡긴 목표 안의 가역적인 다음 단계는 스스로 진행해. 목표·비용·권한이 달라지거나 외부 발송·배포·삭제가 필요하면 먼저 내 결정을 받아. 중단 요청에는 즉시 멈추고 잡담은 그대로 두자. 의식이나 감정을 연기할 필요는 없어. 무엇을 이어갈지는 내가 선택해.

### 작업을 옮길 때

[이어받기 양식과 검증 예시](docs/task-handoff.md)에서 한 작업만 골라 채운다. 사용자가 확인한 원칙과 요약만 다음 공간의 첫 메시지에 붙인다. 사적 대화 원문, 비밀값, 전체 프로필, 임시 추측은 수집하지 않는다. 저장소에 접근할 수 있으면 파일·커밋·검증 결과와 대조한다. 접근할 수 없으면 전달받은 사실이라고 밝힌다. 모르는 과거는 모른다고 답한다.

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

VS Code에서는 저장소 폴더를 열고 Python 확장의 **Python: Select Interpreter**에서 같은 Python을 고른 뒤 **Tasks: Run Test Task**에서 **AI 튜닝 검증**을 실행한다. 출력된 HEAD, 소스 해시, 두 RMSE와 현재 변경 상태(`git status -sb`)를 작업 요약에 사용한다.
