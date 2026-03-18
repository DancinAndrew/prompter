#!/usr/bin/env python3
"""DietLog — 飲食紀錄 CLI v1.0。入口與所有指令集中於此，供 v2 Agent 讀取 sdd_v1.md + main.py 分析。"""

import re
import sys
from datetime import datetime

import click

from storage import (
    DATE_FMT,
    add as storage_add,
    delete as storage_delete,
    get_meal_types,
    get_working_date,
    list_entries,
    set_working_date,
    summary as storage_summary,
    update as storage_update,
)

# --- 共用驗證與輔助 ---
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def resolve_date(date_val):
    if date_val:
        return date_val
    return get_working_date() or datetime.now().strftime(DATE_FMT)


def validate_date(ctx, param, value):
    if not value:
        return value
    if not DATE_PATTERN.match(value):
        click.echo("Error: Invalid date format. Use YYYY-MM-DD", err=True)
        sys.exit(3)
    try:
        datetime.strptime(value, DATE_FMT)
    except ValueError:
        click.echo("Error: Invalid date format. Use YYYY-MM-DD", err=True)
        sys.exit(3)
    return value


def validate_meal(ctx, param, value):
    if value and value not in get_meal_types():
        click.echo(f"Error: Invalid meal type. Allowed: {', '.join(get_meal_types())}", err=True)
        sys.exit(4)
    return value


def validate_nutrition(ctx, param, value):
    if value is not None and value < 0:
        click.echo("Error: Calories, protein, carbs, fat must be non-negative", err=True)
        sys.exit(5)
    return value


def validate_nutritions_all(cal, prot, carb, fat):
    if any(v is not None and v < 0 for v in (cal, prot, carb, fat)):
        click.echo("Error: Calories, protein, carbs, fat must be non-negative", err=True)
        sys.exit(5)


def exit_id_not_found():
    click.echo("Error: ID not found", err=True)
    sys.exit(1)


def exit_with_usage(ctx, msg=None):
    if msg:
        click.echo(msg, err=True)
    click.echo(ctx.get_help(), err=True)
    sys.exit(2)


TABLE_FMT = "{:>4} {:>10} {:>10} {:20} {:>8} {:>8} {:>8} {:>8}"
SUMMARY_FIELDS = (
    ("calories", "Total calories", "kcal"),
    ("protein", "Total protein", "g"),
    ("carbs", "Total carbs", "g"),
    ("fat", "Total fat", "g"),
)


def print_list_table(entries):
    click.echo(TABLE_FMT.format("ID", "Date", "Meal", "Name", "Cal", "P", "C", "F"))
    click.echo("-" * 88)
    for e in entries:
        click.echo(
            TABLE_FMT.format(
                e["id"],
                e["date"],
                e["meal_type"],
                e["name"][:18],
                int(e["calories"]),
                int(e["protein"]),
                int(e["carbs"]),
                int(e["fat"]),
            )
        )


def print_summary(date, s):
    click.echo(f"Summary for {date}\n" + "-" * 40)
    for key, label, unit in SUMMARY_FIELDS:
        click.echo(f"{label}: {s[key]:>3.0f} {unit}")
    click.echo(f"Entries:       {s['count']}")


# --- add ---
def _add_interactive():
    default_date = resolve_date(None)
    date = click.prompt("Date", default=default_date, type=str)
    validate_date(None, None, date)
    meal = click.prompt("Meal", type=str)
    validate_meal(None, None, meal)
    name = click.prompt("Name")
    calories = click.prompt("Calories", type=float, default=0)
    protein = click.prompt("Protein (g)", type=float, default=0)
    carbs = click.prompt("Carbs (g)", type=float, default=0)
    fat = click.prompt("Fat (g)", type=float, default=0)
    validate_nutritions_all(calories, protein, carbs, fat)
    return date, meal, name, calories, protein, carbs, fat


@click.group()
def cli():
    """DietLog — 飲食紀錄 CLI。追蹤早午晚餐、宵夜、飲料，記錄熱量與營養素。"""


