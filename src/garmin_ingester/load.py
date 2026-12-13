from psycopg import sql
from psycopg.types.json import Jsonb

# table -> (conflict key, fn(record) -> {column: value}). payload is added automatically.
SPECS = {
    "activities": (
        "activity_id",
        lambda a: {
            "activity_id": a["activityId"],
            "start_time": a["startTimeGMT"] + "+00",
        },
    ),
    "daily_summary": ("calendar_date", lambda d: {"calendar_date": d["calendarDate"]}),
    "hrv": ("calendar_date", lambda h: {"calendar_date": h["calendarDate"]}),
    "sleep": ("calendar_date", lambda n: {"calendar_date": n["calendarDate"]}),
    "vo2max": (
        "calendar_date",
        lambda r: {"calendar_date": (r["generic"] or r["cycling"])["calendarDate"]},
    ),
}


def upsert(conn, table, records):
    if not records:
        return
    key, extract = SPECS[table]
    rows = [
        {**cols, "payload": Jsonb(r)}
        for r in records
        if r and (cols := extract(r))[key] is not None
    ]
    cols = list(rows[0])
    q = sql.SQL(
        "INSERT INTO raw.{t} ({c}) VALUES ({v}) "
        "ON CONFLICT ({k}) DO UPDATE SET {s}, fetched_at = now()"
    ).format(
        t=sql.Identifier(table),
        c=sql.SQL(", ").join(map(sql.Identifier, cols)),
        v=sql.SQL(", ").join(map(sql.Placeholder, cols)),
        k=sql.Identifier(key),
        s=sql.SQL(", ").join(
            sql.SQL("{0} = EXCLUDED.{0}").format(sql.Identifier(c))
            for c in cols
            if c != key
        ),
    )
    with conn.cursor() as cur:
        cur.executemany(q, rows)
