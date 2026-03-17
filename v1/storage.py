"""資料存取層，負責 MealEntry 的 CRUD。與 CLI 解耦，便於 v2.0 替換為 SQLite。"""

import json
from datetime import datetime
from pathlib import Path
from typing import List, Optional

DATA_FILE = Path(__file__).parent / "data.json"
CONFIG_FILE = Path(__file__).parent / "config.json"
VALID_MEALS = {"breakfast", "lunch", "dinner", "snack", "drink"}
DATE_FMT = "%Y-%m-%d"


def _load() -> List[dict]:
    """從 JSON 檔案載入所有飲食紀錄。"""
    if not DATA_FILE.exists():
        return []
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def _save(entries: List[dict]) -> None:
    """將飲食紀錄寫入 JSON 檔案。"""
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=2)


def _next_id(entries: List[dict]) -> int:
    if not entries:
        return 1
    return max(e["id"] for e in entries) + 1


def add(
    date: str, meal_type: str, name: str, calories: float, protein: float, carbs: float, fat: float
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
    }
    entries.append(entry)
    _save(entries)
    return entry


def list_entries(
    date: Optional[str] = None, meal_type: Optional[str] = None, all_entries: bool = False
) -> List[dict]:
    """依條件查詢飲食紀錄。date/meal 為 None 時不篩選；all_entries=True 時忽略 date。"""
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
    return sorted(result, key=lambda e: (e["date"], e["id"]))


def delete(entry_id: int) -> Optional[dict]:
    """依 id 刪除紀錄，回傳被刪除的 entry；找不到則回傳 None。"""
    entries = _load()
    for i, e in enumerate(entries):
        if e["id"] == entry_id:
            removed = entries.pop(i)
            _save(entries)
            return removed
    return None


def get_by_id(entry_id: int) -> Optional[dict]:
    """依 id 取得單筆紀錄，找不到則回傳 None。"""
    for e in _load():
        if e["id"] == entry_id:
            return e
    return None


def update(
    entry_id: int,
    date: Optional[str] = None,
    meal_type: Optional[str] = None,
    name: Optional[str] = None,
    calories: Optional[float] = None,
    protein: Optional[float] = None,
    carbs: Optional[float] = None,
    fat: Optional[float] = None,
) -> Optional[dict]:
    """依 id 更新紀錄，只更新提供的欄位。找不到則回傳 None。"""
    entries = _load()
    for e in entries:
        if e["id"] == entry_id:
            if date is not None:
                e["date"] = date
            if meal_type is not None:
                e["meal_type"] = meal_type
            if name is not None:
                e["name"] = name
            if calories is not None:
                e["calories"] = calories
            if protein is not None:
                e["protein"] = protein
            if carbs is not None:
                e["carbs"] = carbs
            if fat is not None:
                e["fat"] = fat
            _save(entries)
            return e
    return None


def get_working_date() -> Optional[str]:
    """取得工作日期。未設定則回傳 None（代表使用今日）。"""
    if not CONFIG_FILE.exists():
        return None
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("working_date")
    except (json.JSONDecodeError, KeyError):
        return None


def set_working_date(date: str) -> None:
    """設定工作日期。"""
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    data = {}
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        except json.JSONDecodeError:
            pass
    data["working_date"] = date
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def summary(date: Optional[str] = None) -> dict:
    """計算指定日期的熱量與營養彙總。date 為 None 時使用今日。"""
    entries = _load()
    if date:
        filtered = [e for e in entries if e["date"] == date]
    else:
        today = datetime.now().strftime(DATE_FMT)
        filtered = [e for e in entries if e["date"] == today]
    return {
        "calories": sum(e["calories"] for e in filtered),
        "protein": sum(e["protein"] for e in filtered),
        "carbs": sum(e["carbs"] for e in filtered),
        "fat": sum(e["fat"] for e in filtered),
        "count": len(filtered),
    }
