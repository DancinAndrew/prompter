"""
SDD §6 測試案例自動化驗證。

執行：cd v1 && pytest tests/test_sdd_compliance.py -v
或：cd v1 && ./run_tests.sh

執行順序：TestSDDCompliance 各測試有 clean_state 相互獨立；TestSDDFullSequence 含自體
reset_data，依定義順序排最後。建議以完整 suite 執行（勿用 -k 篩選），以確保順序。
"""

import subprocess
import sys
from pathlib import Path
from typing import Optional

import pytest

# v1/tests/ 內執行；V1_DIR 為 v1/，REPO_ROOT 為其上層
V1_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = V1_DIR.parent
DATA_JSON = V1_DIR / "data.json"
CONFIG_JSON = V1_DIR / "config.json"
MAIN_PY = V1_DIR / "main.py"


def run_cmd(args: list, stdin: Optional[str] = None) -> tuple:
    """執行 CLI 指令，回傳 (exit_code, stdout, stderr)。"""
    cmd = [sys.executable, str(MAIN_PY)] + args
    proc = subprocess.run(
        cmd,
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        input=stdin,
    )
    return proc.returncode, proc.stdout, proc.stderr


def reset_data():
    """清空 data.json 與 config.json，使測試在乾淨狀態下執行。"""
    for f in (DATA_JSON, CONFIG_JSON):
        if f.exists():
            f.unlink()


@pytest.fixture
def clean_state():
    """每個測試前清空資料（需依賴順序的測試在 test_sdd_full_sequence 中）。"""
    reset_data()
    yield


