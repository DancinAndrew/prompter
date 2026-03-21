"""需求四：diff unified_diff 標頭含 version。"""

import subprocess
import sys
from pathlib import Path
from typing import Optional

import pytest

from formatting import format_diff_fromfile_tofile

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


class TestFormatDiffLabels:
    def test_two_args_backward_compat(self) -> None:
        a, b = format_diff_fromfile_tofile(1, 2)
        assert a == "id=1" and b == "id=2"

    def test_with_version(self) -> None:
        a, b = format_diff_fromfile_tofile(
            1,
            2,
            {"id": 1, "version": 3},
            {"id": 2, "version": 5},
        )
        assert a == "id=1 (v3)" and b == "id=2 (v5)"

    def test_missing_version_key_graceful(self) -> None:
        a, b = format_diff_fromfile_tofile(1, 2, {"id": 1, "name": "x"}, {"id": 2, "version": 2})
        assert a == "id=1" and b == "id=2 (v2)"

    def test_bad_version_graceful(self) -> None:
        a, b = format_diff_fromfile_tofile(
            1,
            2,
            {"id": 1, "version": "oops"},
            {"id": 2, "version": None},
        )
        assert a == "id=1" and b == "id=2"


class TestDiffCliIntegration:
    def test_diff_shows_version_in_headers(self, clean: None) -> None:
        run_cmd(["add", "--name", "a", "--body", "AAA"])
        run_cmd(["add", "--name", "b", "--body", "BBB"])
        code, out, err = run_cmd(["diff", "--id1", "1", "--id2", "2"])
        assert code == 0, err
        assert "id=1 (v1)" in out and "id=2 (v1)" in out
        assert "---" in out or "+++" in out

    def test_diff_different_versions_after_update(self, clean: None) -> None:
        run_cmd(["add", "--name", "a", "--body", "X"])
        run_cmd(["add", "--name", "b", "--body", "Y"])
        run_cmd(["update", "--id", "1", "--body", "Z"])
        code, out, err = run_cmd(["diff", "--id1", "1", "--id2", "2"])
        assert code == 0, err
        assert "id=1 (v2)" in out
        assert "id=2 (v1)" in out
