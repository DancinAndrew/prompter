"""
SDD §6 測試案例自動化驗證 — 行為特徵（退出碼 + 關鍵字），避免寫死絕對字串。

執行：建議自 repo root 執行 `bash v1/tests/run_tests.sh` 或 `pytest v1/tests/test_sdd_compliance.py -v`。
（若 cwd 非 repo root，conftest 只會警告，測試仍會使用絕對路徑確保可重現。）
"""

import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import List, Optional

import pytest

from formatting import empty_list_message

# 需在 import main/storage 前注入，故 conftest 已確保 cwd=REPO_ROOT
V1_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = V1_DIR.parent
PROMPTS_JSON = V1_DIR / "prompts.json"
MAIN_PY = V1_DIR / "main.py"


def run_cmd(
    args: list,
    stdin: Optional[str] = None,
    cwd: Optional[Path] = None,
    env: Optional[dict] = None,
) -> tuple:
    """執行 CLI，回傳 (exit_code, stdout, stderr)。cwd 預設 REPO_ROOT；env 未指定時繼承 os.environ。"""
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
    """清空 prompts.json，使測試在乾淨狀態下執行。"""
    if PROMPTS_JSON.exists():
        PROMPTS_JSON.unlink()


def _count_list_entries(stdout: str) -> int:
    """list 輸出的條數：每筆為一行 '[id] name'。"""
    return sum(1 for line in stdout.splitlines() if line.strip().startswith("[") and "]" in line)


def _list_heading_names(stdout: str) -> List[str]:
    """自 text 格式 list 擷取每筆第一行 `[id] name`（與 v2 測試一致，避免全文子字串誤判）。"""
    pat = re.compile(r"^\[(\d+)\]\s+(.+)$")
    return [pat.match(line.strip()).group(2).strip() for line in stdout.splitlines() if pat.match(line.strip())]


def _is_empty_list_output(stdout: str) -> bool:
    """與 sdd_v1.md §6 #9：結構化條數=0 或含 empty_list_message() 全文。"""
    return _count_list_entries(stdout) == 0 or empty_list_message() in stdout


@pytest.fixture
def clean_state() -> None:
    """每個測試前清空資料並清除 storage 注入。"""
    from storage import set_storage_override
    set_storage_override(None)
    reset_data()
    yield


