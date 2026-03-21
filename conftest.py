"""Repo root：避免 v1/v2 同名頂層模組（formatting、storage 等）在同一次 pytest 進程互搶 sys.modules。"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent
V1_ROOT = REPO_ROOT / "v1"
V2_ROOT = REPO_ROOT / "v2"

# main 亦為兩版頂層同名；測試多半 subprocess，但若被 import 過需一併清掉。
_TOPLEVEL = ("formatting", "storage", "constants", "main")


def _is_under(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def _purge_modules_loaded_from(root: Path) -> None:
    """若頂層模組的 __file__ 落在 root 底下，自 sys.modules 移除以便重新 import。"""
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
    """在收集 v1/tests 或 v2/tests 內的 .py 前，清掉對方版本快取的頂層模組。"""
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
