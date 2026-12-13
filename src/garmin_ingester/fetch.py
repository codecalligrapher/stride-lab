import json
import os
import tempfile
import time
from datetime import date, timedelta
from pathlib import Path

import httpx
from dotenv import load_dotenv

BASE_URL = "https://personal.connectapi.garmin.com"
TOKEN_PATH = "/personalapitoken-service/personal-api/personal-api-key/token"
ACTIVITIES_PATH = "/activitylist-service/activities/search/activities"
KEY_NAME = "GARMIN_PERSONAL_API_KEY"

TOKEN_FILE = Path(os.environ.get("TOKEN_CACHE", "data/.token_cache.json"))
TOKEN_MAX_AGE = 20 * 3600  # Garmin tokens last ~24h; refresh early

load_dotenv(".env.local")  # no-op in k8s, where the key comes from a Secret env var

_cache: dict | None = None


def _load() -> dict | None:
    try:
        c = json.loads(TOKEN_FILE.read_text(encoding="utf-8"))
        return c if isinstance(c.get("as_at"), (int, float)) else None
    except OSError, ValueError, AttributeError:
        return None


def _save(c: dict) -> None:
    TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(
        dir=TOKEN_FILE.parent
    )  # same FS -> os.replace is an atomic rename(2); mode 0600
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(c, f)
    os.replace(tmp, TOKEN_FILE)


async def get_token(client: httpx.AsyncClient) -> str:
    global _cache
    _cache = _cache or _load()
    if _cache is None or time.time() - _cache["as_at"] > TOKEN_MAX_AGE:
        r = await client.post(
            TOKEN_PATH, headers={"Authorization": f"ApiKey {os.environ[KEY_NAME]}"}
        )
        _cache = {"token": r.raise_for_status().text, "as_at": time.time()}
        _save(_cache)
    return _cache["token"]


class API:
    def __init__(self, client: httpx.AsyncClient, token: str):
        self.client, self.token, self.calls = client, token, 0

    @classmethod
    async def open(cls) -> "API":
        client = httpx.AsyncClient(base_url=BASE_URL, timeout=30)
        return cls(client, await get_token(client))

    async def aclose(self) -> None:
        await self.client.aclose()

    async def get(self, path: str, params: dict | None = None):
        self.calls += 1
        r = await self.client.get(
            path, params=params, headers={"Authorization": f"Bearer {self.token}"}
        )
        return r.raise_for_status().json()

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
        # VO2max estimate on each day it changed (the activity list leaves it out)
        return self.get(f"/metrics-service/metrics/maxmet/daily/{s}/{e}")

    async def pull_activities(self, cutoff: str, page_size: int = 100) -> list[dict]:
        """Newest-first pages; stop at the first activity older than cutoff (YYYY-MM-DD, GMT)."""
        out, start = [], 0
        while True:
            page = await self.get(ACTIVITIES_PATH, {"start": start, "limit": page_size})
            for a in page:
                if a["startTimeGMT"][:10] < cutoff:
                    return out
                out.append(a)
            if len(page) < page_size:
                return out
            start += len(page)


async def fetch_chunked(
    fetch, start: str, end: str, days: int = 28, wrap: str | None = None
) -> list:
    s, e, out = date.fromisoformat(start), date.fromisoformat(end), []
    while s <= e:
        t = min(s + timedelta(days=days - 1), e)
        res = await fetch(s.isoformat(), t.isoformat())
        out += res[wrap] if wrap else res
        s = t + timedelta(days=1)
    return out
