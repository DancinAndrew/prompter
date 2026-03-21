"""Storage 抽象與 JSON 實作。

公開 API：`Storage`（ABC）、`JSONStorage`、`get_storage`、`set_storage_override`。
持久化資料僅經此模組讀寫；CLI 見 `main.py`。
"""

import json
import os
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Callable, List, Optional

_DEFAULT_DATA_FILE = Path(__file__).resolve().parent / "prompts.json"


def _normalize_version(entry: dict) -> None:
    v = entry.get("version", 1)
    try:
        entry["version"] = int(v) if v is not None else 1
    except (TypeError, ValueError):
        entry["version"] = 1


def _entry_matches_search(entry: dict, needle: str) -> bool:
    n = needle.lower()
    return n in (entry.get("name") or "").lower() or n in (entry.get("body") or "").lower()


class Storage(ABC):
    """Prompt 紀錄的持久化埠（Repository）；與 CLI／輸出格式無關。"""

    @abstractmethod
    def add(self, name: str, body: str, tags: Optional[List[str]] = None) -> dict:
        """新增一筆；`version` 由實作初始化（v2 為 1）。回傳含 `id` 的 entry dict。"""
        ...

    @abstractmethod
    def list_entries(
        self,
        tags: Optional[List[str]] = None,
        limit: Optional[int] = None,
        reverse: bool = False,
        search: Optional[str] = None,
    ) -> List[dict]:
        """列出項目。`tags` 為 OR；`search` 為 name／body 子字串（實作定義大小寫）；再排序與 limit。"""
        ...

    @abstractmethod
    def get_by_id(self, entry_id: int) -> Optional[dict]:
        """依 id 取得單筆；不存在則回傳 None。"""
        ...

    @abstractmethod
    def delete(self, entry_id: int) -> Optional[dict]:
        """刪除並回傳被刪除之 entry；不存在則 None。"""
        ...

    @abstractmethod
    def rename(self, entry_id: int, name: str) -> Optional[dict]:
        """僅更新名稱；id／created_at／body／tags／version 不變。不存在則 None。"""
        ...

    @abstractmethod
    def update(self, entry_id: int, body: str) -> Optional[dict]:
        """更新 body 並遞增 `version`；不存在則 None。"""
        ...


def _next_id(entries: List[dict]) -> int:
    return max(e["id"] for e in entries) + 1 if entries else 1


class JSONStorage(Storage):
    """以單一 JSON 檔儲存 prompt 陣列；載入時補齊 `tags` 與 `version`（缺欄視為 1）。"""

    def __init__(self, data_file: Optional[Path] = None) -> None:
        """預設路徑為模組目錄下 `prompts.json`，或以 `PROMPTCTL_DATA_PATH` 覆寫。"""
        self.data_file = Path(data_file) if data_file else Path(
            os.environ.get("PROMPTCTL_DATA_PATH", _DEFAULT_DATA_FILE)
        )

    def _load(self) -> List[dict]:
        if not self.data_file.exists():
            return []
        with open(self.data_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, list):
            return []
        for e in data:
            e.setdefault("tags", [])
            _normalize_version(e)
        return data

    def _save(self, entries: List[dict]) -> None:
        self.data_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.data_file.with_suffix(".json.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(entries, f, ensure_ascii=False, indent=2)
        tmp.replace(self.data_file)

    def _mutate(self, entry_id: int, fn: Callable[[dict], None]) -> Optional[dict]:
        entries = self._load()
        for e in entries:
            if e["id"] == entry_id:
                fn(e)
                self._save(entries)
                return e
        return None

    def add(self, name: str, body: str, tags: Optional[List[str]] = None) -> dict:
        """附加新項目並寫檔；新筆 `version` 為 1。"""
        entries = self._load()
        entry = {
            "id": _next_id(entries),
            "name": name,
            "body": body,
            "tags": list(tags or []),
            "created_at": datetime.now().isoformat(),
            "version": 1,
        }
        entries.append(entry)
        self._save(entries)
        return entry

    def list_entries(
        self,
        tags: Optional[List[str]] = None,
        limit: Optional[int] = None,
        reverse: bool = False,
        search: Optional[str] = None,
    ) -> List[dict]:
        """tag 篩選 → search（不分大小寫子字串）→ 依 id 排序 → limit。"""
        entries = self._load()
        if tags:
            entries = [e for e in entries if any(t in (e.get("tags") or []) for t in tags)]
        if search:
            entries = [e for e in entries if _entry_matches_search(e, search)]
        entries = sorted(entries, key=lambda e: e["id"], reverse=reverse)
        if limit is not None and limit > 0:
            entries = entries[:limit]
        return entries

    def get_by_id(self, entry_id: int) -> Optional[dict]:
        """回傳單筆 dict（含正規化後之 `version`）。"""
        for e in self._load():
            if e["id"] == entry_id:
                return e
        return None

    def delete(self, entry_id: int) -> Optional[dict]:
        """自列表移除該 id 並存檔。"""
        entries = self._load()
        for i, e in enumerate(entries):
            if e["id"] == entry_id:
                removed = entries.pop(i)
                self._save(entries)
                return removed
        return None

    def rename(self, entry_id: int, name: str) -> Optional[dict]:
        """僅改 `name` 欄位。"""
        return self._mutate(entry_id, lambda e: e.__setitem__("name", name))

    def update(self, entry_id: int, body: str) -> Optional[dict]:
        """覆寫 body；`version` 在正規化後 +1。"""
        def _apply(e: dict) -> None:
            _normalize_version(e)
            e["body"] = body
            e["version"] = int(e["version"]) + 1

        return self._mutate(entry_id, _apply)


_storage_override: Optional[Storage] = None


def get_storage(backend: Optional[str] = None, path: Optional[Path] = None) -> Storage:
    """回傳 `Storage` 實例。測試可先用 `set_storage_override` 注入。

    目前僅支援 `backend='json'`（預設）；路徑由 `path` 或 `PROMPTCTL_DATA_PATH` 決定。
    """
    if _storage_override is not None:
        return _storage_override
    chosen = (backend or os.environ.get("PROMPTCTL_BACKEND", "json")).lower()
    if chosen != "json":
        raise ValueError(f"Only backend='json' is supported, got {chosen!r}.")
    data_file = path or (os.environ.get("PROMPTCTL_DATA_PATH") and Path(os.environ.get("PROMPTCTL_DATA_PATH")))
    return JSONStorage(data_file=data_file)


def set_storage_override(storage: Optional[Storage]) -> None:
    """覆寫全域 storage（供測試）；傳入 None 恢復預設建構。"""
    global _storage_override
    _storage_override = storage
