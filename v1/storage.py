"""資料存取層，負責 MealEntry 的 CRUD。與 CLI 解耦，便於 v2.0 替換為 SQLite。"""

import json
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

DATE_FMT = "%Y-%m-%d"

# --- 資料模型通用性：可擴充 schema ---
# 核心欄位：所有 entry 必有
CORE_FIELDS = ("id", "date", "name", "created_at")
# 基礎營養：預設彙總，v2.0 可擴充 optional_nutrients
BASE_NUTRITION = ("calories", "protein", "carbs", "fat")
# category 預設值，可從 config 覆寫
DEFAULT_MEAL_TYPES = ("breakfast", "lunch", "dinner", "snack", "drink")


class Storage(ABC):
    """Storage 抽象介面，定義 v2.0 替換契約；實作須提供以下方法。"""

    @abstractmethod
    def add(
        self,
        date: str,
        meal_type: str,
        name: str,
        calories: float,
        protein: float,
        carbs: float,
        fat: float,
        *,
        extras: Optional[Dict[str, Any]] = None,
        tags: Optional[List[str]] = None,
    ) -> dict:
        """新增一筆飲食紀錄，回傳含 id 的完整 entry。extras/tags 為可擴充欄位。"""
        ...

    @abstractmethod
    def list_entries(
        self,
        date: Optional[str] = None,
        meal_type: Optional[str] = None,
        all_entries: bool = False,
        tags: Optional[List[str]] = None,
    ) -> List[dict]:
        """依條件查詢飲食紀錄。tags 篩選：entry 須包含任一 tag。"""
        ...

    @abstractmethod
    def get_by_id(self, entry_id: int) -> Optional[dict]:
        """依 id 取得單筆紀錄。"""
        ...

    @abstractmethod
    def update(self, entry_id: int, **kwargs: Any) -> Optional[dict]:
        """依 id 更新紀錄，只更新 provided 且 entry 已存在的欄位；新欄位需在 add 或讀取時補齊。"""
        ...

    @abstractmethod
    def delete(self, entry_id: int) -> Optional[dict]:
        """依 id 刪除紀錄。"""
        ...

    @abstractmethod
    def summary(self, date: Optional[str] = None) -> dict:
        """計算指定日期的熱量與營養彙總。"""
        ...

    @abstractmethod
    def get_working_date(self) -> Optional[str]:
        """取得工作日期。None 或 "" 視為未設定，代表使用今日。"""
        ...

    @abstractmethod
    def set_working_date(self, date: str) -> None:
        """設定工作日期。"""
        ...


DATA_FILE = Path(__file__).parent / "data.json"
CONFIG_FILE = Path(__file__).parent / "config.json"


def _read_config() -> dict:
    """讀取 config，若不存在或解析失敗則回傳空 dict。"""
    if not CONFIG_FILE.exists():
        return {}
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError:
        return {}


def get_meal_types() -> tuple:
    """從 config 讀取 meal_types，未設定則用預設。支援 v2.0 自訂餐別。"""
    cfg = _read_config()
    mt = cfg.get("meal_types")
    return tuple(mt) if isinstance(mt, list) and mt else DEFAULT_MEAL_TYPES


# 向後相容：VALID_MEALS 為預設集合，實際驗證用 get_meal_types()
VALID_MEALS = set(DEFAULT_MEAL_TYPES)


def _normalize_entry(e: dict) -> dict:
    """補齊擴充欄位，確保舊資料相容。"""
    e.setdefault("metadata", {})
    e.setdefault("extras", {})  # 額外營養素／自訂欄位，如 fiber, sodium, sugar
    e.setdefault("tags", [])    # 標籤，供彈性篩選
    return e


def _load() -> List[dict]:
    """從 JSON 檔案載入所有飲食紀錄。"""
    if not DATA_FILE.exists():
        return []
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        entries = json.load(f)
    for e in entries:
        _normalize_entry(e)
    return entries


def _save(entries: List[dict]) -> None:
    """將飲食紀錄寫入 JSON 檔案。"""
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)


def _next_id(entries: List[dict]) -> int:
    if not entries:
        return 1
    return max(e["id"] for e in entries) + 1


