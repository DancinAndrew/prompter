"""pytest 設定。確保測試自 repo root 執行，避免 prompts.json 路徑與 CLI 不一致。"""

import sys
import warnings
from pathlib import Path

V2_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = V2_DIR.parent

if str(V2_DIR) not in sys.path:
    sys.path.insert(0, str(V2_DIR))


def pytest_configure(config) -> None:
    cwd = Path.cwd().resolve()
    if cwd != REPO_ROOT:
        warnings.warn(
            f"SDD 測試建議於 repo root 執行（預期 cwd={REPO_ROOT}），目前 cwd={cwd}。"
            "測試仍應可重現（使用絕對路徑），若失敗請改回 repo root 重跑。",
            RuntimeWarning,
        )
