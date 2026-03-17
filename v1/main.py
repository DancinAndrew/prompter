#!/usr/bin/env python3
"""DietLog — 飲食紀錄 CLI v1.0"""

import re
import sys
from datetime import datetime

import click

from storage import (
    add as storage_add,
    delete as storage_delete,
    get_working_date,
    list_entries,
    set_working_date,
    summary as storage_summary,
    update as storage_update,
    VALID_MEALS,
)

DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DATE_FMT = "%Y-%m-%d"
MEAL_CHOICES = ["breakfast", "lunch", "dinner", "snack", "drink"]


def _resolve_date(date_val):
    """若 date_val 為 None，使用工作日期或今日。"""
    if date_val:
        return date_val
    return get_working_date() or datetime.now().strftime(DATE_FMT)


def _validate_date(ctx, param, value):
    """檢查日期格式 YYYY-MM-DD 並驗證是否為有效日期。"""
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


def _validate_meal(ctx, param, value):
    """檢查 meal_type 是否在允許清單內。"""
    if value and value not in VALID_MEALS:
        click.echo(
            "Error: Invalid meal type. Allowed: breakfast, lunch, dinner, snack, drink",
            err=True,
        )
        sys.exit(4)
    return value


def _validate_nutrition(ctx, param, value):
    """確保營養數值非負。"""
    if value is not None and value < 0:
        click.echo("Error: Calories, protein, carbs, fat must be non-negative", err=True)
        sys.exit(5)
    return value


@click.group()
def cli():
    """DietLog — 飲食紀錄 CLI。追蹤早午晚餐、宵夜、飲料，記錄熱量與營養素。"""


def _add_interactive():
    """互動模式：逐步輸入各欄位。"""
    default_date = _resolve_date(None)
    date = click.prompt("Date", default=default_date, type=str)
    _validate_date(None, None, date)
    meal = click.prompt("Meal", type=click.Choice(MEAL_CHOICES))
    name = click.prompt("Name")
    calories = click.prompt("Calories", type=float, default=0)
    protein = click.prompt("Protein (g)", type=float, default=0)
    carbs = click.prompt("Carbs (g)", type=float, default=0)
    fat = click.prompt("Fat (g)", type=float, default=0)
    if any(x < 0 for x in (calories, protein, carbs, fat)):
        click.echo("Error: Calories, protein, carbs, fat must be non-negative", err=True)
        sys.exit(5)
    return date, meal, name, calories, protein, carbs, fat


@cli.command()
@click.option("-d", "--date", callback=_validate_date, help="日期 YYYY-MM-DD")
@click.option("-m", "--meal", type=click.Choice(MEAL_CHOICES), help="餐別")
@click.option("-n", "--name", help="飲食項目名稱")
@click.option("-c", "--calories", type=float, callback=_validate_nutrition, help="熱量 kcal")
@click.option("-p", "--protein", type=float, callback=_validate_nutrition, help="蛋白質 g")
@click.option("--carbs", type=float, callback=_validate_nutrition, help="碳水 g")
@click.option("-f", "--fat", type=float, callback=_validate_nutrition, help="脂肪 g")
def add(date, meal, name, calories, protein, carbs, fat):
    """新增一筆飲食紀錄。無參數時進入互動模式；可搭配 -d -m -n -c -p -f 短參數。"""
    if None in (date, meal, name, calories, protein, carbs, fat):
        date, meal, name, calories, protein, carbs, fat = _add_interactive()
    entry = storage_add(date, meal, name, calories, protein, carbs, fat)
    click.echo(f"Added: [{entry['id']}] {entry['name']}")


@cli.command("list")
@click.option("-d", "--date", callback=_validate_date, default=None, help="篩選日期（預設：工作日期或今日）")
@click.option(
    "--meal",
    type=click.Choice(MEAL_CHOICES),
    default=None,
    help="篩選餐別",
)
@click.option("--all", "all_entries", is_flag=True, help="顯示全部紀錄")
def list_cmd(date, meal, all_entries):
    """列出飲食紀錄。未指定日期則用工作日期或今日；--all 顯示全部。"""
    date = _resolve_date(date) if not all_entries else None
    entries = list_entries(date=date, meal_type=meal, all_entries=all_entries)
    if not entries:
        click.echo("No entries found.")
        return
    fmt = "{:>4} {:>10} {:>10} {:20} {:>8} {:>8} {:>8} {:>8}"
    click.echo(fmt.format("ID", "Date", "Meal", "Name", "Cal", "P", "C", "F"))
    click.echo("-" * 88)
    for e in entries:
        click.echo(
            fmt.format(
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


@cli.command()
@click.option("--id", "entry_id", required=True, type=int, help="要刪除的紀錄 ID")
def delete(entry_id):
    """依 ID 刪除指定紀錄。"""
    removed = storage_delete(entry_id)
    if not removed:
        click.echo("Error: ID not found", err=True)
        sys.exit(1)
    click.echo(f"Deleted: [{removed['id']}]")


@cli.command()
@click.option("-d", "--date", callback=_validate_date, default=None, help="彙總日期（預設：工作日期或今日）")
def summary(date):
    """顯示指定日期的熱量與營養彙總。"""
    date = _resolve_date(date)
    s = storage_summary(date)
    click.echo(f"Summary for {date}")
    click.echo("-" * 40)
    click.echo(f"Total calories: {s['calories']:.0f} kcal")
    click.echo(f"Total protein:  {s['protein']:.0f} g")
    click.echo(f"Total carbs:   {s['carbs']:.0f} g")
    click.echo(f"Total fat:     {s['fat']:.0f} g")
    click.echo(f"Entries:       {s['count']}")


@cli.command()
@click.argument("date", required=False, default=None)
def use(date):
    """切換工作日期。不帶參數時顯示目前工作日期。"""
    if date:
        _validate_date(None, None, date)
        set_working_date(date)
        click.echo(f"Working date: {date}")
    else:
        wd = get_working_date()
        click.echo(f"Working date: {wd or datetime.now().strftime(DATE_FMT) + ' (today)'}")


@cli.command()
@click.option("--id", "entry_id", required=True, type=int, help="要更新的紀錄 ID")
@click.option("-d", "--date", callback=_validate_date, help="新日期")
@click.option("-m", "--meal", type=click.Choice(MEAL_CHOICES), help="新餐別")
@click.option("-n", "--name", help="新名稱")
@click.option("-c", "--calories", type=float, callback=_validate_nutrition, help="新熱量")
@click.option("-p", "--protein", type=float, callback=_validate_nutrition, help="新蛋白質")
@click.option("--carbs", type=float, callback=_validate_nutrition, help="新碳水")
@click.option("-f", "--fat", type=float, callback=_validate_nutrition, help="新脂肪")
def update(entry_id, date, meal, name, calories, protein, carbs, fat):
    """更新指定紀錄。僅提供要變更的欄位即可。"""
    kwargs = {k: v for k, v in [
        ("date", date), ("meal_type", meal), ("name", name),
        ("calories", calories), ("protein", protein), ("carbs", carbs), ("fat", fat),
    ] if v is not None}
    if not kwargs:
        click.echo("Error: At least one field to update required", err=True)
        sys.exit(2)
    updated = storage_update(entry_id, **kwargs)
    if not updated:
        click.echo("Error: ID not found", err=True)
        sys.exit(1)
    click.echo(f"Updated: [{updated['id']}] {updated['name']}")


if __name__ == "__main__":
    cli()