class JSONStorage(Storage):
    """v1.0 實作：JSON 檔案儲存。v2.0 可替換為 SQLiteStorage 實作同一 Storage 介面。"""

    def add(
        self,
        date: str,
        meal_type: str,
        name: str,
        calories: float,
        protein: float,
        carbs: float,
        fat: float,
        *,
        extras: Optional[Dict[str, Any]] = None,
        tags: Optional[List[str]] = None,
    ) -> dict:
        """新增一筆飲食紀錄，回傳含 id 的完整 entry。"""
        entries = _load()
        entry = {
            "id": _next_id(entries),
            "date": date,
            "meal_type": meal_type,
            "name": name,
            "calories": calories,
            "protein": protein,
            "carbs": carbs,
            "fat": fat,
            "created_at": datetime.now().isoformat(),
            "metadata": {},
            "extras": dict(extras or {}),
            "tags": list(tags or []),
        }
        entries.append(entry)
        _save(entries)
        return entry

    def list_entries(
        self,
        date: Optional[str] = None,
        meal_type: Optional[str] = None,
        all_entries: bool = False,
        tags: Optional[List[str]] = None,
    ) -> List[dict]:
        """依條件查詢飲食紀錄。date/meal 為 None 時不篩選；all_entries=True 時忽略 date；tags 篩選須含任一。"""
        entries = _load()
        if all_entries:
            result = entries
        elif date:
            result = [e for e in entries if e["date"] == date]
        else:
            today = datetime.now().strftime(DATE_FMT)
            result = [e for e in entries if e["date"] == today]
        if meal_type:
            result = [e for e in result if e["meal_type"] == meal_type]
        if tags:
            result = [e for e in result if any(t in (e.get("tags") or []) for t in tags)]
        return sorted(result, key=lambda e: (e["date"], e["id"]))

    def delete(self, entry_id: int) -> Optional[dict]:
        """依 id 刪除紀錄，回傳被刪除的 entry；找不到則回傳 None。"""
        entries = _load()
        for i, e in enumerate(entries):
            if e["id"] == entry_id:
                removed = entries.pop(i)
                _save(entries)
                return removed
        return None

    def get_by_id(self, entry_id: int) -> Optional[dict]:
        """依 id 取得單筆紀錄，找不到則回傳 None。"""
        for e in _load():
            if e["id"] == entry_id:
                return e
        return None

    def update(self, entry_id: int, **kwargs: Any) -> Optional[dict]:
        """依 id 更新紀錄，只更新 provided 且 entry 已存在的欄位。略過 kwargs 中 entry 沒有的 key；
        新欄位需在 add/建立時處理，或由 _normalize_entry 讀取時補齊。找不到則回傳 None。"""
        entries = _load()
        for e in entries:
            if e["id"] == entry_id:
                e.setdefault("metadata", {})
                for k, v in kwargs.items():
                    if v is not None and k in e:
                        e[k] = v
                _save(entries)
                return e
        return None

    def get_working_date(self) -> Optional[str]:
        """取得工作日期。未設定（None）或空字串 "" 時回傳 None，代表使用今日。SDD §2 約定。"""
        val = _read_config().get("working_date")
        return val if val else None

    def set_working_date(self, date: str) -> None:
        """設定工作日期。建立 config 時會寫入預設 meal_types 供擴充。"""
        CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
        data = _read_config()
        data["working_date"] = date
        data.setdefault("meal_types", list(DEFAULT_MEAL_TYPES))
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def summary(self, date: Optional[str] = None) -> dict:
        """計算指定日期的熱量與營養彙總。date 為 None 時使用今日。extras 中數值型欄位一併彙總。"""
        entries = _load()
        if date:
            filtered = [e for e in entries if e["date"] == date]
        else:
            today = datetime.now().strftime(DATE_FMT)
            filtered = [e for e in entries if e["date"] == today]
        base = {
            "calories": sum(e["calories"] for e in filtered),
            "protein": sum(e["protein"] for e in filtered),
            "carbs": sum(e["carbs"] for e in filtered),
            "fat": sum(e["fat"] for e in filtered),
            "count": len(filtered),
        }
        extras_sum: Dict[str, float] = {}
        for e in filtered:
            for k, v in (e.get("extras") or {}).items():
                if isinstance(v, (int, float)):
                    extras_sum[k] = extras_sum.get(k, 0) + v
        base["extras"] = extras_sum
        return base


# v1.0 預設實作；v2.0 可替換為 storage = SQLiteStorage()
_storage: Storage = JSONStorage()

# 向後相容：main.py 仍透過函式呼叫，內部委派給 _storage
add = _storage.add
list_entries = _storage.list_entries
get_by_id = _storage.get_by_id
update = _storage.update
delete = _storage.delete
summary = _storage.summary
get_working_date = _storage.get_working_date
set_working_date = _storage.set_working_date
