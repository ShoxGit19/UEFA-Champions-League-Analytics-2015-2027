"""Synchronize Excel source tables into PostgreSQL safely.

Excel is the source of truth for the configured tables. The default mode is
dry-run; Railway uses ``--apply`` after deployment. Every apply run is one
transaction and reports inserts, updates and deletes without logging secrets.
"""
from __future__ import annotations

import argparse
import json
import math
import os
from datetime import date, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import psycopg
from psycopg import sql

from goal_descriptions import normalize_goal_description

ROOT = Path(__file__).resolve().parent
WORKBOOK = ROOT / "UEFA Champions League 2015-2027.xlsx"
TABLES = (
    ("goals", "GOAL_ID"),
    ("matches", "MATCH_ID"),
    ("managers", "MANAGER_ID"),
    ("players", "PLAYER_ID"),
)
TEXT_ID_COLUMNS = {"MATCH_ID", "GOAL_ID", "MANAGER_ID", "PLAYER_ID", "PID", "ASSIST", "SEASON_ID"}


def database_url() -> str:
    value = os.getenv("DATABASE_URL") or os.getenv("UEFA_DB_URL")
    if value:
        return value
    env_file = ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, raw = line.split("=", 1)
                if key.strip() in {"DATABASE_URL", "UEFA_DB_URL"}:
                    return raw.strip().strip("\"").strip("'")
    raise RuntimeError("DATABASE_URL or UEFA_DB_URL is required")


def clean(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, float) and math.isnan(value):
        return None
    if pd.isna(value):
        return None
    if isinstance(value, pd.Timestamp):
        return value.to_pydatetime()
    if hasattr(value, "item") and not isinstance(value, (str, bytes)):
        try:
            value = value.item()
        except ValueError:
            pass
    if isinstance(value, str):
        return value.strip() or None
    return value


def key_value(value: Any) -> str:
    value = clean(value)
    return "" if value is None else str(value).strip()


def normalize_column_value(column: str, value: Any) -> Any:
    value = clean(value)
    if column.upper() == "GOAL_DESC":
        return normalize_goal_description(value)
    if value is not None and column.upper() in TEXT_ID_COLUMNS:
        return str(value).strip()
    return value


def load_excel() -> dict[str, pd.DataFrame]:
    book = pd.ExcelFile(WORKBOOK)
    found: dict[str, pd.DataFrame] = {}
    for sheet in book.sheet_names:
        normalized = sheet.strip().casefold()
        if normalized in {name for name, _ in TABLES}:
            frame = pd.read_excel(book, sheet_name=sheet, dtype=object)
            frame = frame.dropna(how="all").copy()
            frame.columns = [str(column).strip() for column in frame.columns]
            found[normalized] = frame
    missing = [name for name, _ in TABLES if name not in found]
    if missing:
        raise ValueError(f"Workbook sheets missing: {', '.join(missing)}")
    return found


def db_columns(cur: psycopg.Cursor[Any], table: str) -> list[str]:
    cur.execute(
        """SELECT column_name FROM information_schema.columns
           WHERE table_schema = 'public' AND table_name = %s
           ORDER BY ordinal_position""",
        (table,),
    )
    columns = [row[0] for row in cur.fetchall()]
    if not columns:
        raise ValueError(f"public.{table} does not exist")
    return columns


def prepare(frame: pd.DataFrame, key: str, columns: list[str]) -> tuple[list[str], dict[str, tuple[Any, ...]]]:
    source = {column.casefold(): column for column in frame.columns}
    if key.casefold() not in source:
        raise ValueError(f"Excel sheet is missing key {key}")
    usable = [column for column in columns if column.casefold() in source]
    if key not in usable:
        usable.append(key)
    rows: dict[str, tuple[Any, ...]] = {}
    for record in frame.to_dict(orient="records"):
        values = tuple(normalize_column_value(column, record.get(source[column.casefold()])) for column in usable)
        key_text = key_value(values[usable.index(key)])
        if not key_text:
            raise ValueError(f"public.{key}: blank key in Excel")
        if key_text in rows:
            raise ValueError(f"public.{key}: duplicate Excel key {key_text}")
        rows[key_text] = values
    return usable, rows