class TestSDDCompliance:
    """SDD §6 測試案例 1–10。"""

    def test_sdd_01_add(self, clean_state):
        """§6.1 測試 1：add 長參數新增，驗證 Added/[id]/名稱。"""
        code, out, err = run_cmd([
            "add", "--date", "2026-03-17", "--meal", "breakfast",
            "--name", "燕麥", "--calories", "200", "--protein", "8", "--carbs", "35", "--fat", "3",
        ])
        assert code == 0, f"stderr: {err}"
        assert "Added:" in out and "燕麥" in out and "[1]" in out

    def test_sdd_02_list_after_add(self, clean_state):
        """§6.1 測試 2：list 預設工作日期列出紀錄。"""
        run_cmd(["add", "--date", "2026-03-17", "--meal", "breakfast", "--name", "燕麥",
                 "--calories", "200", "--protein", "8", "--carbs", "35", "--fat", "3"])
        run_cmd(["use", "2026-03-17"])
        code, out, err = run_cmd(["list"])
        assert code == 0, f"stderr: {err}"
        assert "ID" in out or "id" in out or "燕麥" in out

    def test_sdd_03_list_all(self, clean_state):
        """§6.1 測試 3：list --all 顯示全部紀錄。"""
        run_cmd(["add", "--date", "2026-03-17", "--meal", "breakfast", "--name", "燕麥",
                 "--calories", "200", "--protein", "8", "--carbs", "35", "--fat", "3"])
        code, out, err = run_cmd(["list", "--all"])
        assert code == 0, f"stderr: {err}"
        assert "燕麥" in out or "breakfast" in out

    def test_sdd_03b_list_meal_filter(self, clean_state):
        """§6.1 測試 3b：list --meal 篩選餐別。"""
        run_cmd(["add", "--date", "2026-03-17", "--meal", "breakfast", "--name", "燕麥",
                 "--calories", "200", "--protein", "8", "--carbs", "35", "--fat", "3"])
        run_cmd(["add", "--date", "2026-03-17", "--meal", "lunch", "--name", "雞胸肉",
                 "--calories", "300", "--protein", "45", "--carbs", "10", "--fat", "8"])
        code, out, err = run_cmd(["list", "--all", "--meal", "breakfast"])
        assert code == 0, f"stderr: {err}"
        assert "燕麥" in out and "breakfast" in out
        assert "雞胸肉" not in out

    def test_sdd_04_summary(self, clean_state):
        """§6.1 測試 4：summary 輸出格式與數值。"""
        run_cmd(["add", "--date", "2026-03-17", "--meal", "breakfast", "--name", "燕麥",
                 "--calories", "200", "--protein", "8", "--carbs", "35", "--fat", "3"])
        code, out, err = run_cmd(["summary", "--date", "2026-03-17"])
        assert code == 0, f"stderr: {err}"
        assert ("Total" in out or "Summary" in out) and "2026-03-17" in out

    def test_sdd_05_delete(self, clean_state):
        """§6.1 測試 5：delete --id 輸出 Deleted。"""
        run_cmd(["add", "--date", "2026-03-17", "--meal", "breakfast", "--name", "燕麥",
                 "--calories", "200", "--protein", "8", "--carbs", "35", "--fat", "3"])
        code, out, err = run_cmd(["delete", "--id", "1"])
        assert code == 0, f"stderr: {err}"
        assert "Deleted:" in out and "[1]" in out and "燕麥" in out

    def test_sdd_06_delete_nonexistent(self, clean_state):
        """§6.2 測試 6：delete 不存在 ID → exit 1。"""
        code, out, err = run_cmd(["delete", "--id", "999"])
        assert code == 1, f"Expected exit 1, got {code}"
        assert "Error: ID not found" in err

    def test_sdd_07_add_zeros(self, clean_state):
        """§6.2 測試 7：add 允許 0 值營養素。"""
        code, out, err = run_cmd([
            "add", "--date", "2026-03-17", "--meal", "lunch", "--name", "雞胸肉",
            "--calories", "0", "--protein", "0", "--carbs", "0", "--fat", "0",
        ])
        assert code == 0, f"stderr: {err}"

    def test_sdd_08_add_short_flags(self, clean_state):
        """§6.2 測試 8：add 短參數 -d -m -n -c -p -f。"""
        code, out, err = run_cmd([
            "add", "-d", "2026-03-17", "-m", "dinner", "-n", "鮭魚",
            "-c", "400", "-p", "35", "--carbs", "0", "-f", "25",
        ])
        assert code == 0, f"stderr: {err}"
        assert "Added:" in out

    def test_sdd_09_use(self, clean_state):
        """§6.2 測試 9：use 設定工作日期輸出。"""
        code, out, err = run_cmd(["use", "2026-03-17"])
        assert code == 0, f"stderr: {err}"
        assert "Working date: 2026-03-17" in out

    def test_sdd_10_update(self, clean_state):
        """§6.2 測試 10：update --id 部分欄位。"""
        run_cmd(["add", "--date", "2026-03-17", "--meal", "breakfast", "--name", "燕麥",
                 "--calories", "200", "--protein", "8", "--carbs", "35", "--fat", "3"])
        code, out, err = run_cmd(["update", "--id", "1", "-n", "燕麥粥"])
        assert code == 0, f"stderr: {err}"
        assert "Updated:" in out and "[1]" in out


class TestSDDFullSequence:
    def test_sdd_full_sequence(self):
        """§6 完整流程整合：add→list→summary→update→delete＋邊界（exit 1）。"""
        reset_data()
        code, out, err = run_cmd([
            "add", "--date", "2026-03-17", "--meal", "breakfast", "--name", "燕麥",
            "--calories", "200", "--protein", "8", "--carbs", "35", "--fat", "3",
        ])
        assert code == 0 and "Added:" in out and "燕麥" in out
        run_cmd(["use", "2026-03-17"])
        code, out, err = run_cmd(["list"])
        assert code == 0
        code, out, err = run_cmd(["list", "--all"])
        assert code == 0
        code, out, err = run_cmd(["summary", "--date", "2026-03-17"])
        assert code == 0 and ("Total" in out or "Summary" in out)
        code, out, err = run_cmd(["delete", "--id", "1"])
        assert code == 0 and "Deleted:" in out and "燕麥" in out
        code, out, err = run_cmd(["delete", "--id", "999"])
        assert code == 1 and "Error: ID not found" in err
        code, out, err = run_cmd([
            "add", "--date", "2026-03-17", "--meal", "lunch", "--name", "雞胸肉",
            "--calories", "0", "--protein", "0", "--carbs", "0", "--fat", "0",
        ])
        assert code == 0
        code, out, err = run_cmd([
            "add", "-d", "2026-03-17", "-m", "dinner", "-n", "鮭魚",
            "-c", "400", "-p", "35", "--carbs", "0", "-f", "25",
        ])
        assert code == 0 and "Added:" in out
        code, out, err = run_cmd(["use", "2026-03-17"])
        assert code == 0 and "2026-03-17" in out
        code, out, err = run_cmd(["update", "--id", "1", "-n", "燕麥粥"])
        assert code == 0 and "Updated:" in out and "[1]" in out


