"""Fetch intraday price bars from Yahoo Finance's chart endpoint.

Usage:
    python -m ect.prices TICKER YYYY-MM-DD [--interval 1m|2m|5m|...] [--out PATH]

Covers the whole trading day in US/Eastern time, 4:00 AM to 8:00 PM, which takes in
pre-market, regular hours and after-hours. With no --interval, it picks the finest
interval Yahoo still keeps for that date: 1m for about 30 days, 2m for about 60 days,
then 60m.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
import urllib.parse
import urllib.request
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
CHART_URL = "https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
FIELDS = ["ts", "time_et", "session", "open", "high", "low", "close", "volume"]

# Approximate history Yahoo keeps for each interval, in days, with a safety margin.
MAX_AGE_DAYS = {"1m": 29, "2m": 59, "5m": 59, "15m": 59, "30m": 59, "60m": 729}


def pick_interval(day: date, today: date | None = None) -> str:
    age = ((today or datetime.now(ET).date()) - day).days
    for iv in ("1m", "2m", "60m"):
        if age <= MAX_AGE_DAYS[iv]:
            return iv
    raise ValueError(f"{day} is {age} days old; Yahoo keeps intraday bars for about 2 years at most")


def day_window(day: date) -> tuple[int, int]:
    start = datetime.combine(day, time(4, 0), ET)
    end = datetime.combine(day, time(20, 0), ET)
    return int(start.timestamp()), int(end.timestamp())


def build_url(ticker: str, period1: int, period2: int, interval: str) -> str:
    q = urllib.parse.urlencode(
        {"interval": interval, "period1": period1, "period2": period2, "includePrePost": "true"}
    )
    return CHART_URL.format(ticker=urllib.parse.quote(ticker.upper())) + "?" + q


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def session_of(dt: datetime) -> str:
    t = dt.time()
    if t < time(9, 30):
        return "pre"
    if t < time(16, 0):
        return "regular"
    return "post"


def parse_chart(payload: dict) -> list[dict]:
    """Turn Yahoo's chart JSON into a list of bar dicts, skipping empty bars."""
    err = payload.get("chart", {}).get("error")
    if err:
        raise RuntimeError(f"Yahoo error: {err}")
    res = payload["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    bars = []
    for i, ts in enumerate(res.get("timestamp") or []):
        c = q["close"][i]
        if c is None:
            continue
        dt = datetime.fromtimestamp(ts, timezone.utc).astimezone(ET)
        bars.append(
            {
                "ts": ts,
                "time_et": dt.strftime("%Y-%m-%d %H:%M"),
                "session": session_of(dt),
                "open": round(q["open"][i], 4),
                "high": round(q["high"][i], 4),
                "low": round(q["low"][i], 4),
                "close": round(c, 4),
                # Yahoo reports pre- and post-market volume as 0; keep it but don't trust it.
                "volume": q["volume"][i] or 0,
            }
        )
    return bars


def fetch_bars(ticker: str, day: date, interval: str | None = None) -> tuple[str, list[dict]]:
    interval = interval or pick_interval(day)
    p1, p2 = day_window(day)
    return interval, parse_chart(fetch_json(build_url(ticker, p1, p2, interval)))


def write_csv(bars: list[dict], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(bars)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ticker")
    ap.add_argument("day", type=date.fromisoformat)
    ap.add_argument("--interval")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    interval, bars = fetch_bars(a.ticker, a.day, a.interval)
    out = a.out or Path("data") / a.ticker.upper() / a.day.isoformat() / f"prices_{interval}.csv"
    write_csv(bars, out)
    print(f"{len(bars)} {interval} bars -> {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
