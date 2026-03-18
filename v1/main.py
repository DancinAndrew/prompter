#!/usr/bin/env python3
"""promptctl — Prompt 版本控管 CLI v1.0。僅使用 option，無位置參數。"""

import difflib
import sys
from typing import Callable, List, Optional

import click

from storage import get_storage

# add 成功後同步依序呼叫，傳入剛建立的 entry（dict）；v1 不註冊任何鈎子。非同步／不阻塞（如 Webhook、重試佇列）需改鈎子介面或另建 worker，非本版預留。
AFTER_ADD_HOOKS: List[Callable[[dict], None]] = []


def exit_id_not_found() -> None:
    click.echo("Error: ID not found", err=True)
    sys.exit(1)


def exit_usage(ctx: click.Context, msg: Optional[str] = None) -> None:
    if msg:
        click.echo(msg, err=True)
    click.echo(ctx.get_help(), err=True)
    sys.exit(2)


@click.group()
def cli() -> None:
    """Prompt 版本控管 CLI — 儲存、查詢、比對 Prompt。"""


@cli.command()
@click.option("--name", required=True, help="Prompt 顯示名稱")
@click.option("--body", required=True, help="Prompt 本文")
@click.option("--tag", "tags", multiple=True, help="標籤，可重複")
def add(name: str, body: str, tags: tuple) -> None:
    """新增一筆 prompt。"""
    storage = get_storage()
    tag_list: List[str] = list(tags)
    entry = storage.add(name=name, body=body, tags=tag_list if tag_list else None)
    for hook in AFTER_ADD_HOOKS:
        hook(entry)
    click.echo(f"Added: [{entry['id']}] {entry['name']}")


@cli.command("list")
@click.option("--tag", "tags", multiple=True, help="篩選含任一 tag 的項目")
@click.option("--all", "all_entries", is_flag=True, default=True, help="列出全部（預設）")
def list_cmd(tags: tuple, all_entries: bool) -> None:
    """列出 prompt。"""
    storage = get_storage()
    tag_list: List[str] = list(tags) if tags else None
    entries = storage.list_entries(tags=tag_list)
    if not entries:
        click.echo("No prompts found.")
        return
    for e in entries:
        click.echo(f"[{e['id']}] {e['name']}")
        click.echo(f"  {e['body'][:80]}{'...' if len(e['body']) > 80 else ''}")
        if e.get("tags"):
            click.echo(f"  tags: {', '.join(e['tags'])}")
        click.echo(f"  created_at: {e['created_at']}")
        click.echo()


@cli.command()
@click.option("--id", "entry_id", required=True, type=int, help="Prompt id")
def get(entry_id: int) -> None:
    """依 id 輸出單筆 prompt。"""
    entry = get_storage().get_by_id(entry_id)
    if not entry:
        exit_id_not_found()
    click.echo(f"id: {entry['id']}")
    click.echo(f"name: {entry['name']}")
    click.echo(f"body: {entry['body']}")
    click.echo(f"tags: {', '.join(entry.get('tags') or [])}")
    click.echo(f"created_at: {entry['created_at']}")


@cli.command()
@click.option("--id", "entry_id", required=True, type=int, help="要刪除的 id")
def delete(entry_id: int) -> None:
    """依 id 刪除一筆 prompt。"""
    removed = get_storage().delete(entry_id)
    if not removed:
        exit_id_not_found()
    click.echo(f"Deleted: [{removed['id']}] {removed['name']}")


@cli.command()
@click.option("--id1", required=True, type=int, help="第一筆 id")
@click.option("--id2", required=True, type=int, help="第二筆 id")
def diff(id1: int, id2: int) -> None:
    """比對兩筆 prompt 的 body。"""
    storage = get_storage()
    e1 = storage.get_by_id(id1)
    e2 = storage.get_by_id(id2)
    if not e1 or not e2:
        exit_id_not_found()
    b1 = e1["body"].splitlines(keepends=True)
    b2 = e2["body"].splitlines(keepends=True)
    if b1 == b2:
        click.echo("No differences.")
        return
    for line in difflib.unified_diff(b1, b2, fromfile=f"id={id1}", tofile=f"id={id2}", lineterm=""):
        click.echo(line)


if __name__ == "__main__":
    cli()
