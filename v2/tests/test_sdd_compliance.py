"""
SDD §6 測試案例自動化驗證（v2 對 v1 行為回歸）— 行為特徵（退出碼 + 關鍵字）。

執行：自 repo root `pytest v2/tests/test_sdd_compliance.py -v`
"""

import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List, Optional

import pytest

from formatting import empty_list_message

V2_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = V2_DIR.parent
PROMPTS_JSON = V2_DIR / "prompts.json"
MAIN_PY = V2_DIR / "main.py"


def run_cmd(
    args: list,
    stdin: Optional[str] = None,
    cwd: Optional[Path] = None,
    env: Optional[dict] = None,
) -> tuple:
    cmd = [sys.executable, str(MAIN_PY)] + args
    proc = subprocess.run(
        cmd,
        cwd=str(cwd or REPO_ROOT),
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


def _count_list_entries(stdout: str) -> int:
    return sum(1 for line in stdout.splitlines() if line.strip().startswith("[") and "]" in line)


def _list_heading_names(stdout: str) -> List[str]:
    """自 text 格式 list 擷取每筆第一行 `[id] name`，避免以全文子字串判斷誤傷（見 simulate 測試漏洞）。"""
    pat = re.compile(r"^\[(\d+)\]\s+(.+)$")
    return [pat.match(line.strip()).group(2).strip() for line in stdout.splitlines() if pat.match(line.strip())]


def _is_empty_list_output(stdout: str) -> bool:
    return _count_list_entries(stdout) == 0 or empty_list_message() in stdout


@pytest.fixture
def clean_state() -> None:
    from storage import set_storage_override

    set_storage_override(None)
    reset_data()
    yield


class TestSDDCompliance:
    """§6 測試案例 1–12（v2 須與 v1 一致）。"""

    def test_01_add(self, clean_state: None) -> None:
        code, out, err = run_cmd(["add", "--name", "p1", "--body", "Hello"])
        assert code == 0, f"stderr: {err}"
        assert "Added" in out and "p1" in out

    def test_02_list(self, clean_state: None) -> None:
        run_cmd(["add", "--name", "p1", "--body", "Hello"])
        code, out, err = run_cmd(["list"])
        assert code == 0, f"stderr: {err}"
        assert "[1]" in out and "p1" in out

    def test_03_get(self, clean_state: None) -> None:
        run_cmd(["add", "--name", "p1", "--body", "Hello"])
        code, out, err = run_cmd(["get", "--id", "1"])
        assert code == 0, f"stderr: {err}"
        assert "p1" in out and "Hello" in out

    def test_03b_add_from_file(self, clean_state: None) -> None:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("Prompt from file.\nLine 2.")
            path = Path(f.name)
        try:
            code, out, err = run_cmd(["add", "--name", "from-file", "--file", str(path)])
            assert code == 0, f"stderr: {err}"
            assert "Added" in out and "from-file" in out
            code, out, err = run_cmd(["get", "--id", "1"])
            assert code == 0, f"stderr: {err}"
            assert "Prompt from file" in out and "Line 2" in out
        finally:
            path.unlink(missing_ok=True)

    def test_04_delete(self, clean_state: None) -> None:
        run_cmd(["add", "--name", "p1", "--body", "Hello"])
        code, out, err = run_cmd(["delete", "--id", "1"])
        assert code == 0, f"stderr: {err}"
        assert "Deleted" in out and "p1" in out

    def test_05_get_nonexistent(self, clean_state: None) -> None:
        code, out, err = run_cmd(["get", "--id", "999"])
        assert code == 1, f"Expected exit 1, got {code}"
        assert "ID not found" in err

    def test_06_list_with_tag(self, clean_state: None) -> None:
        name_with_tag, name_without_tag = "a", "no-tag-item"
        run_cmd(["add", "--name", name_with_tag, "--body", "b", "--tag", "t1"])
        run_cmd(["add", "--name", name_without_tag, "--body", "x"])
        code, out, err = run_cmd(["list", "--tag", "t1"])
        assert code == 0, f"stderr: {err}"
        assert _count_list_entries(out) == 1
        assert _list_heading_names(out) == [name_with_tag]

    def test_07_diff(self, clean_state: None) -> None:
        run_cmd(["add", "--name", "x", "--body", "same"])
        run_cmd(["add", "--name", "y", "--body", "same"])
        code, out, err = run_cmd(["diff", "--id1", "1", "--id2", "2"])
        assert code == 0, f"stderr: {err}"
        assert "No differences" in out

    def test_08_diff_different(self, clean_state: None) -> None:
        run_cmd(["add", "--name", "x", "--body", "A"])
        run_cmd(["add", "--name", "y", "--body", "B"])
        code, out, err = run_cmd(["diff", "--id1", "1", "--id2", "2"])
        assert code == 0, f"stderr: {err}"
        assert "No differences" not in out
        assert ("---" in out or "+++" in out) or ("id=1" in out and "id=2" in out)

    def test_09_add_missing_required(self, clean_state: None) -> None:
        code, out, err = run_cmd(["add"])
        assert code == 2, f"Expected exit 2, got {code}. stderr: {err}"
        combined = out + err
        has_error_hint = "Error" in err or "Must provide" in err or "required" in combined.lower()
        has_usage = "Usage" in combined or "Options" in combined or "usage" in combined.lower()
        assert has_error_hint or has_usage, f"Expected error hint or usage in output: {combined!r}"

    def test_10_list_empty(self, clean_state: None) -> None:
        code, out, err = run_cmd(["list"])
        assert code == 0, f"stderr: {err}"
        assert _is_empty_list_output(out)

    def test_11_delete_nonexistent(self, clean_state: None) -> None:
        code, out, err = run_cmd(["delete", "--id", "999"])
        assert code == 1, f"Expected exit 1, got {code}"
        assert "ID not found" in err

    def test_12_list_from_non_repo_root_cwd(self, clean_state: None) -> None:
        import os

        data_path = str(V2_DIR / "prompts.json")
        env = {**os.environ, "PROMPTCTL_DATA_PATH": data_path}
        with tempfile.TemporaryDirectory() as tmp:
            cwd = Path(tmp)
            code, out, err = run_cmd(["list"], cwd=cwd, env=env)
            assert code == 0, f"stderr: {err}"
            assert _is_empty_list_output(out)
            run_cmd(["add", "--name", "cwd-check", "--body", "x"], cwd=REPO_ROOT, env=env)
            code, out, err = run_cmd(["list"], cwd=cwd, env=env)
        assert code == 0, f"stderr: {err}"
        assert "cwd-check" in out


class TestSDDFullSequence:
    def test_full_sequence(self, clean_state: None) -> None:
        code, out, err = run_cmd(["add", "--name", "p1", "--body", "Hello"])
        assert code == 0 and "Added" in out and "p1" in out
        code, out, err = run_cmd(["list"])
        assert code == 0 and "[1]" in out and "p1" in out
        code, out, err = run_cmd(["get", "--id", "1"])
        assert code == 0 and "p1" in out
        run_cmd(["add", "--name", "p2", "--body", "World"])
        code, out, err = run_cmd(["diff", "--id1", "1", "--id2", "2"])
        assert code == 0
        code, out, err = run_cmd(["delete", "--id", "1"])
        assert code == 0 and "Deleted" in out
        code, _, err = run_cmd(["get", "--id", "1"])
        assert code == 1 and "ID not found" in err
