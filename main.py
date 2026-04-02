#!/usr/bin/env python3
"""promptctl — Prompt 版本控管 CLI v2.0。僅使用 option，無位置參數。"""

import difflib
import sys
from pathlib import Path
from typing import Callable, List, Optional

import click

from constants import BODY_PREVIEW_LEN, ENCODING, VERSION
from formatting import (
    empty_list_message,
    format_diff_fromfile_tofile,
    format_entry_for_get,
    format_entry_for_list,
    format_export_success,
    format_list_as_json,
    format_no_differences,
    normalize_tags,
    validate_body,
    validate_limit,
    validate_name,
)
from storage import get_storage

# add 成功後同步呼叫；簽名須維持可呼叫(entry: dict) -> None（非同步需另設計）。
AFTER_ADD_HOOKS: List[Callable[[dict], None]] = []


def exit_id_not_found() -> None:
    """id 不存在：stderr 訊息並以退出碼 1 結束。"""
    click.echo("Error: ID not found", err=True)
    sys.exit(1)


def _validation_exit(exc: ValueError) -> None:
    """驗證失敗：stderr 並退出碼 2。"""
    click.echo(f"Error: {exc}", err=True)
    sys.exit(2)


def _read_body_from_file(path: Path) -> str:
    """讀取 utf-8 檔案為 body；失敗時拋 ClickException。"""
    try:
        return path.read_text(encoding=ENCODING)
    except FileNotFoundError:
        raise click.ClickException(f"Error: File not found: {path}")
    except OSError as e:
        raise click.ClickException(f"Error: Cannot read file {path}: {e}")


@click.group()
def cli() -> None:
    """Prompt 版本控管 CLI — 儲存、查詢、比對 Prompt。"""


@cli.command("version")
def version_cmd() -> None:
    """顯示 promptctl 版本字串。"""
    click.echo(f"promptctl {VERSION}")


@cli.command()
@click.option("--name", required=True, help="Prompt 顯示名稱")
@click.option("--body", default=None, help="Prompt 本文（與 --file 二擇一）")
@click.option("--file", "body_file", type=click.Path(path_type=Path, exists=False), default=None, help="從檔案讀取 body，與 --body 二擇一")
@click.option("--tag", "tags", multiple=True, help="標籤，可重複")
def add(name: str, body: Optional[str], body_file: Optional[Path], tags: tuple) -> None:
    """新增一筆 prompt；body 由 --body 或 --file 擇一；成功後觸發 AFTER_ADD_HOOKS。"""
    if body_file is not None:
        body = _read_body_from_file(body_file)
    if body is None or not (body or "").strip():
        click.echo("Error: Must provide --body or --file.", err=True)
        sys.exit(2)
    try:
        validate_name(name)
        validate_body(body)
    except ValueError as e:
        _validation_exit(e)
    storage = get_storage()
    tag_list: Optional[List[str]] = normalize_tags(list(tags)) if tags else None
    entry = storage.add(name=name.strip(), body=(body or "").strip(), tags=tag_list)
    for hook in AFTER_ADD_HOOKS:
        hook(entry)
    click.echo(f"Added: [{entry['id']}] {entry['name']}")


@cli.command("list")
@click.option("--tag", "tags", multiple=True, help="篩選含任一 tag 的項目")
@click.option("--search", default=None, help="關鍵字搜尋 name 與 body（不分大小寫；子字串比對）。可與 --tag 並用為 AND。")
@click.option("--all", "all_entries", is_flag=True, default=True, help="列出全部（預設）")
@click.option("--limit", type=int, default=None, help="最多列出 N 筆")
@click.option("--reverse", is_flag=True, default=False, help="新到舊排序")
@click.option("--format", "fmt", type=click.Choice(["text", "json"]), default="text", help="輸出格式")
def list_cmd(
    tags: tuple,
    search: Optional[str],
    all_entries: bool,
    limit: Optional[int],
    reverse: bool,
    fmt: str,
) -> None:
    """列出 prompt；可選 --search（與 --tag 並用為 AND）、--limit、--reverse、--format。"""
    try:
        validate_limit(limit)
    except ValueError as e:
        _validation_exit(e)
    storage = get_storage()
    tag_list: Optional[List[str]] = list(tags) if tags else None
    search_term = (search or "").strip() or None
    entries = storage.list_entries(tags=tag_list, limit=limit, reverse=reverse, search=search_term)
    if not entries:
        click.echo(empty_list_message())
        return
    if fmt == "json":
        click.echo(format_list_as_json(entries))
        return
    for e in entries:
        for line in format_entry_for_list(e, preview_len=BODY_PREVIEW_LEN):
            click.echo(line)


