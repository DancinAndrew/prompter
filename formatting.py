"""輸出格式化與輸入驗證，供 main 使用。"""

import json
from pathlib import Path
from typing import List, Optional


def _coerce_version(entry: dict) -> int:
    v = entry.get("version", 1)
    try:
        v = int(v) if v is not None else 1
    except (TypeError, ValueError):
        v = 1
    return v


def format_entry_for_list(entry: dict, preview_len: int = 80) -> List[str]:
    lines = [
        f"[{entry['id']}] {entry['name']}",
        f"  {entry['body'][:preview_len]}..." if len(entry.get("body", "")) > preview_len else f"  {entry.get('body', '')}",
    ]
    if entry.get("tags"):
        lines.append(f"  tags: {', '.join(entry['tags'])}")
    lines.append(f"  version: {_coerce_version(entry)}")
    lines.append(f"  created_at: {entry['created_at']}")
    lines.append("")
    return lines


def format_entry_for_get(entry: dict) -> List[str]:
    ver = _coerce_version(entry)
    return [
        f"id: {entry['id']}",
        f"name: {entry['name']}",
        f"body: {entry['body']}",
        f"tags: {', '.join(entry.get('tags') or [])}",
        f"version: {ver}",
        f"created_at: {entry['created_at']}",
    ]


def format_list_as_json(entries: List[dict], fields: Optional[List[str]] = None) -> str:
    if fields:
        out = [{k: e.get(k) for k in fields if k in e} for e in entries]
    else:
        out = [entry_to_plain_dict(e) for e in entries]
    return json.dumps(out, ensure_ascii=False, indent=2)


def normalize_tags(tags: Optional[List[str]]) -> Optional[List[str]]:
    if not tags:
        return None
    seen, result = set(), []
    for t in tags:
        s = (t or "").strip()
        if s and s not in seen:
            seen.add(s)
            result.append(s)
    return result if result else None


def validate_name(name: Optional[str]) -> None:
    if not name or not str(name).strip():
        raise ValueError("name must be non-empty")


def validate_body(body: Optional[str]) -> None:
    if body is None or not str(body).strip():
        raise ValueError("body must be non-empty")


def format_no_differences() -> str:
    return "No differences."


def format_export_success(entry_id: int, path: Path) -> str:
    return f"Exported id={entry_id} to {path}"


def format_diff_fromfile_tofile(
    id1: int,
    id2: int,
    entry1: Optional[dict] = None,
    entry2: Optional[dict] = None,
) -> tuple:
    def label(eid: int, entry: Optional[dict]) -> str:
        if entry is None or "version" not in entry:
            return f"id={eid}"
        raw = entry.get("version")
        try:
            v = int(raw) if raw is not None else None
        except (TypeError, ValueError):
            return f"id={eid}"
        if v is None:
            return f"id={eid}"
        return f"id={eid} (v{v})"

    return label(id1, entry1), label(id2, entry2)


def entry_to_plain_dict(entry: dict) -> dict:
    return {
        "id": entry.get("id"),
        "name": entry.get("name"),
        "body": entry.get("body"),
        "tags": entry.get("tags") or [],
        "version": _coerce_version(entry),
        "created_at": entry.get("created_at"),
    }


def validate_limit(limit: Optional[int]) -> None:
    if limit is None:
        return
    if not isinstance(limit, int) or limit < 1:
        raise ValueError("--limit must be a positive integer")


def empty_list_message() -> str:
    return "No prompts found."
