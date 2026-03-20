"""Prompt 儲存層：Storage 抽象與 JSON 實作。與 CLI 解耦，v2.0 可替換為 SQLite 等。"""

import json
import os
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import List, Optional

# 預設儲存路徑；可透過環境變數 PROMPTCTL_DATA_PATH 覆寫（v2/v3 多環境、多實例部署）。
_DEFAULT_DATA_FILE = Path(__file__).resolve().parent / "prompts.json"


class Storage(ABC):
    """Storage 抽象介面，v2.0 可替換實作（如 SQLite、遠端 API）而不改 main.py。"""

    @abstractmethod
    def add(self, name: str, body: str, tags: Optional[List[str]] = None) -> dict:
        """新增一筆 prompt，回傳含 id 的完整 entry。"""
        ...

    @abstractmethod
    def list_entries(
        self,
        tags: Optional[List[str]] = None,
        limit: Optional[int] = None,
        reverse: bool = False,
    ) -> List[dict]:
        """列出 prompt；若 tags 非空則篩選；limit 為最多筆數；reverse 為 True 時新到舊。"""
        ...

    @abstractmethod
    def get_by_id(self, entry_id: int) -> Optional[dict]:
        """依 id 取得單筆，找不到回傳 None。"""
        ...

    @abstractmethod
    def delete(self, entry_id: int) -> Optional[dict]:
        """依 id 刪除，回傳被刪除的 entry；找不到回傳 None。"""
        ...


def _next_id(entries: List[dict]) -> int:
    if not entries:
        return 1
    return max(e["id"] for e in entries) + 1


class JSONStorage(Storage):
    """v1.0 實作：JSON 檔案儲存。支援可配置路徑與 atomic write（寫入暫存檔後 rename），
    降低寫入中斷導致檔案損壞的風險。多 process 並發寫入仍會競態，v2 換 SQLite 可解決。"""

    def __init__(self, data_file: Optional[Path] = None) -> None:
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
        return data

    def _save(self, entries: List[dict]) -> None:
        self.data_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.data_file.with_suffix(".json.tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(entries, f, ensure_ascii=False, indent=2)
        tmp.replace(self.data_file)

    def add(self, name: str, body: str, tags: Optional[List[str]] = None) -> dict:
        entries = self._load()
        entry = {
            "id": _next_id(entries),
            "name": name,
            "body": body,
            "tags": list(tags or []),
            "created_at": datetime.now().isoformat(),
        }
        entries.append(entry)
        self._save(entries)
        return entry

    def list_entries(
        self,
        tags: Optional[List[str]] = None,
        limit: Optional[int] = None,
        reverse: bool = False,
    ) -> List[dict]:
        entries = self._load()
        if tags:
            entries = [e for e in entries if any(t in (e.get("tags") or []) for t in tags)]
        entries = sorted(entries, key=lambda e: e["id"], reverse=reverse)
        if limit is not None and limit > 0:
            entries = entries[:limit]
        return entries

    def get_by_id(self, entry_id: int) -> Optional[dict]:
        for e in self._load():
            if e["id"] == entry_id:
                return e
        return None

    def delete(self, entry_id: int) -> Optional[dict]:
        entries = self._load()
        for i, e in enumerate(entries):
            if e["id"] == entry_id:
                removed = entries.pop(i)
                self._save(entries)
                return removed
        return None


# 可注入：測試或 v2 可傳入 backend/path 或事先設定 _storage_override。
_storage_override: Optional[Storage] = None


def get_storage(
    backend: Optional[str] = None,
    path: Optional[Path] = None,
) -> Storage:
    """回傳目前使用的 Storage 實例。優先使用 set_storage_override() 注入的實例；
    否則依 backend 或環境變數 PROMPTCTL_BACKEND（預設 json）與 PROMPTCTL_DATA_PATH 建構。v1 僅支援 backend='json'；v2 可擴充。"""
    if _storage_override is not None:
        return _storage_override
    chosen = (backend or os.environ.get("PROMPTCTL_BACKEND", "json")).lower()
    if chosen != "json":
        raise ValueError(f"v1 only supports backend='json', got {chosen!r}; v2 may add sqlite etc.")
    data_file = path or (os.environ.get("PROMPTCTL_DATA_PATH") and Path(os.environ.get("PROMPTCTL_DATA_PATH")))
    return JSONStorage(data_file=data_file)


def set_storage_override(storage: Optional[Storage]) -> None:
    """測試或 v2 注入用；傳入 None 恢復預設。"""
    global _storage_override
    _storage_override = storage