@cli.command()
@click.option("--id", "entry_id", required=True, type=int, help="Prompt id")
@click.option("--body-only", is_flag=True, default=False, help="僅輸出 body（便於 pipe）")
def get(entry_id: int, body_only: bool) -> None:
    """依 id 顯示單筆（含 version）；--body-only 僅輸出 body。"""
    entry = get_storage().get_by_id(entry_id)
    if not entry:
        exit_id_not_found()
    if body_only:
        click.echo(entry["body"])
        return
    for line in format_entry_for_get(entry):
        click.echo(line)


@cli.command()
@click.option("--id", "entry_id", required=True, type=int, help="要匯出的 prompt id")
@click.option("--output", "-o", type=click.Path(path_type=Path), default=None, help="寫入檔案；未指定則輸出到 stdout")
def export(entry_id: int, output: Optional[Path]) -> None:
    """匯出指定 id 之 body 至檔案或 stdout。"""
    entry = get_storage().get_by_id(entry_id)
    if not entry:
        exit_id_not_found()
    body = entry["body"]
    if output is not None:
        output.write_text(body, encoding=ENCODING)
        click.echo(format_export_success(entry_id, output))
    else:
        click.echo(body)


@cli.command()
@click.option("--id", "entry_id", required=True, type=int, help="要刪除的 id")
def delete(entry_id: int) -> None:
    """依 id 刪除一筆。"""
    removed = get_storage().delete(entry_id)
    if not removed:
        exit_id_not_found()
    click.echo(f"Deleted: [{removed['id']}] {removed['name']}")


@cli.command("rename")
@click.option("--id", "entry_id", required=True, type=int, help="要改名的 prompt id")
@click.option("--name", required=True, help="新名稱")
def rename_cmd(entry_id: int, name: str) -> None:
    """僅更新顯示名稱；id／created_at／body／tags／version 不變。"""
    try:
        validate_name(name)
    except ValueError as e:
        _validation_exit(e)
    updated = get_storage().rename(entry_id, name.strip())
    if not updated:
        exit_id_not_found()
    click.echo(f"Renamed: [{updated['id']}] {updated['name']}")


@cli.command("update")
@click.option("--id", "entry_id", required=True, type=int, help="要更新的 prompt id")
@click.option("--body", default=None, help="新 body（與 --file 二擇一）")
@click.option("--file", "body_file", type=click.Path(path_type=Path, exists=False), default=None, help="從檔案讀取新 body，與 --body 二擇一")
def update_cmd(entry_id: int, body: Optional[str], body_file: Optional[Path]) -> None:
    """更新 body 並使該筆 version 遞增 1。"""
    if body_file is not None:
        body = _read_body_from_file(body_file)
    if body is None or not (body or "").strip():
        click.echo("Error: Must provide --body or --file.", err=True)
        sys.exit(2)
    try:
        validate_body(body)
    except ValueError as e:
        _validation_exit(e)
    updated = get_storage().update(entry_id, (body or "").strip())
    if not updated:
        exit_id_not_found()
    click.echo(f"Updated: [{updated['id']}] {updated['name']} (version {updated['version']})")


@cli.command()
@click.option("--id1", required=True, type=int, help="第一筆 id")
@click.option("--id2", required=True, type=int, help="第二筆 id")
def diff(id1: int, id2: int) -> None:
    """比對兩筆 body 之 unified diff；標頭由 formatting 產生（可含 id／version）。"""
    storage = get_storage()
    e1 = storage.get_by_id(id1)
    e2 = storage.get_by_id(id2)
    if not e1 or not e2:
        exit_id_not_found()
    b1 = e1["body"].splitlines(keepends=True)
    b2 = e2["body"].splitlines(keepends=True)
    if b1 == b2:
        click.echo(format_no_differences())
        return
    fromfile, tofile = format_diff_fromfile_tofile(id1, id2, e1, e2)
    for line in difflib.unified_diff(b1, b2, fromfile=fromfile, tofile=tofile, lineterm=""):
        click.echo(line)


if __name__ == "__main__":
    cli()
