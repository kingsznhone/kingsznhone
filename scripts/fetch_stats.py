"""Fetch public GitHub contribution calendar and profile metrics for kingsznhone.

Uses only Python's standard library. Works both locally and in GitHub Actions
(automatically attaches GITHUB_TOKEN when available to avoid REST rate limits).
"""

from __future__ import annotations

import json
import os
import re
import time
from datetime import date, datetime, timedelta, timezone
from http.client import IncompleteRead
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

USER = "kingsznhone"
OUTPUT = Path(__file__).with_name("stats.json")
DAY = timedelta(days=1)


def fetch(url: str, *, use_token: bool = False, timeout: int = 20) -> str:
    headers = {
        "Accept-Language": "en",
        "User-Agent": f"{USER}-cyber-profile",
    }
    if use_token:
        headers["Accept"] = "application/vnd.github+json"
        token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if token:
            headers["Authorization"] = f"Bearer {token}"

    request = Request(url, headers=headers)
    try:
        with urlopen(request, timeout=timeout) as response:
            return response.read().decode("utf-8")
    except HTTPError as exc:
        if exc.code not in (408, 500, 502, 503, 504) or "Retry-After" in exc.headers:
            raise
    except (URLError, TimeoutError, ConnectionError, IncompleteRead):
        pass
    time.sleep(2)
    with urlopen(request, timeout=timeout) as response:
        return response.read().decode("utf-8")


def parse_contributions(page: str, today: date) -> dict:
    header = re.search(
        r'id="js-contribution-activity-description"[^>]*>\s*([\d,]+)\s+contributions?\s+in the last year',
        page,
    )
    if not header:
        header = re.search(r"([\d,]+)\s+contributions?\s+in the last year", page)

    raw_cells = re.findall(
        r'data-date="([\d-]+)"[^>]*data-level="([0-4])"',
        page,
    )
    day_map: dict[date, int] = {}
    for d_str, lvl_str in raw_cells:
        day_map[date.fromisoformat(d_str)] = int(lvl_str)

    if not header or len(day_map) < 360:
        raise ValueError("Missing or incomplete public contribution calendar")

    total = int(header.group(1).replace(",", ""))
    ordered_dates = sorted(day_map.keys())

    # Current streak from today (or yesterday if today has 0 so far)
    latest = max(ordered_dates)
    anchor = latest if day_map.get(latest, 0) > 0 else latest - DAY
    cur = 0
    cursor = anchor
    while day_map.get(cursor, 0) > 0:
        cur += 1
        cursor -= DAY

    # Longest streak within the rolling calendar window
    longest = 0
    run = 0
    prev: date | None = None
    for d in ordered_dates:
        if day_map[d] > 0:
            run = run + 1 if (prev is not None and d - prev == DAY) else 1
            if run > longest:
                longest = run
        else:
            run = 0
        prev = d

    calendar = [
        {"date": d.isoformat(), "level": day_map[d]}
        for d in ordered_dates
    ]

    # Build weekly intensity (sum of levels per week) for the 8-bit CRT waveform
    weeks: list[int] = []
    if ordered_dates:
        # Align to Sunday-start weeks matching GitHub's grid
        first = ordered_dates[0]
        start_sunday = first - timedelta(days=(first.weekday() + 1) % 7)
        last = ordered_dates[-1]
        cur_day = start_sunday
        while cur_day <= last:
            w_sum = 0
            for offset in range(7):
                w_sum += day_map.get(cur_day + timedelta(days=offset), 0)
            weeks.append(w_sum)
            cur_day += timedelta(days=7)

    return {
        "as_of": latest.isoformat(),
        "contributions": total,
        "current_streak": cur,
        "longest_streak": longest,
        "active_days": sum(1 for v in day_map.values() if v > 0),
        "weekly_intensity": weeks,
        "calendar": calendar,
    }


def fetch_profile_counts() -> dict:
    user_info = json.loads(
        fetch(f"https://api.github.com/users/{USER}", use_token=True)
    )
    stars = 0
    page_num = 1
    while page_num <= 5:
        repos = json.loads(
            fetch(
                f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner&page={page_num}",
                use_token=True,
            )
        )
        if not repos:
            break
        stars += sum(int(r.get("stargazers_count", 0)) for r in repos)
        if len(repos) < 100:
            break
        page_num += 1

    return {
        "public_repos": int(user_info.get("public_repos", 0)),
        "followers": int(user_info.get("followers", 0)),
        "stars": stars,
    }


def collect() -> dict:
    today = datetime.now(timezone.utc).date()
    contrib_html = fetch(f"https://github.com/users/{USER}/contributions")
    data = parse_contributions(contrib_html, today)
    try:
        data.update(fetch_profile_counts())
    except Exception:
        # Fall back to cached counts if API rate-limited locally
        if OUTPUT.exists():
            prev = json.loads(OUTPUT.read_text(encoding="utf-8"))
            for k in ("public_repos", "followers", "stars"):
                data[k] = prev.get(k, 0)
        else:
            data.update({"public_repos": 0, "followers": 0, "stars": 0})
    return data


def main() -> None:
    snapshot = collect()
    with NamedTemporaryFile("w", encoding="utf-8", dir=OUTPUT.parent, delete=False) as tmp:
        json.dump(snapshot, tmp, indent=2)
        tmp.write("\n")
        tmp_path = Path(tmp.name)
    tmp_path.replace(OUTPUT)
    print(
        f"Updated {OUTPUT.name}: {snapshot['contributions']} contribs, "
        f"streak {snapshot['current_streak']}/{snapshot['longest_streak']}, "
        f"{snapshot['public_repos']} repos, {snapshot['stars']} stars "
        f"({len(snapshot['calendar'])} days)"
    )


if __name__ == "__main__":
    main()
