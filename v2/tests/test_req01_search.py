"""需求一：list --search 行為測試。"""

import subprocess
import sys
from pathlib import Path
from typing import Optional

import pytest

from formatting import empty_list_message

V2_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = V2_DIR.parent
MAIN_PY = V2_DIR / "main.py"


def run_cmd(args: list, env: Optional[dict] = None) -> tuple:
    cmd = [sys.executable, str(MAIN_PY)] + args
    proc = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )
    return proc.returncode, proc.stdout, proc.stderr


def reset_data() -> None:
    p = V2_DIR / "prompts.json"
    if p.exists():
        p.unlink()


@pytest.fixture
def clean() -> None:
    from storage import set_storage_override

    set_storage_override(None)
    reset_data()
    yield


def _count_entries(stdout: str) -> int:
    return sum(1 for line in stdout.splitlines() if line.strip().startswith("[") and "]" in line)


class TestListSearch:
    def test_search_name_and_body_case_insensitive(self, clean: None) -> None:
        run_cmd(["add", "--name", "AlphaPrompt", "--body", "no match here"])
        run_cmd(["add", "--name", "other", "--body", "contains BETA text"])
        code, out, err = run_cmd(["list", "--search", "alpha"])
        assert code == 0, err
        assert "AlphaPrompt" in out
        assert "other" not in out
        code, out, err = run_cmd(["list", "--search", "beta"])
        assert code == 0, err
        assert "other" in out

    def test_search_and_tag_and(self, clean: None) -> None:
        run_cmd(["add", "--name", "n1", "--body", "x", "--tag", "t1"])
        run_cmd(["add", "--name", "n2", "--body", "needle", "--tag", "t2"])
        run_cmd(["add", "--name", "n3", "--body", "needle", "--tag", "t1"])
        code, out, err = run_cmd(["list", "--tag", "t1", "--search", "needle"])
        assert code == 0, err
        assert _count_entries(out) == 1
        assert "n3" in out
        assert "n1" not in out
        assert "n2" not in out

    def test_search_no_match_empty_message(self, clean: None) -> None:
        run_cmd(["add", "--name", "only", "--body", "x"])
        code, out, err = run_cmd(["list", "--search", "zzznope"])
        assert code == 0, err
        assert empty_list_message() in out or _count_entries(out) == 0

    def test_search_with_limit_reverse_format_json(self, clean: None) -> None:
        run_cmd(["add", "--name", "a1", "--body", "kw"])
        run_cmd(["add", "--name", "a2", "--body", "kw"])
        code, out, err = run_cmd(["list", "--search", "kw", "--reverse", "--limit", "1", "--format", "json"])
        assert code == 0, err
        assert '"id"' in out and "a2" in out
        assert "a1" not in out

    def test_help_lists_search(self, clean: None) -> None:
        code, out, err = run_cmd(["list", "--help"])
        assert code == 0, err
        assert "--search" in out
