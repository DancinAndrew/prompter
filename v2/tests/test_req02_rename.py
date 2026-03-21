"""需求二：rename 指令測試。"""

import subprocess
import sys
from pathlib import Path
from typing import Optional

import pytest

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


class TestRename:
    def test_rename_success_list_get(self, clean: None) -> None:
        run_cmd(["add", "--name", "old", "--body", "body-keep"])
        code, out, err = run_cmd(["rename", "--id", "1", "--name", "new-name"])
        assert code == 0, err
        assert "Renamed" in out and "new-name" in out
        code, out, err = run_cmd(["get", "--id", "1"])
        assert code == 0, err
        assert "name: new-name" in out
        assert "body: body-keep" in out

    def test_created_at_unchanged(self, clean: None) -> None:
        run_cmd(["add", "--name", "a", "--body", "b"])
        code, out, err = run_cmd(["get", "--id", "1"])
        assert code == 0, err
        line = [ln for ln in out.splitlines() if ln.startswith("created_at:")]
        assert len(line) == 1
        created_before = line[0]
        run_cmd(["rename", "--id", "1", "--name", "renamed"])
        code, out, err = run_cmd(["get", "--id", "1"])
        assert code == 0, err
        line2 = [ln for ln in out.splitlines() if ln.startswith("created_at:")]
        assert line2[0] == created_before

    def test_tags_and_unchanged(self, clean: None) -> None:
        run_cmd(["add", "--name", "n", "--body", "b", "--tag", "t1"])
        run_cmd(["rename", "--id", "1", "--name", "nn"])
        code, out, err = run_cmd(["get", "--id", "1"])
        assert code == 0, err
        assert "tags: t1" in out

    def test_id_not_found(self, clean: None) -> None:
        code, out, err = run_cmd(["rename", "--id", "999", "--name", "x"])
        assert code == 1
        assert "ID not found" in err

    def test_empty_name_exit_2(self, clean: None) -> None:
        run_cmd(["add", "--name", "a", "--body", "b"])
        code, out, err = run_cmd(["rename", "--id", "1", "--name", ""])
        assert code == 2
        assert "Error" in err or "name" in err.lower()
