"""需求三：version 欄位與 update 指令。"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Optional

import pytest

V2_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = V2_DIR.parent
MAIN_PY = V2_DIR / "main.py"
PROMPTS_JSON = V2_DIR / "prompts.json"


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
    if PROMPTS_JSON.exists():
        PROMPTS_JSON.unlink()


@pytest.fixture
def clean() -> None:
    from storage import set_storage_override

    set_storage_override(None)
    reset_data()
    yield


class TestVersioning:
    def test_add_get_version_1(self, clean: None) -> None:
        run_cmd(["add", "--name", "p", "--body", "x"])
        code, out, err = run_cmd(["get", "--id", "1"])
        assert code == 0, err
        assert "version: 1" in out

    def test_update_increments_version(self, clean: None) -> None:
        run_cmd(["add", "--name", "p", "--body", "old"])
        code, out, err = run_cmd(["update", "--id", "1", "--body", "new"])
        assert code == 0, err
        assert "Updated" in out and "version 2" in out
        code, out, err = run_cmd(["get", "--id", "1"])
        assert code == 0, err
        assert "body: new" in out
        assert "version: 2" in out

    def test_two_updates_version_3(self, clean: None) -> None:
        run_cmd(["add", "--name", "p", "--body", "a"])
        run_cmd(["update", "--id", "1", "--body", "b"])
        run_cmd(["update", "--id", "1", "--body", "c"])
        code, out, err = run_cmd(["get", "--id", "1"])
        assert code == 0, err
        assert "version: 3" in out
        assert "body: c" in out

    def test_update_id_not_found(self, clean: None) -> None:
        code, _, err = run_cmd(["update", "--id", "99", "--body", "x"])
        assert code == 1
        assert "ID not found" in err

    def test_old_json_without_version_field(self, clean: None) -> None:
        legacy = [
            {
                "id": 1,
                "name": "legacy",
                "body": "text",
                "tags": [],
                "created_at": "2020-01-01T00:00:00",
            }
        ]
        PROMPTS_JSON.write_text(json.dumps(legacy, ensure_ascii=False), encoding="utf-8")
        code, out, err = run_cmd(["get", "--id", "1"])
        assert code == 0, err
        assert "version: 1" in out

    def test_update_from_file(self, clean: None) -> None:
        run_cmd(["add", "--name", "p", "--body", "old"])
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("from file\n")
            path = Path(f.name)
        try:
            code, out, err = run_cmd(["update", "--id", "1", "--file", str(path)])
            assert code == 0, err
            assert "version 2" in out
            code, out, err = run_cmd(["get", "--id", "1"])
            assert "from file" in out
        finally:
            path.unlink(missing_ok=True)

    def test_list_json_includes_version(self, clean: None) -> None:
        run_cmd(["add", "--name", "n", "--body", "b"])
        code, out, err = run_cmd(["list", "--format", "json"])
        assert code == 0, err
        data = json.loads(out)
        assert len(data) == 1
        assert data[0].get("version") == 1
