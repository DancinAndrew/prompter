"""輸出格式化與輸入驗證，供 main 使用，保持 CLI 層可讀性。"""

import json
from pathlib import Path
from typing import List, Optional


def format_entry_for_list(entry: dict, preview_len: int = 80) -> List[str]:
    """將單筆 entry 格式化為 list 指令的輸出行列表。"""
    lines = []
    lines.append(f"[{entry['id']}] {entry['name']}")
    body = entry.get("body", "")
    if len(body) > preview_len:
        lines.append(f"  {body[:preview_len]}...")
    else:
        lines.append(f"  {body}")
    if entry.get("tags"):
        lines.append(f"  tags: {', '.join(entry['tags'])}")
    lines.append(f"  created_at: {entry['created_at']}")
    lines.append("")
    return lines


def format_entry_for_get(entry: dict) -> List[str]:
    """將單筆 entry 格式化為 get 指令的輸出行列表。"""
    return [
        f"id: {entry['id']}",
        f"name: {entry['name']}",
        f"body: {entry['body']}",
        f"tags: {', '.join(entry.get('tags') or [])}",
        f"created_at: {entry['created_at']}",
    ]


def format_list_as_json(entries: List[dict], fields: Optional[List[str]] = None) -> str:
    """將 entry 列表轉成 JSON 字串；fields 為 None 時以 entry_to_plain_dict 輸出。"""
    if fields:
        out = [{k: e.get(k) for k in fields if k in e} for e in entries]
    else:
        out = [entry_to_plain_dict(e) for e in entries]
    return json.dumps(out, ensure_ascii=False, indent=2)


def normalize_tags(tags: Optional[List[str]]) -> Optional[List[str]]:
    """去除空白、空字串並去重，回傳新 list；若結果為空則回傳 None。"""
    if not tags:
        return None
    seen = set()
    result = []
    for t in tags:
        s = (t or "").strip()
        if s and s not in seen:
            seen.add(s)
            result.append(s)
    return result if result else None


def validate_name(name: Optional[str]) -> None:
    """檢查 name 非空，否則 raise ValueError。"""
    if not name or not str(name).strip():
        raise ValueError("name must be non-empty")


def validate_body(body: Optional[str]) -> None:
    """檢查 body 非空，否則 raise ValueError。"""
    if body is None or not str(body).strip():
        raise ValueError("body must be non-empty")


def format_no_differences() -> str:
    """兩筆 body 相同時的固定輸出字串。"""
    return "No differences."


def format_export_success(entry_id: int, path: Path) -> str:
    """export 寫入檔案成功時的訊息。"""
    return f"Exported id={entry_id} to {path}"


def format_diff_fromfile_tofile(id1: int, id2: int) -> tuple:
    """unified diff 的 fromfile / tofile 標籤。"""
    return f"id={id1}", f"id={id2}"


def entry_to_plain_dict(entry: dict) -> dict:
    """只保留 id, name, body, tags, created_at，供 JSON 輸出用。"""
    return {
        "id": entry.get("id"),
        "name": entry.get("name"),
        "body": entry.get("body"),
        "tags": entry.get("tags") or [],
        "created_at": entry.get("created_at"),
    }


def validate_limit(limit: Optional[int]) -> None:
    """若 limit 非 None 則必須為正整數，否則 raise ValueError。"""
    if limit is None:
        return
    if not isinstance(limit, int) or limit < 1:
        raise ValueError("--limit must be a positive integer")


def empty_list_message() -> str:
    """list 無資料時的固定輸出，集中管理以便測試與 i18n。"""
    return "No prompts found."
