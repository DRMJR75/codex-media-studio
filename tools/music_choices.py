"""Build an offline, ordered three-song Instagram ballot. No network or publishing."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re


def shortlist(rows, ids, handle, seconds, today):
    if len(ids) != 3 or len(set(ids)) != 3 or not seconds > 0:
        raise ValueError("Choose three distinct IDs and a positive reel length")
    result, seen = [], set()
    for audio_id in ids:
        if not isinstance(audio_id, str) or not re.fullmatch(r"[0-9]+", audio_id):
            raise ValueError("Keep audio IDs as digit strings")
        matches = [r for r in rows if r["audio_id"] == audio_id]
        if len(matches) != 1:
            raise ValueError("Missing or ambiguous track")
        row = matches[0]
        if (not handle or row["handle"] != handle or row["observed"] != today
                or row["audio_type"] != "music" or type(row["duration_ms"]) is not int
                or row["duration_ms"] < seconds * 1000):
            raise ValueError("Check account, UTC date, music type and duration")
        pair = tuple(" ".join(row[k].split()).casefold() for k in ("artist", "title"))
        if not all(pair) or pair in seen:
            raise ValueError("Use three different songs")
        seen.add(pair)
        entry = {k: row[k] for k in ("handle", "observed", "audio_id", "audio_type",
                                     "title", "artist", "duration_ms", "profile", "ads") if k in row}
        entry["preview"] = "https://www.instagram.com/reels/audio/" + audio_id + "/"
        result.append(entry)
    return result


def selected(rows, pick, handle, seconds, today):
    if type(pick) is not int or pick not in (1, 2, 3):
        raise ValueError("Wait for the creator to choose 1, 2 or 3")
    return shortlist(rows, [r["audio_id"] for r in rows], handle, seconds, today)[pick - 1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--handle", required=True)
    parser.add_argument("--seconds", required=True, type=float)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--ids", nargs=3)
    mode.add_argument("--pick", type=int, choices=[1, 2, 3])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if bool(args.ids) != bool(args.out):
        parser.error("Use --out only when creating the shortlist with --ids")
    try:
        rows = json.loads(args.input.read_text(encoding="utf-8"))
        context = (args.handle, args.seconds, str(datetime.now(timezone.utc).date()))
        if args.ids:
            songs = shortlist(rows, args.ids, *context)
            with args.out.open("x", encoding="utf-8") as f:
                json.dump(songs, f, indent=2)
            for i, song in enumerate(songs, 1):
                print(i, song["title"], "—", song["artist"], song["preview"])
            print("Waiting for a choice. No song selected.")
        else:
            print(json.dumps(selected(rows, args.pick, *context), indent=2))
    except (KeyError, ValueError, TypeError, AttributeError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
