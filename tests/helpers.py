"""Shared test helpers."""

import subprocess
import sys
from pathlib import Path
from typing import Optional

PROJ_DIR = Path(__file__).resolve().parent.parent
MAIN_PY = PROJ_DIR / "main.py"
PROMPTS_JSON = PROJ_DIR / "prompts.json"


def run_cmd(
    args: list,
    stdin: Optional[str] = None,
    cwd: Optional[Path] = None,
    env: Optional[dict] = None,
) -> tuple:
    cmd = [sys.executable, str(MAIN_PY)] + args
    proc = subprocess.run(
        cmd,
        cwd=str(cwd or PROJ_DIR),
        capture_output=True,
        text=True,
        encoding="utf-8",
        input=stdin,
        env=env,
    )
    return proc.returncode, proc.stdout, proc.stderr


def reset_data() -> None:
    if PROMPTS_JSON.exists():
        PROMPTS_JSON.unlink()
