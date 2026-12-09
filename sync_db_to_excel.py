"""Synchronize public matches, goals and players tables into the workbook."""
from __future__ import annotations

import json
import shutil
from copy import copy
from datetime import datetime, timezone
from pathlib import Path

import openpyxl
import psycopg

from sync_excel_to_db import WORKBOOK, database_url

ROOT = WORKBOOK.parent
TABLES = (
    ("teams", "TEAM_ID"),
    ("matches", "MATCH_ID"),
    ("managers", "MANAGER_ID"),
    ("ucl_season_winners", "season_id"),
    ("goals", "GOAL_ID"),
    ("players", "PLAYER_ID"),
)


def key(value: object) -> str:
    return "" if value is None else str(value).strip()


def fetch_table(cur: psycopg.Cursor, table: str) -> tuple[list[str], list[tuple[object, ...]]]:
    cur.execute(f'SELECT * FROM public."{table}"')
    columns = [column.name for column in cur.description]
    return columns, cur.fetchall()


def copy_row_style(sheet, source_row: int, target_row: int) -> None:
    for column in range(1, sheet.max_column + 1):
        source = sheet.cell(source_row, column)
        target = sheet.cell(target_row, column)
        if source.has_style:
            target._style = copy(source._style)
        if source.number_format:
            target.number_format = source.number_format
        if source.alignment:
            target.alignment = copy(source.alignment)
        if source.protection:
            target.protection = copy(source.protection)


def sync_sheet(sheet, columns: list[str], rows: list[tuple[object, ...]], key_column: str) -> dict[str, int]:
    headers = {str(sheet.cell(1, column).value).strip(): column for column in range(1, sheet.max_column + 1) if sheet.cell(1, column).value is not None}
    if key_column not in headers:
        raise ValueError(f"{sheet.title} is missing {key_column}")
    missing_columns = [column for column in columns if column not in headers]
    if missing_columns:
        raise ValueError(f"{sheet.title} is missing database columns: {missing_columns}")

    key_index = columns.index(key_column)
    database_keys = {key(row[key_index]) for row in rows}
    existing: dict[str, int] = {}
    for row_number in range(2, sheet.max_row + 1):
        row_key = key(sheet.cell(row_number, headers[key_column]).value)
        if row_key:
            if row_key in existing:
                raise ValueError(f"Duplicate {key_column} in Excel: {row_key}")
            existing[row_key] = row_number

    updated = 0
    inserted = 0
    for row in rows:
        row_key = key(row[key_index])
        if not row_key:
            raise ValueError(f"Blank {key_column} in database")
        row_number = existing.get(row_key)
        if row_number is None:
            row_number = sheet.max_row + 1
            if row_number > 2:
                copy_row_style(sheet, row_number - 1, row_number)
            existing[row_key] = row_number
            inserted += 1
        else:
            updated += 1
        for index, column in enumerate(columns):
            sheet.cell(row_number, headers[column]).value = row[index]

    # Keep the workbook an exact mirror of the database: remove stale rows
    # that are no longer present in the source table (for example, merged
    # duplicate players).
    deleted = 0
    for row_number in range(sheet.max_row, 1, -1):
        row_key = key(sheet.cell(row_number, headers[key_column]).value)
        if row_key and row_key not in database_keys:
            sheet.delete_rows(row_number, 1)
            deleted += 1

    return {
        "database_rows": len(rows),
        "updated": updated,
        "inserted": inserted,
        "deleted": deleted,
        "excel_rows_after": len(database_keys),
    }


def run() -> dict[str, object]:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    backup = ROOT / "excel_nusxalar" / f"UEFA Champions League 2015-2027_before_db_sync_{stamp}.xlsx"
    pending = ROOT / f"{WORKBOOK.stem}.db_sync_{stamp}.pending.xlsx"
    with psycopg.connect(database_url(), connect_timeout=20, options="-c default_transaction_read_only=on") as connection:
        with connection.cursor() as cur:
            tables = {table: fetch_table(cur, table) for table, _ in TABLES}

    shutil.copy2(WORKBOOK, backup)
    book = openpyxl.load_workbook(WORKBOOK, keep_links=True)
    report: dict[str, object] = {"workbook": WORKBOOK.name, "backup": str(backup.relative_to(ROOT)), "tables": {}}
    for table, key_column in TABLES:
        sheet = next((sheet for sheet in book.worksheets if sheet.title.strip().casefold() == table), None)
        if sheet is None:
            raise ValueError(f"Workbook sheet missing: {table}")
        columns, rows = tables[table]
        report["tables"][table] = sync_sheet(sheet, columns, rows, key_column)
    book.save(pending)
    book.close()
    pending.replace(WORKBOOK)

    # Reopen the result to verify the workbook is readable and row counts match DB.
    check = openpyxl.load_workbook(WORKBOOK, read_only=True, data_only=False)
    for table, key_column in TABLES:
        sheet = next(sheet for sheet in check.worksheets if sheet.title.strip().casefold() == table)
        count = sum(1 for row in sheet.iter_rows(min_row=2, values_only=True) if any(value is not None for value in row))
        expected = report["tables"][table]["database_rows"]
        if count != expected:
            raise RuntimeError(f"Verification failed for {table}: {count} != {expected}")
        report["tables"][table]["verified_rows"] = count
    check.close()
    return report


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2, default=str))
