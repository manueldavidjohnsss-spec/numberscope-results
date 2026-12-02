#!/usr/bin/env python3
"""Refresh results.json from the community PCSO results API.

Fetches the last DAYS days, keeps everything already in the file (manual
additions included), and keeps the newest KEEP_DAYS days so the file stays
small. Standard library only.
"""
import json
import re
import sys
import urllib.request
from datetime import date, datetime, timedelta, timezone

API = "https://pcso.johncamara.com/api/v2/results/"
FILE = "results.json"
DAYS = int(sys.argv[1]) if len(sys.argv) > 1 else 7
KEEP_DAYS = 120
GAMES = {
    "6/58 Ultra Lotto": "1-58", "6/55 Grand Lotto": "1-55",
    "6/49 Super Lotto": "1-49", "6/45 Mega Lotto": "1-45",
    "6/42 Lotto": "1-42", "6D Lotto": "6D", "4D Lotto": "4D",
    "3D Lotto": "3D", "2D Lotto": "EZ2",
}
COUNTS = {"1-58": 6, "1-55": 6, "1-49": 6, "1-45": 6, "1-42": 6,
          "6D": 6, "4D": 4, "3D": 3, "EZ2": 2}
MAXES = {"1-58": 58, "1-55": 55, "1-49": 49, "1-45": 45, "1-42": 42,
         "6D": 9, "4D": 9, "3D": 9, "EZ2": 31}
MONTHS = ["january", "february", "march", "april", "may", "june", "july",
          "august", "september", "october", "november", "december"]


def clock(label):
    m = re.fullmatch(r"(\d{1,2}):(\d{2})\s*([AP]M)", label.strip())
    if not m:
        return None
    hour = int(m.group(1)) % 12 + (12 if m.group(3) == "PM" else 0)
    return f"{hour:02d}:{m.group(2)}"


def valid(game, nums):
    if len(nums) != COUNTS[game]:
        return False
    low = 0 if game in ("6D", "4D", "3D") else 1
    if any(n < low or n > MAXES[game] for n in nums):
        return False
    if game.startswith("1-") and len(set(nums)) != len(nums):
        return False
    return True


def fetch_day(day):
    url = f"{API}{MONTHS[day.month - 1]}-{day.day}-{day.year}"
    req = urllib.request.Request(url, headers={"User-Agent": "numberscope-results"})
    with urllib.request.urlopen(req, timeout=90) as resp:
        data = json.load(resp)
    out = []
    for name, fields in (data.get("results") or {}).items():
        game = GAMES.get(name)
        if not game or not isinstance(fields, dict):
            continue
        for label, value in fields.items():
            time = "21:00" if label == "Winning Combination" else clock(label)
            text = str(value).strip()
            if not time or not re.fullmatch(r"\d+(-\d+)+", text):
                continue
            nums = [int(x) for x in text.split("-")]
            if not valid(game, nums):
                continue
            width = 1 if game in ("6D", "4D", "3D") else 2
            out.append({"game": game, "date": day.isoformat(), "time": time,
                        "numbers": " ".join(str(n).zfill(width) for n in nums)})
    return out


def main():
    try:
        with open(FILE) as f:
            current = json.load(f).get("results", [])
    except FileNotFoundError:
        current = []
    merged = {(r["game"], r["date"], r["time"]): r for r in current}
    manila = datetime.now(timezone(timedelta(hours=8))).date()
    fetched = failed = 0
    for offset in range(DAYS - 1, -1, -1):
        day = manila - timedelta(days=offset)
        try:
            rows = fetch_day(day)
        except Exception as error:  # keep going on a bad day
            print(f"{day}: {error}", file=sys.stderr)
            failed += 1
            continue
        for r in rows:
            key = (r["game"], r["date"], r["time"])
            if key not in merged:  # never overwrite a manual entry
                merged[key] = r
                fetched += 1
    cutoff = (manila - timedelta(days=KEEP_DAYS)).isoformat()
    rows = sorted((r for r in merged.values() if r["date"] >= cutoff),
                  key=lambda r: (r["date"], r["time"], r["game"]))
    with open(FILE, "w") as f:
        json.dump({"schema": 1,
                   "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                   "source": "Community PCSO results API (pcso.johncamara.com) plus manual additions",
                   "results": rows}, f, indent=1)
        f.write("\n")
    print(f"{fetched} new rows, {len(rows)} total, {failed} days failed")
    if failed == DAYS:
        sys.exit(1)


if __name__ == "__main__":
    main()