class TestErrorExitCodes:
    """§6.3 錯誤處理驗證（§5 退出碼）。"""

    def test_exit_2_add_partial_required(self, clean_state):
        """§6.3 測試 11：add 僅部分必填 → exit 2。"""
        code, out, err = run_cmd(["add", "--date", "2026-03-17"])
        assert code == 2, f"Expected exit 2, got {code}. stderr: {err}"
        assert "required" in err.lower() or "usage" in err.lower() or "Usage:" in err

    def test_exit_2_update_no_fields(self, clean_state):
        """§6.3 測試 12：update 無欄位 → exit 2。"""
        run_cmd(["add", "--date", "2026-03-17", "--meal", "breakfast", "--name", "燕麥",
                 "--calories", "200", "--protein", "8", "--carbs", "35", "--fat", "3"])
        code, out, err = run_cmd(["update", "--id", "1"])
        assert code == 2, f"Expected exit 2, got {code}. stderr: {err}"
        assert "Usage:" in err or "usage" in err.lower()

    def test_exit_2_delete_no_id(self, clean_state):
        """§6.3 測試 13：delete 無 --id → exit 2。"""
        code, out, err = run_cmd(["delete"])
        assert code == 2, f"Expected exit 2, got {code}. stderr: {err}"
        assert "Missing option" in err or "Usage:" in err

    def test_exit_3_invalid_date_format(self, clean_state):
        """§6.3 測試 14：日期格式錯誤 → exit 3。"""
        code, out, err = run_cmd([
            "add", "--date", "2026/03/17", "--meal", "breakfast", "--name", "x",
            "--calories", "200", "--protein", "8", "--carbs", "35", "--fat", "3",
        ])
        assert code == 3, f"Expected exit 3, got {code}. stderr: {err}"
        assert "Invalid date" in err or "YYYY-MM-DD" in err

    def test_exit_4_invalid_meal_type(self, clean_state):
        """§6.3 測試 15：非法 meal → exit 4。"""
        code, out, err = run_cmd([
            "add", "--date", "2026-03-17", "--meal", "invalid_meal", "--name", "x",
            "--calories", "200", "--protein", "8", "--carbs", "35", "--fat", "3",
        ])
        assert code == 4, f"Expected exit 4, got {code}. stderr: {err}"
        assert "Invalid meal" in err or "Allowed:" in err

    def test_exit_5_negative_nutrition(self, clean_state):
        """§6.3 測試 16：營養負數 → exit 5。"""
        code, out, err = run_cmd([
            "add", "--date", "2026-03-17", "--meal", "breakfast", "--name", "x",
            "--calories", "-100", "--protein", "8", "--carbs", "35", "--fat", "3",
        ])
        assert code == 5, f"Expected exit 5, got {code}. stderr: {err}"
        assert "non-negative" in err or "negative" in err

    def test_list_empty_shows_no_entries(self, clean_state):
        """§6.3 測試 17：list 無紀錄 → No entries found.。"""
        run_cmd(["use", "2026-03-20"])
        code, out, err = run_cmd(["list"])
        assert code == 0, f"Expected exit 0, got {code}. stderr: {err}"
        assert "No entries found." in out

    def test_summary_empty_shows_zero_entries(self, clean_state):
        """§6.3 測試 18：summary 無紀錄 → Entries: 0。"""
        code, out, err = run_cmd(["summary", "--date", "2026-03-20"])
        assert code == 0, f"Expected exit 0, got {code}. stderr: {err}"
        assert "Summary for 2026-03-20" in out and "Entries:" in out and "0" in out
