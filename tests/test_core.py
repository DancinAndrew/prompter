"""Core CLI tests: add, list, get, delete, diff, export."""

import re
import tempfile
from pathlib import Path
from typing import List

import pytest

from formatting import empty_list_message
from tests.helpers import PROJ_DIR, run_cmd, reset_data


def _count_list_entries(stdout: str) -> int:
    return sum(1 for line in stdout.splitlines() if line.strip().startswith("[") and "]" in line)


def _list_heading_names(stdout: str) -> List[str]:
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


class TestCore:
    def test_add(self, clean_state) -> None:
        code, out, err = run_cmd(["add", "--name", "p1", "--body", "Hello"])
        assert code == 0, f"stderr: {err}"
        assert "Added" in out and "p1" in out

    def test_list(self, clean_state) -> None:
        run_cmd(["add", "--name", "p1", "--body", "Hello"])
        code, out, err = run_cmd(["list"])
        assert code == 0, f"stderr: {err}"
        assert "[1]" in out and "p1" in out

    def test_get(self, clean_state) -> None:
        run_cmd(["add", "--name", "p1", "--body", "Hello"])
        code, out, err = run_cmd(["get", "--id", "1"])
        assert code == 0, f"stderr: {err}"
        assert "p1" in out and "Hello" in out

    def test_add_from_file(self, clean_state) -> None:
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("Prompt from file.\nLine 2.")
            path = Path(f.name)
        try:
            code, out, err = run_cmd(["add", "--name", "from-file", "--file", str(path)])
            assert code == 0, f"stderr: {err}"
            assert "Added" in out and "from-file" in out
            code, out, err = run_cmd(["get", "--id", "1"])
            assert code == 0
            assert "Prompt from file" in out and "Line 2" in out
        finally:
            path.unlink(missing_ok=True)

    def test_delete(self, clean_state) -> None:
        run_cmd(["add", "--name", "p1", "--body", "Hello"])
        code, out, err = run_cmd(["delete", "--id", "1"])
        assert code == 0, f"stderr: {err}"
        assert "Deleted" in out and "p1" in out

    def test_get_nonexistent(self, clean_state) -> None:
        code, out, err = run_cmd(["get", "--id", "999"])
        assert code == 1
        assert "ID not found" in err

    def test_list_with_tag(self, clean_state) -> None:
        run_cmd(["add", "--name", "a", "--body", "b", "--tag", "t1"])
        run_cmd(["add", "--name", "no-tag-item", "--body", "x"])
        code, out, err = run_cmd(["list", "--tag", "t1"])
        assert code == 0
        assert _count_list_entries(out) == 1
        assert _list_heading_names(out) == ["a"]

    def test_diff_same(self, clean_state) -> None:
        run_cmd(["add", "--name", "x", "--body", "same"])
        run_cmd(["add", "--name", "y", "--body", "same"])
        code, out, err = run_cmd(["diff", "--id1", "1", "--id2", "2"])
        assert code == 0
        assert "No differences" in out

    def test_diff_different(self, clean_state) -> None:
        run_cmd(["add", "--name", "x", "--body", "A"])
        run_cmd(["add", "--name", "y", "--body", "B"])
        code, out, err = run_cmd(["diff", "--id1", "1", "--id2", "2"])
        assert code == 0
        assert "No differences" not in out

    def test_add_missing_required(self, clean_state) -> None:
        code, out, err = run_cmd(["add"])
        assert code == 2
        combined = out + err
        assert "Error" in err or "required" in combined.lower() or "Usage" in combined

    def test_list_empty(self, clean_state) -> None:
        code, out, err = run_cmd(["list"])
        assert code == 0
        assert _is_empty_list_output(out)

    def test_delete_nonexistent(self, clean_state) -> None:
        code, out, err = run_cmd(["delete", "--id", "999"])
        assert code == 1
        assert "ID not found" in err

    def test_list_from_different_cwd(self, clean_state) -> None:
        import os
        data_path = str(PROJ_DIR / "prompts.json")
        env = {**os.environ, "PROMPTCTL_DATA_PATH": data_path}
        with tempfile.TemporaryDirectory() as tmp:
            cwd = Path(tmp)
            code, out, err = run_cmd(["list"], cwd=cwd, env=env)
            assert code == 0
            assert _is_empty_list_output(out)
            run_cmd(["add", "--name", "cwd-check", "--body", "x"], cwd=PROJ_DIR, env=env)
            code, out, err = run_cmd(["list"], cwd=cwd, env=env)
        assert code == 0
        assert "cwd-check" in out

    def test_full_sequence(self, clean_state) -> None:
        code, out, err = run_cmd(["add", "--name", "p1", "--body", "Hello"])
        assert code == 0 and "Added" in out
        code, out, err = run_cmd(["list"])
        assert code == 0 and "[1]" in out
        code, out, err = run_cmd(["get", "--id", "1"])
        assert code == 0 and "p1" in out
        run_cmd(["add", "--name", "p2", "--body", "World"])
        code, out, err = run_cmd(["diff", "--id1", "1", "--id2", "2"])
        assert code == 0
        code, out, err = run_cmd(["delete", "--id", "1"])
        assert code == 0 and "Deleted" in out
        code, _, err = run_cmd(["get", "--id", "1"])
        assert code == 1 and "ID not found" in err