def fetch_db(cur: psycopg.Cursor[Any], table: str, columns: list[str], key: str) -> dict[str, tuple[Any, ...]]:
    query = sql.SQL("SELECT {fields} FROM public.{table}").format(
        fields=sql.SQL(", ").join(map(sql.Identifier, columns)),
        table=sql.Identifier(table),
    )
    cur.execute(query)
    index = columns.index(key)
    result: dict[str, tuple[Any, ...]] = {}
    for row in cur.fetchall():
        key_text = key_value(row[index])
        if key_text:
            result[key_text] = tuple(row)
    return result


def sync_table(cur: psycopg.Cursor[Any], table: str, key: str, frame: pd.DataFrame, apply: bool, *, upsert: bool = True, delete_missing: bool = True) -> dict[str, Any]:
    columns = db_columns(cur, table)
    usable, source_rows = prepare(frame, key, columns)
    db_rows = fetch_db(cur, table, usable, key)
    key_index = usable.index(key)
    inserted = sorted(set(source_rows) - set(db_rows))
    deleted = sorted(set(db_rows) - set(source_rows))
    updated = []
    for item in sorted(set(source_rows) & set(db_rows)):
        if any(clean(source_rows[item][i]) != clean(db_rows[item][i]) for i in range(len(usable))):
            updated.append(item)

    if apply and upsert:
        table_id = sql.Identifier(table)
        if inserted:
            query = sql.SQL("INSERT INTO public.{table} ({fields}) VALUES ({values})").format(
                table=table_id,
                fields=sql.SQL(", ").join(map(sql.Identifier, usable)),
                values=sql.SQL(", ").join(sql.Placeholder() for _ in usable),
            )
            cur.executemany(query, [source_rows[item] for item in inserted])
        non_keys = [column for column in usable if column != key]
        if updated and non_keys:
            query = sql.SQL("UPDATE public.{table} SET {assignments} WHERE {key} = %s").format(
                table=table_id,
                assignments=sql.SQL(", ").join(sql.SQL("{}").format(sql.Identifier(column)) + sql.SQL(" = %s") for column in non_keys),
                key=sql.Identifier(key),
            )
            cur.executemany(query, [tuple(source_rows[item][usable.index(column)] for column in non_keys) + (item,) for item in updated])
    if apply and delete_missing and deleted:
        query = sql.SQL("DELETE FROM public.{table} WHERE {key} = %s").format(table=sql.Identifier(table), key=sql.Identifier(key))
        cur.executemany(query, [(item,) for item in deleted])

    return {"table": table, "excel_rows": len(source_rows), "db_rows": len(db_rows), "inserted": len(inserted), "updated": len(updated), "deleted": len(deleted), "inserted_ids": inserted, "updated_ids": updated, "deleted_ids": deleted}


def run(apply: bool) -> dict[str, Any]:
    frames = load_excel()
    report: dict[str, Any] = {"workbook": WORKBOOK.name, "mode": "apply" if apply else "dry-run", "tables": []}
    with psycopg.connect(database_url()) as connection:
        with connection.cursor() as cur:
            # Upsert parents before children so new referenced rows are valid.
            upsert_order = (("managers", "MANAGER_ID"), ("players", "PLAYER_ID"), ("matches", "MATCH_ID"), ("goals", "GOAL_ID"))
            reports = {
                table: sync_table(cur, table, key, frames[table], apply, upsert=True, delete_missing=False)
                for table, key in upsert_order
            }
            # Delete children before parents so foreign-key dependencies remain valid.
            delete_order = (("goals", "GOAL_ID"), ("matches", "MATCH_ID"), ("players", "PLAYER_ID"), ("managers", "MANAGER_ID"))
            for table, key in delete_order:
                deletion = sync_table(cur, table, key, frames[table], apply, upsert=False, delete_missing=True)
                reports[table]["deleted"] = deletion["deleted"]
                reports[table]["deleted_ids"] = deletion["deleted_ids"]
            report["tables"] = [reports[table] for table, _ in TABLES]
        if apply:
            connection.commit()
        else:
            connection.rollback()
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="commit Excel changes to PostgreSQL")
    parser.add_argument("--report", type=Path, help="write JSON report to this path")
    args = parser.parse_args()
    report = run(args.apply)
    output = json.dumps(report, ensure_ascii=False, indent=2, default=str)
    print(output)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(output + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
