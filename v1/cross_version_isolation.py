"""pytest 收集階段：避免 v1/v2 同名頂層模組（formatting、storage 等）在同進程互搶 sys.modules。

由 `v1/tests/conftest.py` 與 `v2/tests/conftest.py` 匯入 `pytest_collect_file`；邏輯置於 v1/ 以符合繳交目錄僅含 v1、v2、README 之結構（不佔 repo 根目錄）。
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
V1_ROOT = REPO_ROOT / "v1"
V2_ROOT = REPO_ROOT / "v2"

_TOPLEVEL = ("formatting", "storage", "constants", "main")


def _is_under(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def _purge_modules_loaded_from(root: Path) -> None:
    root_resolved = root.resolve()
    for name in list(sys.modules.keys()):
        if name not in _TOPLEVEL:
            continue
        mod = sys.modules.get(name)
        if mod is None:
            continue
        f = getattr(mod, "__file__", None)
        if not f:
            continue
        try:
            fp = Path(f).resolve()
        except OSError:
            continue
        if _is_under(fp, root_resolved):
            del sys.modules[name]


def _ensure_path_first(entry: Path) -> None:
    s = str(entry.resolve())
    if s in sys.path:
        sys.path.remove(s)
    sys.path.insert(0, s)


def pytest_collect_file(file_path: Path, parent: pytest.Collector):
    try:
        rel = file_path.resolve().relative_to(REPO_ROOT)
    except ValueError:
        return None
    parts = rel.parts
    if len(parts) < 3 or parts[1] != "tests" or not str(file_path).endswith(".py"):
        return None
    if parts[0] == "v1":
        _purge_modules_loaded_from(V2_ROOT)
        _ensure_path_first(V1_ROOT)
    elif parts[0] == "v2":
        _purge_modules_loaded_from(V1_ROOT)
        _ensure_path_first(V2_ROOT)
    return None
