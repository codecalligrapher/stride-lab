import asyncio
import os
from datetime import date
from pathlib import Path

import psycopg

from garmin_ingester.fetch import API, fetch_chunked
from garmin_ingester.load import upsert

MIGRATIONS = Path(os.environ.get("MIGRATIONS_DIR", "migrations"))
DEFAULT_START = os.environ.get("BACKFILL_FROM", "2026-01-01")

# table -> (high-water-mark SQL, API method name, response wrapper key)
JOBS = {
    "daily_summary": (
        "SELECT max(calendar_date) FROM raw.daily_summary",
        "daily",
        "data",
    ),
    "sleep": ("SELECT max(calendar_date) FROM raw.sleep", "sleep", None),
    "hrv": ("SELECT max(calendar_date) FROM raw.hrv", "hrv", "hrvSummaries"),
    "vo2max": ("SELECT max(calendar_date) FROM raw.vo2max", "vo2", None),
}


def migrate(conn):
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_migrations (name TEXT PRIMARY KEY, applied_at TIMESTAMPTZ DEFAULT now())"
    )
    done = {r[0] for r in conn.execute("SELECT name FROM schema_migrations")}
    for f in sorted(MIGRATIONS.glob("*.sql")):
        if f.name not in done:
            with conn.transaction():
                conn.execute(f.read_text())
                conn.execute(
                    "INSERT INTO schema_migrations (name) VALUES (%s)", (f.name,)
                )
            print(f"migrated {f.name}")


def since(conn, q):
    # re-fetch the last stored day: today's/yesterday's rows are often partial
    d = conn.execute(q).fetchone()[0]
    return d.isoformat() if d else DEFAULT_START


async def run(conn):
    api = await API.open()
    try:
        today = date.today().isoformat()
        for table, (hwm, method, wrap) in JOBS.items():
            rows = await fetch_chunked(
                getattr(api, method), since(conn, hwm), today, wrap=wrap
            )
            rows = [r for r in rows if r]  # API pads with nulls on empty days
            upsert(conn, table, rows)
            print(f"{table}: {len(rows)}")
        start = since(conn, "SELECT max(start_time)::date FROM raw.activities")
        acts = await api.pull_activities(cutoff=start)
        upsert(conn, "activities", acts)
        print(f"activities: {len(acts)}")
    finally:
        await api.aclose()


def main():
    url = os.environ["DATABASE_URL"]
    with psycopg.connect(
        url,
        autocommit=True,
    ) as conn:
        migrate(conn)
    with psycopg.connect(url) as conn:  # whole run is one transaction
        asyncio.run(run(conn))


if __name__ == "__main__":
    main()
