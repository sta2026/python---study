"""Run the tuning exercise on an isolated copy and print handoff evidence."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "Python Basics" / "AI.py"


def verify():
    with TemporaryDirectory() as directory:
        copy = Path(shutil.copy2(SOURCE, directory))
        digest = hashlib.sha256(copy.read_bytes()).hexdigest()
        run = subprocess.run(
            [sys.executable, "-X", "utf8", str(copy)],
            cwd=directory, input="6\n5\n", capture_output=True,
            encoding="utf8", timeout=45,
        )
        if run.returncode:
            raise SystemExit(run.stderr or run.stdout or run.returncode)
        rows = re.findall(r"^\s*(0\.\d+)\s*\|\s*(\d+)\s*\|\s*([\d.]+)$", run.stdout, re.M)
        summary = re.search(r"^\[튜닝\].*RMSE ([\d.]+)$", run.stdout, re.M)
        final = re.search(r"^\[최종 평가\].*RMSE ([\d.]+)$", run.stdout, re.M)
        if len(rows) != 9 or not summary or not final or "[Shutdown]" not in run.stdout:
            raise RuntimeError("Incomplete tuning run")
        if copy.with_name("AI.model.json").exists():
            raise RuntimeError("Tuning unexpectedly wrote a model")
        settings = json.loads(copy.with_name("AI.tuning.json").read_text(encoding="utf8"))
        best = min(float(error) for _, _, error in rows)
        selected = [(float(rate), int(epochs)) for rate, epochs, error in rows if float(error) == best]
        if (settings["lr"], settings["epochs"]) not in selected or float(summary[1]) != best:
            raise RuntimeError("Saved settings disagree with validation scores")
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
        print(f"HEAD {commit}\nAI.py SHA-256 {digest}")
        print(f"candidates={len(rows)} lr={settings['lr']} epochs={settings['epochs']}")
        print(f"validation RMSE={summary[1]} final RMSE={final[1]}")


if __name__ == "__main__":
    verify()
