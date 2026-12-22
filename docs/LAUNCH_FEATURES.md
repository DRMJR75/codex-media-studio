# Audio revisions, profiles and verification

## Settings

Intake copies the resolved business defaults to project/business.json. Treat this file as a frozen job input. A change to the studio business.json applies to future intake only. Missing business settings in older jobs use neutral defaults. Resolution order from lowest to highest is built-in defaults, job business.json, project/overrides.json, then explicit gain values in project/audio.json. Remove an explicit gain key to inherit again. Unknown keys and invalid ranges fail validation.

Example project/overrides.json

```json
{"brand":{"voice":"Short, friendly coaching"},"audio":{"music_db":-21},"qc":{"freeze_seconds":1.2,"sync_ms":40}}
```

Use brand.name, voice, primary and accent when writing copy or generating new artwork. Existing rendered PNGs retain their original colors. Save new artwork as a new asset. A revision stores its business settings, overrides, verification plan and resolved.json. The revision audio.json includes resolved gains.

## Independent audio

Keep dialogue and backing music in separate aligned 48 kHz stereo WAVs. Both must span the full edit including cards. One frame at 30 fps is 1,600 samples per channel. In project/audio.json use

```json
{"schema_version":1,"mix":"work/dialogue-v2.wav","music":"work/bed-v1.wav"}
```

Set mix to null to use camera audio. Set music to null for a complete premix or voice alone. Avoid adding music to an already scored mix. gain_db controls the main track. music_db controls the bed. Sum levels conservatively and review peaks. A stem change rebuilds the sound and remuxes the picture. For a timeline revision realign external stems even if duration is unchanged. This tool verifies length and cannot infer editorial intent.

## Verification

Before rendering, put the exact **retained spoken words**, including repetitions, into project/verification.json. Build that reference from the source transcript and edit decisions independently of the final encode. Do not use shortened display captions. List only known intentional still frame intervals in output coordinates with exclusive ends.

```json
{"expected":"Find time for a workout this week.","holds":[[180,246]]}
```

Use false only for confirmed non-speech work. Null reports unchecked. Local mlx_whisper needs a preinstalled model. Set STUDIO_WHISPER_MODEL to the local model directory or provide a single cached mlx-community Whisper large v3 turbo snapshot. No cloud fallback. Missing transcription is flagged. After installing a model or resolving an issue, use `python3 reel.py recheck "$J"` to rerun verification while retaining verified track caches.

Each revision's checks.json reports missing, substituted and added words with context, freeze ranges, frame count, decoded presentation timestamps, sound format, duration and start/end drift. The detector defaults to one second below −55 dB frame difference. Intentional holds remain visible in the report. Review all flagged intervals. Technical timing failures block the render's technical pass. A speech or freeze flag requires investigation even when technical QC passes. Listen through the encoded mix, compare speech against the original and check lip sync. A detector can miss a short glitch or mishear a name. Nothing here authorizes publishing.
