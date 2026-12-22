"""Read one comparable Instagram Reel sample from CSV stdin. Emit JSON."""
import csv
import json
import re
import sys
from statistics import median
from urllib.parse import urlsplit


def compare(stream):
    rows = csv.DictReader(stream)
    if not set("account url views hook cta".split()).issubset(rows.fieldnames or []):
        raise ValueError("Expected account,url,views,hook,cta")
    groups, seen = {}, set()
    for row in rows:
        account = row["account"].strip().lower().lstrip("@")
        url = urlsplit(row["url"].strip())
        match = re.fullmatch(r"/(?:[\w.]+/)?reel/([\w-]+)/?", url.path)
        if not account or url.hostname not in ("instagram.com", "www.instagram.com") or not match:
            raise ValueError(f"Check account or Reel URL at line {rows.line_num}")
        code = match.group(1)
        if code in seen:
            raise ValueError(f"Duplicate Reel {code}. Keep a single observation.")
        seen.add(code)
        group = groups.setdefault(account, {"missing": 0, "ranked": []})
        value = row["views"].strip()
        if not value:
            group["missing"] += 1
            continue
        if not value.isdecimal():
            raise ValueError(f"Use integer views or blank at line {rows.line_num}")
        group["ranked"].append(dict(url=f"https://www.instagram.com/reel/{code}/",
                                    views=int(value), hook=row["hook"] or None, cta=row["cta"] or None))
    for group in groups.values():
        ranked = group["ranked"]
        ranked.sort(key=lambda r: r["views"], reverse=True)
        base = median(r["views"] for r in ranked) if ranked else None
        group.update(measured=len(ranked), median_views=base)
        if base and len(ranked) >= 5:
            for item in ranked:
                item["times_median"] = round(item["views"] / base, 2)
    return groups


if __name__ == "__main__":
    print(json.dumps(compare(sys.stdin), indent=2, ensure_ascii=False))
