"""Excel -> PostgreSQL ETL: make the database follow the workbook.

    python excel_to_db.py            # preview, nothing is written
    python excel_to_db.py --apply    # write in one transaction

New rows are inserted, edited cells are updated and rows removed from Excel
are deleted. A row is found by its ID, or by what it describes when the ID
differs, so re-running the script never creates duplicates. A record that is
still referenced (a player with goals, a match with goals) is not deleted.
More than MAX_DELETE deletions at once need --allow-mass-delete.
"""
from __future__ import annotations

import argparse
import re
import unicodedata
from collections import Counter
from datetime import datetime
from typing import Any

import pandas as pd
import psycopg
from psycopg import sql

from goal_descriptions import normalize_goal_description
from sync_excel_to_db import WORKBOOK, clean, database_url

MAX_DELETE = 20


def norm(value: Any) -> str:
    """Compare names ignoring case, accents and extra spaces."""
    text = unicodedata.normalize("NFKD", str(value or ""))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return " ".join(text.casefold().split())


def day(value: Any) -> str:
    return value.date().isoformat() if isinstance(value, datetime) else ""


# Parents come before children. "key" identifies a record without its ID.
# "refs" maps a column to the table its ID points to.
SPECS: list[dict[str, Any]] = [
    {"table": "teams", "id": "TEAM_ID", "prefix": "t", "width": 0,
     "key": lambda r: (norm(r["TEAM_NAME"]),), "refs": {}, "required": ["TEAM_NAME", "COUNTRY"]},  # no country = likely an alias
    {"table": "stadiums", "id": None,
     "key": lambda r: (norm(r["NAME"]),), "refs": {}, "required": ["NAME"]},
    {"table": "players", "id": "PLAYER_ID", "prefix": "ply", "width": 0,
     "key": lambda r: (norm(r["FULL_NAME"]), day(r["DOB"])), "refs": {}, "required": ["FULL_NAME"]},
    {"table": "managers", "id": "MANAGER_ID", "prefix": "mgr", "width": 3,
     "key": lambda r: (norm(r["FIRST_NAME"]), norm(r["LAST_NAME"]), day(r["DOB"])),
     "refs": {"TEAM_ID": "teams"}, "required": ["LAST_NAME"]},
    {"table": "matches", "id": "MATCH_ID", "prefix": "mt", "width": 0,
     # Two clubs meet at most once per season, stage and home side (date may be corrected later).
     "key": lambda r: (r["SEASON_ID"], r["STAGE"], r["HOME_TEAM_ID"], r["AWAY_TEAM_ID"]),
     "refs": {"HOME_TEAM_ID": "teams", "AWAY_TEAM_ID": "teams", "WIN_TEAM_ID": "teams",
              "HOME_MANAGER_ID": "managers", "AWAY_MANAGER_ID": "managers"},
     "required": ["SEASON_ID", "STAGE", "HOME_TEAM_ID", "AWAY_TEAM_ID", "DATE_TIME"]},
    {"table": "goals", "id": "GOAL_ID", "prefix": "gl", "width": 0,
     "key": lambda r: (r["MATCH_ID"], r["PID"], r["DURATION"]),
     "refs": {"MATCH_ID": "matches", "PID": "players", "ASSIST": "players"},
     "required": ["MATCH_ID", "PID", "DURATION"]},
]


def convert(column: str, kind: str, value: Any) -> Any:
    value = clean(value)
    if column == "GOAL_DESC":
        value = normalize_goal_description(value)
    if value is None:
        return None
    if kind == "text":
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        return str(value).strip()
    if kind in ("bigint", "integer"):
        number = float(value)
        if not number.is_integer():
            raise ValueError(f"{column}: '{value}' is not a whole number")
        return int(number)
    if kind == "double precision":
        return float(value)
    if kind.startswith("timestamp"):
        return pd.to_datetime(value).to_pydatetime()
    return value


