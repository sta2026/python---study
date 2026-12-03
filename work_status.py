"""Show the current checkout and its locally cached upstream comparison."""
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parent


def git(*args):
    return subprocess.check_output(["git", "--no-optional-locks", *args], cwd=root)


print("저장소:", git("rev-parse", "--show-toplevel").decode("utf-8").strip(), flush=True)
print("커밋:", git("rev-parse", "--short", "HEAD").decode().strip(), flush=True)
print("브랜치와 변경 파일 (원격 비교는 마지막 동기화 기준)", flush=True)
subprocess.run(
    ["git", "--no-optional-locks", "-c", "core.quotePath=false", "status",
     "--short", "--branch", "--untracked-files=all"],
    cwd=root, check=True,
)
