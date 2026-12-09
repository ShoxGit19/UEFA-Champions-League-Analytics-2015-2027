"""Standardize only public.goals.GOAL_DESC; preview by default, --apply commits."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import psycopg

from goal_descriptions import GOAL_DESCRIPTIONS, normalize_goal_description
from sync_excel_to_db import ROOT, database_url


def run(apply: bool = False) -> dict:
    with psycopg.connect(database_url(), connect_timeout=20) as connection:
        with connection.cursor() as cur:
            cur.execute("SET LOCAL lock_timeout = '15s'")
            if apply:
                cur.execute("LOCK TABLE public.goals IN SHARE ROW EXCLUSIVE MODE")
            else:
                cur.execute("SET TRANSACTION READ ONLY")
            cur.execute('SELECT * FROM public.goals ORDER BY "GOAL_ID"')
            columns = [column.name for column in cur.description]
            before = cur.fetchall()
            key_index = columns.index("GOAL_ID")
            desc_index = columns.index("GOAL_DESC")
            expected = []
            updates = []
            mappings = Counter()
            for row in before:
                old = row[desc_index]
                new = normalize_goal_description(old)
                replacement = list(row)
                replacement[desc_index] = new
                expected.append(tuple(replacement))
                if old != new:
                    updates.append((new, row[key_index], old))
                    mappings[(old, new)] += 1
            report = {
                "mode": "apply" if apply else "dry-run",
                "table": "public.goals",
                "column": "GOAL_DESC",
                "rows": len(before),
                "updated": len(updates),
                "distinct_before": len({row[desc_index] for row in before}),
                "distinct_after": len({row[desc_index] for row in expected}),
                "categories": dict(Counter(row[desc_index] for row in expected).most_common()),
                "mapping": [
                    {"old": old, "new": new, "rows": count}
                    for (old, new), count in mappings.items()
                ],
            }
            if apply and updates:
                directory = ROOT / "reports"
                directory.mkdir(exist_ok=True)
                stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
                backup = directory / f"goals_desc_backup_{stamp}.json"
                with backup.open("x", encoding="utf-8") as handle:
                    json.dump({
                        "table": "public.goals", "column": "GOAL_DESC",
                        "created_at": stamp,
                        "changes": [
                            {"GOAL_ID": key, "old": old, "new": new}
                            for new, key, old in updates
                        ],
                    }, handle, ensure_ascii=False, indent=2, default=str)
                    handle.write("\n")
                cur.executemany(
                    'UPDATE public.goals SET "GOAL_DESC" = %s '
                    'WHERE "GOAL_ID" = %s AND "GOAL_DESC" IS NOT DISTINCT FROM %s',
                    updates,
                )
                if cur.rowcount != len(updates):
                    raise RuntimeError("Updated row count differs; transaction rolled back")
                cur.execute('SELECT * FROM public.goals ORDER BY "GOAL_ID"')
                if cur.fetchall() != expected:
                    raise RuntimeError("Row verification failed; transaction rolled back")
                report["backup"] = str(backup.relative_to(ROOT))
                report["verified_other_columns_unchanged"] = True
            if apply:
                cur.execute('SELECT "GOAL_DESC", count(*) FROM public.goals GROUP BY "GOAL_DESC"')
                actual = dict(cur.fetchall())
                if actual != report["categories"] or not set(actual) <= set(GOAL_DESCRIPTIONS):
                    raise RuntimeError("Category verification failed; transaction rolled back")
        if apply:
            connection.commit()
        else:
            connection.rollback()
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--show-mapping", action="store_true")
    args = parser.parse_args()
    report = run(args.apply)
    if not args.show_mapping:
        report.pop("mapping", None)
    print(json.dumps(report, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
