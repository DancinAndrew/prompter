"""pytest 設定。確保測試自 repo root 執行，避免 prompts.json 路徑與 CLI 不一致。"""

import sys
import warnings
from pathlib import Path

import pytest

V1_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = V1_DIR.parent

# 自 repo root 跑 pytest v1/tests/ 時，需將 v1 加入 path 方能 import storage/main。
if str(V1_DIR) not in sys.path:
    sys.path.insert(0, str(V1_DIR))

from cross_version_isolation import pytest_collect_file  # noqa: E402,F401


def pytest_configure(config: pytest.Config) -> None:
    """若未從 repo root 執行，只給出警告。

    你的 storage/main 主要使用 `Path(__file__).resolve()` 絕對路徑，
    因此測試不應該因為 cwd 不同就直接失敗；只需提醒使用者
    以降低操作誤用風險。
    """
    cwd = Path.cwd().resolve()
    if cwd != REPO_ROOT:
        warnings.warn(
            f"SDD 測試建議於 repo root 執行（預期 cwd={REPO_ROOT}），目前 cwd={cwd}。"
            "測試仍應可重現（使用絕對路徑），若失敗請改回 repo root 重跑。",
            RuntimeWarning,
        )
