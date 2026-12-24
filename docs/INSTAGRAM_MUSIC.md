# Three music choices for Instagram Reels

Try asking “Use Instagram music for this Reel. Give me three options and wait for my pick.” To reuse this workflow, save that preference in the account’s private production brief. Other destinations and embedded soundtracks keep their own rules.

## Music Director

1. Confirm the intended Instagram account and the creative brief. Use an authorized read-only music search on that account, or have the creator supply current candidates from Instagram. Never assume another account has the same catalog. With [Upload-Post](https://docs.upload-post.com/api/instagram-audio), check for the audio capability and search licensed music by artist, title or mood. Keep trend results separate from keyword results.
2. Check usage history, intended use, distribution rights and duration. Pick three different songs that fit the action or speech. Give each a number, title, artist, Instagram preview link and a short reason tied to a moment in the edit. State whether you listened. If fewer than three qualify, search again or explain the gap and stop. Do not invent choices or count alternate uploads of the same song.
3. Wait for the creator to choose 1, 2 or 3. Keep the list in the displayed order. Never assume the first option wins. Save the selected ID with the revision privately. If the account, song or order changes, present the updated choices again.

## Offline example

The helper reads metadata only. It cannot access a catalog, check rights, play audio, send a file or publish. These IDs are fictional. Use a new folder outside the repository. Run from the repository root.

```sh
J=$(mktemp -d)
python3 - "$J" <<'PY'
from datetime import datetime, timezone
import json, sys
from pathlib import Path
rows = [dict(handle="example", observed=str(datetime.now(timezone.utc).date()),
             audio_type="music", audio_id=str(i), title="Demo " + str(i),
             artist="Example", duration_ms=90000) for i in (501, 502, 503)]
(Path(sys.argv[1]) / "tracks.json").write_text(json.dumps(rows))
PY
python3 tools/music_choices.py "$J/tracks.json" --handle example --seconds 28 --ids 503 501 502 --out "$J/shortlist.json"
```

After the creator picks option 2, resolve it against the same file. In this example the selected ID is 501.

```sh
python3 tools/music_choices.py "$J/shortlist.json" --handle example --seconds 28 --pick 2
```

For live use, supply real verified rows in this format. Use the observation date in UTC and preserve each audio ID as a string. If the date changes, refresh against the same account and keep the same order. Store no credentials or temporary preview URLs.

## Publisher

Keep clean speech or permitted room sound in the export. Do not mix in another music bed or download the platform track. Review the actual delivery file and preserve the original QC and manifest requirements. Use the platform’s editor for precise song placement if the connector lacks that control.

Recheck the chosen ID, title, artist and availability on the target account. Show the proposed levels and exact publishing package. Track selection alone never authorizes a transfer. With explicit publication authorization and a compatible connector, attach the selected audio ID as native Reel music. For Upload-Post use the documented Instagram audio ID and volume fields. If unavailable, stop and offer a manual handoff. Keep ads and cross-platform rights checks separate.