@cli.command()
@click.pass_context
@click.option("-d", "--date", callback=validate_date, help="日期 YYYY-MM-DD")
@click.option("-m", "--meal", callback=validate_meal, help="餐別")
@click.option("-n", "--name", help="飲食項目名稱")
@click.option("-c", "--calories", type=float, callback=validate_nutrition, help="熱量 kcal")
@click.option("-p", "--protein", type=float, callback=validate_nutrition, help="蛋白質 g")
@click.option("--carbs", type=float, callback=validate_nutrition, help="碳水 g")
@click.option("-f", "--fat", type=float, callback=validate_nutrition, help="脂肪 g")
def add(ctx, date, meal, name, calories, protein, carbs, fat):
    """新增一筆飲食紀錄。無參數時進入互動模式；可搭配 -d -m -n -c -p -f 短參數。"""
    all_none = all(x is None for x in (date, meal, name, calories, protein, carbs, fat))
    any_none = None in (date, meal, name, calories, protein, carbs, fat)
    if any_none and not all_none:
        exit_with_usage(ctx, "Error: When providing any option, all of -d, -m, -n, -c, -p, --carbs, -f are required")
    if all_none:
        date, meal, name, calories, protein, carbs, fat = _add_interactive()
    entry = storage_add(date, meal, name, calories, protein, carbs, fat)
    click.echo(f"Added: [{entry['id']}] {entry['name']}")


@cli.command("list")
@click.option("-d", "--date", callback=validate_date, default=None, help="篩選日期（預設：工作日期或今日）")
@click.option("--meal", callback=validate_meal, default=None, help="篩選餐別")
@click.option("--all", "all_entries", is_flag=True, help="顯示全部紀錄")
def list_cmd(date, meal, all_entries):
    """列出飲食紀錄。未指定日期則用工作日期或今日；--all 顯示全部。"""
    date = resolve_date(date) if not all_entries else None
    entries = list_entries(date=date, meal_type=meal, all_entries=all_entries)
    if not entries:
        click.echo("No entries found.")
        return
    print_list_table(entries)


@cli.command()
@click.option("--id", "entry_id", required=True, type=int, help="要刪除的紀錄 ID")
def delete(entry_id):
    """依 ID 刪除指定紀錄。"""
    removed = storage_delete(entry_id)
    if not removed:
        exit_id_not_found()
    click.echo(f"Deleted: [{removed['id']}] {removed['name']}")


@cli.command()
@click.option("-d", "--date", callback=validate_date, default=None, help="彙總日期（預設：工作日期或今日）")
def summary(date):
    """顯示指定日期的熱量與營養彙總。"""
    d = resolve_date(date)
    print_summary(d, storage_summary(d))


@cli.command()
@click.argument("date", required=False, default=None)
def use(date):
    """切換工作日期。不帶參數時顯示目前工作日期。"""
    if date:
        validate_date(None, None, date)
        set_working_date(date)
        click.echo(f"Working date: {date}")
    else:
        wd = get_working_date()
        click.echo(f"Working date: {wd or datetime.now().strftime(DATE_FMT) + ' (today)'}")


UPDATE_KEYS = ("date", "meal_type", "name", "calories", "protein", "carbs", "fat")


@cli.command()
@click.pass_context
@click.option("--id", "entry_id", required=True, type=int, help="要更新的紀錄 ID")
@click.option("-d", "--date", callback=validate_date, help="新日期")
@click.option("-m", "--meal", callback=validate_meal, help="新餐別")
@click.option("-n", "--name", help="新名稱")
@click.option("-c", "--calories", type=float, callback=validate_nutrition, help="新熱量")
@click.option("-p", "--protein", type=float, callback=validate_nutrition, help="新蛋白質")
@click.option("--carbs", type=float, callback=validate_nutrition, help="新碳水")
@click.option("-f", "--fat", type=float, callback=validate_nutrition, help="新脂肪")
def update(ctx, entry_id, date, meal, name, calories, protein, carbs, fat):
    """更新指定紀錄。僅提供要變更的欄位即可。"""
    vals = (date, meal, name, calories, protein, carbs, fat)
    kwargs = {k: v for k, v in zip(UPDATE_KEYS, vals) if v is not None}
    if not kwargs:
        exit_with_usage(
            ctx,
            "Error: No fields to update. Provide at least one of -d, -m, -n, -c, -p, --carbs, -f",
        )
    updated = storage_update(entry_id, **kwargs)
    if not updated:
        exit_id_not_found()
    click.echo(f"Updated: [{updated['id']}] {updated['name']}")


if __name__ == "__main__":
    cli()
