"""Summarize one preselected group of owned Instagram Reel snapshots."""
import argparse
from datetime import datetime
import json
import math
import re
from statistics import median
import sys


def timestamp(value):
    value = re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", value)
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.utcoffset() is None:
        raise ValueError("Timezone required")
    return result.timestamp()


def summarize(rows, day=None):
    if not isinstance(rows, list) or not rows or (day is not None and day < 0):
        raise ValueError("Provide a nonempty array and a nonnegative day")
    account = rows[0]["handle"].lower().lstrip("@")
    if not re.fullmatch(r"[a-z0-9_.]+", account):
        raise ValueError("Invalid handle")
    selected = {}
    fields = ("views", "reach", "avg_watch_seconds", "reels_skip_rate",
              "shares", "saves", "likes", "comments", "total_interactions")
    for row in rows:
        code = row["shortcode"]
        metrics = row["metrics"]
        if row["handle"].lower().lstrip("@") != account or metrics.get("media_product_type") != "REELS":
            raise ValueError("Separate accounts and use Reel insights only")
        if not re.fullmatch(r"[A-Za-z0-9_-]+", code):
            raise ValueError("Invalid shortcode")
        age = (timestamp(row["observed"]) - timestamp(row["published"])) / 86400
        if age < 0:
            raise ValueError("Observation precedes publication")
        if day is not None and int(age) != day:
            continue
        if code in selected:
            raise ValueError("Duplicate Reel in cohort")
        clean = {}
        for key in fields:
            value = metrics.get(key)
            if type(value) in (int, float) and math.isfinite(value) and value >= 0:
                if key != "reels_skip_rate" or value <= 100:
                    clean[key] = value
        selected[code] = clean
    result = dict(handle=account, day=day, included=len(selected),
                  excluded=len(rows)-len(selected), metrics={}, per_1000_reached={})
    for key in fields:
        data = {c: m[key] for c, m in selected.items() if key in m}
        info = dict(n=len(data), median=median(data.values()) if data else None)
        if data:
            best = (min if key == "reels_skip_rate" else max)(data.values())
            info.update(best=best, leaders=[c for c in data if data[c] == best])
        result["metrics"][key] = info
    for key in ("shares", "saves", "total_interactions"):
        pairs = [m for m in selected.values() if m.get("reach", 0) > 0 and key in m]
        reach = sum(m["reach"] for m in pairs)
        count = sum(m[key] for m in pairs)
        result["per_1000_reached"][key] = dict(n=len(pairs), count=count if pairs else None,
            summed_post_reach=reach, rate=round(1000*count/reach, 2) if reach else None)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--day", type=int)
    args = parser.parse_args()
    print(json.dumps(summarize(json.load(sys.stdin), args.day), indent=2))