def same_record(table: str, old: dict, new: dict) -> bool:
    """Is the DB row with this ID the same thing as the Excel row (possibly edited)?
    Guards against a new row typed with an ID that is already taken."""
    def eq(column: str) -> bool:
        return old.get(column) is not None and norm(old.get(column)) == norm(new.get(column))

    if table == "teams":
        return eq("TEAM_NAME") or (eq("COUNTRY") and eq("HOME_STADIUM")) or eq("TEAM_URL")
    if table == "players":
        return eq("FULL_NAME") or (eq("DOB") and (eq("NATIONALITY") or eq("LAST_NAME")))
    if table == "managers":
        return eq("LAST_NAME") or (eq("DOB") and eq("NATIONALITY"))
    if table == "matches":
        return eq("SEASON_ID") and (eq("HOME_TEAM_ID") or eq("AWAY_TEAM_ID"))
    if table == "goals":
        return eq("MATCH_ID") and (eq("PID") or eq("DURATION"))
    return False


def read_db(cur: psycopg.Cursor, table: str) -> tuple[dict[str, str], list[dict]]:
    cur.execute(
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_schema='public' AND table_name=%s ORDER BY ordinal_position", (table,))
    types = dict(cur.fetchall())
    cur.execute(sql.SQL("SELECT * FROM public.{}").format(sql.Identifier(table)))
    names = [d.name for d in cur.description]
    return types, [dict(zip(names, row)) for row in cur.fetchall()]


def plan_table(spec: dict, types: dict, db_rows: list[dict], frame: pd.DataFrame,
               id_maps: dict, known_ids: dict, goal_limit: dict) -> tuple[list[dict], list, list, list[str], int]:
    table, id_col = spec["table"], spec["id"]
    new_rows: list[dict] = []
    updates: list[tuple[Any, dict]] = []  # (key of the DB row, {column: (old, new)})
    seen: set = set()
    columns_in_excel = [c for c in types if c in frame.columns and c != id_col]
    rejected: list[str] = []
    existing = 0

    by_key = {spec["key"](r): r for r in db_rows}
    by_id = {r[id_col]: r for r in db_rows} if id_col else {}
    key_column = id_col or "NAME"
    if key_column not in frame.columns:
        raise ValueError(f"Sheet {table} has no {key_column} column")
    in_excel = {str(clean(v)) for v in frame[key_column] if clean(v) is not None}
    kept = [r for r in db_rows if r[key_column] in in_excel]  # rows not removed from Excel
    used = set(by_id)
    numbers = [int(m.group()) for i in used if i and (m := re.search(r"\d+$", i))]
    next_number = max(numbers, default=0) + 1
    goals_per_match = Counter(r["MATCH_ID"] for r in kept) if table == "goals" else Counter()
    played = {(r[side], day(r["DATE_TIME"])) for r in kept
              for side in ("HOME_TEAM_ID", "AWAY_TEAM_ID")} if table == "matches" else set()

    def reject(line: int, label: Any, reason: str, excel_id: str | None) -> None:
        rejected.append(f"row {line} ({label}): {reason}")
        if excel_id:  # children must not attach to another record that owns this ID
            id_maps[table][excel_id] = f"REJECTED:{excel_id}"

    for line, record in enumerate(frame.to_dict(orient="records"), start=2):
        if all(clean(v) is None for v in record.values()):
            continue
        try:
            row = {c: convert(c, t, record.get(c)) for c, t in types.items()}
        except (ValueError, TypeError) as error:
            rejected.append(f"row {line}: {error}")
            continue
        label = (row.get(id_col) if id_col else row.get("NAME")) or "?"

        # Point references at the IDs the database actually uses.
        for column, parent in spec["refs"].items():
            if row.get(column) is not None:
                row[column] = id_maps[parent].get(row[column], row[column])

        excel_id = row.get(id_col) if id_col else None
        key = spec["key"](row)
        same_id = by_id.get(excel_id)
        # An ID already claimed by an earlier Excel row cannot be claimed again.
        if same_id is not None and excel_id not in seen and same_record(table, same_id, row):
            match = same_id
        else:
            match = by_key.get(key)

        # Already in the database: update it if any cell was edited.
        if match is not None:
            existing += 1
            if id_col and excel_id:
                id_maps[table][excel_id] = match[id_col]
            target = match[id_col] if id_col else match["NAME"]
            # A second Excel row for the same record is a duplicate: skip it.
            if target in seen or any(match is r for r in new_rows):
                continue
            seen.add(target)
            changes = {}
            for column in columns_in_excel:
                old = match.get(column)
                if (None if old == "" else old) != row[column]:
                    changes[column] = (old, row[column])
            if not changes:
                continue
            problems = [f"{c} cannot be emptied" for c in changes
                        if c in spec["required"] and row[c] is None]
            problems += [f"{c}={row[c]} not found in {spec['refs'][c]}" for c in changes
                         if c in spec["refs"] and row[c] is not None
                         and row[c] not in known_ids[spec["refs"][c]]]
            if problems:
                rejected.append(f"row {line} ({label}): {problems[0]}")
            else:
                updates.append((target, changes))
            continue

        # Only new rows are validated.
        missing = [c for c in spec["required"] if row.get(c) is None]
        if missing:
            reject(line, label, f"empty {', '.join(missing)}", excel_id)
            continue
        broken = [f"{c}={row[c]} not found in {parent}" for c, parent in spec["refs"].items()
                  if row.get(c) is not None and row[c] not in known_ids[parent]]
        if broken:
            reject(line, label, broken[0], excel_id)
            continue
        if table == "matches":
            slots = {(row[s], day(row["DATE_TIME"])) for s in ("HOME_TEAM_ID", "AWAY_TEAM_ID")}
            if slots & played:
                reject(line, label, "a team already has a match on this date (possible duplicate)", excel_id)
                continue
            played |= slots

        if table == "goals":
            limit = goal_limit.get(row["MATCH_ID"])
            if limit is not None and goals_per_match[row["MATCH_ID"]] >= limit:
                reject(line, label, f"match {row['MATCH_ID']} already has all {limit} goals", excel_id)
                continue
            goals_per_match[row["MATCH_ID"]] += 1

        if id_col:
            if not excel_id or excel_id in used:
                row[id_col] = f"{spec['prefix']}{next_number:0{spec['width']}d}"
                next_number += 1
            elif m := re.search(r"\d+$", excel_id):
                next_number = max(next_number, int(m.group()) + 1)
            used.add(row[id_col])
            # If an existing record already owns this ID in Excel, its goals/matches stay with it.
            if excel_id and excel_id not in seen:
                id_maps[table][excel_id] = row[id_col]
        by_key[key] = row  # also blocks duplicates inside the workbook
        new_rows.append(row)

    if id_col:
        known_ids[table] = used
    # In the database but no longer in Excel.
    removed = [r[key_column] for r in db_rows
               if r[key_column] not in in_excel and r[key_column] not in seen]
    return new_rows, updates, removed, rejected, existing


def plan_deletes(results: dict) -> tuple[dict[str, list], list[str]]:
    """Children first; keep any record that a surviving row still points to."""
    deletes: dict[str, list] = {}
    blocked: list[str] = []
    surviving: dict[str, list[dict]] = {}
    for spec in reversed(SPECS):
        table, key_column = spec["table"], spec["id"] or "NAME"
        db_rows, new_rows, updates, removed = results[table]
        used = Counter()
        for child in SPECS:
            for column, parent in child["refs"].items():
                if parent == table:
                    used.update(r[column] for r in surviving.get(child["table"], []) if r.get(column))
        deletes[table] = []
        for target in removed:
            if used[target]:
                blocked.append(f"{table} {target}: still used {used[target]} time(s), not deleted")
            else:
                deletes[table].append(target)
        edited = dict(updates)
        gone = set(deletes[table])
        surviving[table] = new_rows + [
            {**r, **{c: v[1] for c, v in edited.get(r[key_column], {}).items()}}
            for r in db_rows if r[key_column] not in gone]
    return deletes, blocked


def run(apply: bool, show: int, allow_mass_delete: bool = False) -> None:
    book = pd.ExcelFile(WORKBOOK)
    id_maps: dict[str, dict] = {s["table"]: {} for s in SPECS}
    known_ids: dict[str, set] = {}
    goal_limit: dict[str, int] = {}
    total = changed = 0
    results: dict[str, tuple] = {}

    with psycopg.connect(database_url(), connect_timeout=20) as connection:
        if not apply:
            connection.read_only = True
        with connection.cursor() as cur:
            if apply:  # only one ETL run at a time
                cur.execute("SELECT pg_advisory_xact_lock(hashtext('ucl_etl'))")
            for spec in SPECS:
                table = spec["table"]
                types, db_rows = read_db(cur, table)
                frame = pd.read_excel(book, sheet_name=table, dtype=object)
                new_rows, updates, removed, rejected, existing = plan_table(
                    spec, types, db_rows, frame, id_maps, known_ids, goal_limit)

                if table == "matches":
                    edited = dict(updates)
                    for r in db_rows + new_rows:
                        change = edited.get(r["MATCH_ID"], {})
                        home = change.get("HOME_TEAM_SCORE", (None, r["HOME_TEAM_SCORE"]))[1]
                        away = change.get("AWAY_TEAM_SCORE", (None, r["AWAY_TEAM_SCORE"]))[1]
                        if home is not None and away is not None:
                            goal_limit[r["MATCH_ID"]] = home + away

                print(f"\n{table}: new {len(new_rows)} | updated {len(updates)} | "
                      f"unchanged {existing - len(updates)} | rejected {len(rejected)}")
                for target, changes in updates[:show]:
                    print(f"   ~ {target}: " + "; ".join(f"{c}: {a} -> {b}" for c, (a, b) in changes.items()))
                for row in new_rows[:show]:
                    print("   +", {k: v for k, v in list(row.items())[:7]})
                for reason in rejected[:show]:
                    print("   !", reason)

                if apply:
                    for target, changes in updates:
                        cur.execute(
                            sql.SQL("UPDATE public.{} SET {} WHERE {} = %s").format(
                                sql.Identifier(table),
                                sql.SQL(", ").join(
                                    sql.SQL("{} = %s").format(sql.Identifier(c)) for c in changes),
                                sql.Identifier(spec["id"] or "NAME")),
                            [new for _, new in changes.values()] + [target])

                if apply and new_rows:
                    columns = list(types)
                    cur.executemany(
                        sql.SQL("INSERT INTO public.{} ({}) VALUES ({})").format(
                            sql.Identifier(table),
                            sql.SQL(", ").join(map(sql.Identifier, columns)),
                            sql.SQL(", ").join(sql.Placeholder() * len(columns))),
                        [[row[c] for c in columns] for row in new_rows])
                total += len(new_rows)
                changed += len(updates)
                results[table] = (db_rows, new_rows, updates, removed)

            deletes, blocked = plan_deletes(results)
            deleted = sum(len(v) for v in deletes.values())
            if deleted or blocked:
                print("\nremoved from Excel:")
                for table, targets in deletes.items():
                    if targets:
                        print(f"   - {table}: {len(targets)} -> {', '.join(map(str, targets[:show]))}")
                for reason in blocked[:show]:
                    print("   !", reason)
            if apply and deleted > MAX_DELETE and not allow_mass_delete:
                raise SystemExit(f"\nSTOPPED, nothing written: {deleted} rows would be deleted "
                                 f"(limit {MAX_DELETE}). If that is intended, add --allow-mass-delete.")
            if apply:
                for spec in reversed(SPECS):  # children before parents
                    for target in deletes[spec["table"]]:
                        cur.execute(
                            sql.SQL("DELETE FROM public.{} WHERE {} = %s").format(
                                sql.Identifier(spec["table"]), sql.Identifier(spec["id"] or "NAME")),
                            [target])
        # Leaving the "with" block commits; any error above rolls everything back.

    if apply:
        print(f"\nDONE. Inserted: {total}, updated: {changed}, deleted: {deleted}")
    else:
        print(f"\nPREVIEW, nothing written. Would insert: {total}, update: {changed}, delete: {deleted}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Make PostgreSQL follow the Excel workbook")
    parser.add_argument("--apply", action="store_true", help="write to the database")
    parser.add_argument("--show", type=int, default=5, help="examples to print per table")
    parser.add_argument("--allow-mass-delete", action="store_true",
                        help=f"allow more than {MAX_DELETE} deletions")
    args = parser.parse_args()
    run(args.apply, args.show, args.allow_mass_delete)