class TestSDDCompliance:
    """§6 測試案例 1–12：行為特徵驗證。表 #1–#10↔test_01–test_10，#10↔test_11，#11↔test_12。"""

    def test_01_add(self, clean_state: None) -> None:
        """§6.1：add 後 stdout 含 Added 與名稱。"""
        code, out, err = run_cmd(["add", "--name", "p1", "--body", "Hello"])
        assert code == 0, f"stderr: {err}"
        assert "Added" in out and "p1" in out

    def test_02_list(self, clean_state: None) -> None:
        """§6.2：add 後 list 輸出含結構化特徵 [id] 與 name（最低契約）。"""
        run_cmd(["add", "--name", "p1", "--body", "Hello"])
        code, out, err = run_cmd(["list"])
        assert code == 0, f"stderr: {err}"
        assert "[1]" in out and "p1" in out

    def test_03_get(self, clean_state: None) -> None:
        """§6.3：get --id 1 含 name 與 body。"""
        run_cmd(["add", "--name", "p1", "--body", "Hello"])
        code, out, err = run_cmd(["get", "--id", "1"])
        assert code == 0, f"stderr: {err}"
        assert "p1" in out and "Hello" in out

    def test_03b_add_from_file(self, clean_state: None) -> None:
        """add --file：從檔案讀取 body，儲存後 get 可取得相同內容。"""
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
        """§6.4：delete 輸出 Deleted 與名稱。"""
        run_cmd(["add", "--name", "p1", "--body", "Hello"])
        code, out, err = run_cmd(["delete", "--id", "1"])
        assert code == 0, f"stderr: {err}"
        assert "Deleted" in out and "p1" in out

    def test_05_get_nonexistent(self, clean_state: None) -> None:
        """§6.5：get 不存在的 id → exit 1，stderr 含 ID not found。"""
        code, out, err = run_cmd(["get", "--id", "999"])
        assert code == 1, f"Expected exit 1, got {code}"
        assert "ID not found" in err

    def test_06_list_with_tag(self, clean_state: None) -> None:
        """§6.6：list --tag 僅列出含該 tag 的項目；筆數=1 且含該筆 name，不含無 tag 之名稱（不綁 body）。"""
        name_with_tag, name_without_tag = "a", "no-tag-item"
        run_cmd(["add", "--name", name_with_tag, "--body", "b", "--tag", "t1"])
        run_cmd(["add", "--name", name_without_tag, "--body", "x"])
        code, out, err = run_cmd(["list", "--tag", "t1"])
        assert code == 0, f"stderr: {err}"
        assert _count_list_entries(out) == 1
        assert _list_heading_names(out) == [name_with_tag]

    def test_07_diff(self, clean_state: None) -> None:
        """§6.7：兩筆 body 相同則 No differences；不同則有 diff 輸出。"""
        run_cmd(["add", "--name", "x", "--body", "same"])
        run_cmd(["add", "--name", "y", "--body", "same"])
        code, out, err = run_cmd(["diff", "--id1", "1", "--id2", "2"])
        assert code == 0, f"stderr: {err}"
        assert "No differences" in out

    def test_08_diff_different(self, clean_state: None) -> None:
        """§6.7b：兩筆 body 不同時輸出 unified diff 特徵。"""
        run_cmd(["add", "--name", "x", "--body", "A"])
        run_cmd(["add", "--name", "y", "--body", "B"])
        code, out, err = run_cmd(["diff", "--id1", "1", "--id2", "2"])
        assert code == 0, f"stderr: {err}"
        assert "No differences" not in out
        assert ("---" in out or "+++" in out) or ("id=1" in out and "id=2" in out)

    def test_09_add_missing_required(self, clean_state: None) -> None:
        """§6.8：add 缺 --name/--body → exit 2；(stderr 含 Error/Must provide/required) 或 (合併含 Usage/Options/usage)，二擇一即通過。"""
        code, out, err = run_cmd(["add"])
        assert code == 2, f"Expected exit 2, got {code}. stderr: {err}"
        combined = out + err
        has_error_hint = "Error" in err or "Must provide" in err or "required" in combined.lower()
        has_usage = "Usage" in combined or "Options" in combined or "usage" in combined.lower()
        assert has_error_hint or has_usage, f"Expected error hint or usage in output: {combined!r}"

    def test_10_list_empty(self, clean_state: None) -> None:
        """§6.9：無資料時 list exit 0；筆數=0 或 stdout 含 empty_list_message()（與 formatting 單一來源）。"""
        code, out, err = run_cmd(["list"])
        assert code == 0, f"stderr: {err}"
        assert _is_empty_list_output(out)

    def test_11_delete_nonexistent(self, clean_state: None) -> None:
        """§6.10：delete 不存在的 id → exit 1。"""
        code, out, err = run_cmd(["delete", "--id", "999"])
        assert code == 1, f"Expected exit 1, got {code}"
        assert "ID not found" in err

    def test_12_list_from_non_repo_root_cwd(self, clean_state: None) -> None:
        """§6.11：CLI 讀寫皆用絕對路徑；顯式設定 PROMPTCTL_DATA_PATH 確保 add/list 同一檔，cwd= 非 repo root 時 list 仍見該筆。"""
        import os
        data_path = str(V1_DIR / "prompts.json")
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
    """§6 完整流程整合。"""

    def test_full_sequence(self, clean_state: None) -> None:
        """add → list → get → diff → delete，再 get 不存在。"""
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
