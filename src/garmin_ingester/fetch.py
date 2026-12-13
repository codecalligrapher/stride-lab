import os
import httpx
import json
from pathlib import Path
from datetime import datetime, date, timedelta
from dotenv import load_dotenv
import asyncio

BASE_URL = "https://personal.connectapi.garmin.com"
TOKEN_PATH = "/personalapitoken-service/personal-api/personal-api-key/token"
ACTIVITIES_PATH = "/activitylist-service/activities/search/activities"
KEY_NAME = "GARMIN_PERSONAL_API_KEY"

ROOT_DATA_PATH = Path("data")

TOKEN_MAX_AGE = 20 * 3600
#
PAUSE = 5
# seconds between calls
TOKEN_FILE = ROOT_DATA_PATH / ".token_cache.json"

PAGE = 20
TIMEOUT_MS = 60_000

load_dotenv(".env.local")


import json, os, tempfile, time
import httpx

_cache: dict | None = None


def _load() -> dict | None:
    try:
        c = json.loads(TOKEN_FILE.read_text(encoding="utf-8"))
        return c if isinstance(c.get("as_at"), (int, float)) else None
    except (
        OSError,
        ValueError,
        AttributeError,
    ):  # missing / corrupt / non-dict / old ISO format
        return None


def _save(c: dict) -> None:
    fd, tmp = tempfile.mkstemp(
        dir=TOKEN_FILE.parent
    )  # same FS → os.replace is atomic rename(2); mode 0600
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(c, f)
    os.replace(tmp, TOKEN_FILE)


async def get_token() -> str:
    global _cache
    _cache = _cache or _load()
    if _cache is None or time.time() - _cache["as_at"] > TOKEN_MAX_AGE:
        r = httpx.post(
            BASE_URL + TOKEN_PATH,
            timeout=30,
            headers={"Authorization": f"ApiKey {os.environ[KEY_NAME]}"},
        )
        _cache = {"token": r.raise_for_status().text, "as_at": time.time()}
        _save(_cache)
    return _cache["token"]


class API:
    token = ""
    calls = 0
    renewed = False

    @classmethod
    async def open(cls):
        api = cls()
        api.token = await get_token()
        api.client = httpx.AsyncClient(base_url=BASE_URL, timeout=30)
        return api

    async def get(self, path: str, params: dict | None = None):
        API.calls += 1
        r = await self.client.get(
            path, params=params, headers={"Authorization": f"Bearer {self.token}"}
        )
        return r.raise_for_status().json()

    async def aclose(self):
        await self.client.aclose()

    def daily(self, s: str, e: str):
        return self.get(
            "/usersummary-service/v2/dailysummaries", {"startDate": s, "endDate": e}
        )

    def sleep(self, s: str, e: str):
        return self.get(
            "/sleep-service/sleep/dailySleepSummariesByDate",
            {"startDate": s, "endDate": e},
        )

    def hrv(self, s: str, e: str):
        return self.get(f"/hrv-service/hrv/daily/{s}/{e}")

    def weight(self, s: str, e: str):
        return self.get(f"/weight-service/weight/range/{s}/{e}")

    def vo2(self, s: str, e: str):
        # Garmin's VO2max estimate on each day it changed (the activity list leaves it out)
        return self.get(f"/metrics-service/metrics/maxmet/daily/{s}/{e}")

    async def pull_activities(
        self, cutoff: str, known: set[str] = frozenset(), page_size: int = 100
    ) -> list[dict]:
        out, start = [], 0
        while True:
            page = await self.get(
                ACTIVITIES_PATH, params={"start": start, "limit": page_size}
            )

            for a in page:
                if a["startTimeLocal"][:10] < cutoff or str(a["activityId"]) in known:
                    return out
                out.append(a)
            if len(page) < page_size:
                return out
            start += len(page)


async def fetch_chunked(fetch, start, end, days=28, wrap=None):
    s, e, out = date.fromisoformat(start), date.fromisoformat(end), []
    while s <= e:
        t = min(s + timedelta(days=days - 1), e)
        res = await fetch(s.isoformat(), t.isoformat())
        out += res[wrap] if wrap else res
        s = t + timedelta(days=1)
    return out


async def sync(name, fetch, key, wrap=None, default="2026-01-01"):
    print(name)
    path = ROOT_DATA_PATH / f"{name}.json"
    raw = (
        json.loads(path.read_text()) if path.exists() else ({wrap: []} if wrap else [])
    )
    old = raw[wrap] if wrap else raw
    start = max((d[:10] for r in old if r and (d := key(r))), default=default)
    res = await fetch_chunked(fetch, start, date.today().isoformat(), wrap=wrap)
    new = [r for r in res if r and key(r)]
    rows = [r for r in old if key(r)[:10] < start] + new
    path.write_text(json.dumps({**raw, wrap: rows} if wrap else rows))


async def main():
    api = await API.open()
    cal = lambda r: r["calendarDate"]
    JOBS = [
        ("sleep", api.sleep, cal, None),
        ("daily", api.daily, cal, "data"),
        ("hrv", api.hrv, cal, "hrvSummaries"),
        ("vo2", api.vo2, lambda r: r["generic"]["calendarDate"], None),
        ("activities", api.pull_activities, lambda r: r["startTimeLocal"], None),
    ]
    for name, fn, key, wrap in JOBS:
        await sync(name, fn, key, wrap)


asyncio.run(main())
