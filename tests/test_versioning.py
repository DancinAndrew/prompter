"""Tests for version field and update command."""

import json
import tempfile
from pathlib import Path

import pytest

from tests.helpers import PROMPTS_JSON, run_cmd, reset_data


@pytest.fixture
def clean() -> None:
    from storage import set_storage_override
    set_storage_override(None)
    reset_data()
    yield


class TestVersioning:
    def test_add_version_1(self, clean) -> None:
        run_cmd(["add", "--name", "p", "--body", "x"])
        code, out, _ = run_cmd(["get", "--id", "1"])
        assert code == 0
        assert "version: 1" in out

    def test_update_increments(self, clean) -> None:
        run_cmd(["add", "--name", "p", "--body", "old"])
        code, out, _ = run_cmd(["update", "--id", "1", "--body", "new"])
        assert code == 0
        assert "version 2" in out
        code, out, _ = run_cmd(["get", "--id", "1"])
        assert "body: new" in out and "version: 2" in out

    def test_two_updates(self, clean) -> None:
        run_cmd(["add", "--name", "p", "--body", "a"])
        run_cmd(["update", "--id", "1", "--body", "b"])
        run_cmd(["update", "--id", "1", "--body", "c"])
        code, out, _ = run_cmd(["get", "--id", "1"])
        assert "version: 3" in out and "body: c" in out

    def test_update_not_found(self, clean) -> None:
        code, _, err = run_cmd(["update", "--id", "99", "--body", "x"])
        assert code == 1
        assert "ID not found" in err

    def test_legacy_json_without_version(self, clean) -> None:
        legacy = [{"id": 1, "name": "legacy", "body": "text", "tags": [], "created_at": "2020-01-01T00:00:00"}]
        PROMPTS_JSON.write_text(json.dumps(legacy, ensure_ascii=False), encoding="utf-8")
        code, out, _ = run_cmd(["get", "--id", "1"])
        assert code == 0
        assert "version: 1" in out

    def test_update_from_file(self, clean) -> None:
        run_cmd(["add", "--name", "p", "--body", "old"])
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("from file\n")
            path = Path(f.name)
        try:
            code, out, _ = run_cmd(["update", "--id", "1", "--file", str(path)])
            assert code == 0 and "version 2" in out
            code, out, _ = run_cmd(["get", "--id", "1"])
            assert "from file" in out
        finally:
            path.unlink(missing_ok=True)

    def test_list_json_includes_version(self, clean) -> None:
        run_cmd(["add", "--name", "n", "--body", "b"])
        code, out, _ = run_cmd(["list", "--format", "json"])
        assert code == 0
        data = json.loads(out)
        assert data[0].get("version") == 1
