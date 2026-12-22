# From source to a review package

Open the checkout in Codex. The skill names below are also direct links for environments without automatic discovery. Commands run from the checkout root. Use a new job under your home directory and keep all media there.

## Included skills

| Skill | What it hands to the next step |
| --- | --- |
| [Studio Architect](../.agents/skills/studio-architect/SKILL.md) | Confirmed private business profile |
| [Marketing Strategy](../.agents/skills/marketing-skills/SKILL.md) | Audience, obstacle, proof and action |
| [Viral Hooks](../.agents/skills/viral-hooks/SKILL.md) | Opening shot and caption angle tied to the payoff |
| [Reel Director](../.agents/skills/reel-director/SKILL.md) | Source-backed shot plan and creative intent |
| [Reel Editor](../.agents/skills/reel-editor/SKILL.md) | Frame-accurate JSON edit and versioned review |
| [Motion Graphics](../.agents/skills/motion-graphics/SKILL.md) | Overlay cues and matching cover |
| [Music Director](../.agents/skills/music-director/SKILL.md) | Music choice, permissions and cue sheet |
| [Audio Production](../.agents/skills/audio-production/SKILL.md) | Room noise review and aligned sound |
| [Reel QC](../.agents/skills/reel-qc/SKILL.md) | Revision-specific checks and outstanding issues |
| [Caption Writer](../.agents/skills/caption-writer/SKILL.md) | Platform-ready post copy |
| [Delivery](../.agents/skills/delivery/SKILL.md) | Local review files and manifest |

## Example workflow

Use Python 3.9 or newer, ffmpeg and ffprobe on PATH. Install Pillow 10.4+ and NumPy 1.23.5+ with the [setup helper](SETUP.md#install-and-check-dependencies). Use an environment with those packages installed. Use a permitted TrueType font. Optional transcription setup and stem settings are in [the verification guide](LAUNCH_FEATURES.md).

### 1. Create a job

Start with a vertical SDR or supported HDR clip with audio. For the example below, use an audio track with no speech or provide the retained dialogue in step 4. Replace the example filenames with your own. Use --profile only for a confirmed business. The intake command copies and hashes sources and creates a draft. Check available local storage first.

```sh
J="$HOME/Movies/reels/$(date +%Y%m%d)-print"
python3 -B tools/intake.py "$J" /path/to/print.mp4
python3 -B tools/reel.py status "$J"
```

Read project/reel.json to identify the sources. In project/timeline.json set cuts. This sample uses three seconds from a source lasting at least 3.5 seconds. The last frame of each range is excluded.

```json
{"schema_version":1,"fps":[30,1],"sample_rate":48000,"end_exclusive":true,"cuts":[{"source":"s001","frames":[0,45]},{"source":"s001","frames":[60,105]}]}
```

### iPhone HDR

Intake reports recognized HDR by source ID. The renderer and cover helper probe the actual clip again, apply display rotation and use the same color transform. On mixed timelines only HDR shots receive the transform. Keep the originals and existing source frame numbers. Do not pregrade a supported clip or apply a second LUT.

- Supported inputs have BT.2020 primaries, non-constant luminance matrix, explicit TV or full range and HLG or PQ transfer. Dolby Vision profiles 8.4 and 8.1 use the compatible HLG or PQ base layer. The conversion uses a fixed highlight curve and does not reproduce dynamic Dolby Vision trims.
- Standard SDR and untagged inputs follow the existing path. HEVC and 10-bit alone do not establish HDR. If tags are missing, check the camera settings and picture. Conflicting HDR tags or incompatible Dolby Vision block the affected edit. Supply a verified SDR export as a new input in that case.
- Use FFmpeg with lut3d, sidedata and setparams. The renderer builds temporary color tables in the job, then verifies limited-range BT.709 and yuv420p in the encoded review. Audio stays on its own timeline.
- Check spec.colors in the revision’s render.json. Compare the cover with the same moment in the video. Check skin, whites, bright windows and shadow detail at the joins. Use new filenames to regenerate any earlier covers. Run `python3 -B tools/test_hdr.py` to test the conversion.

### 2. Build a title and cover

```sh
FONT="/path/to/permitted-font.ttf"
python3 -B tools/artwork.py "$J" proof 'Check the colors|before printing' --font "$FONT"
python3 -B tools/artwork.py "$J" cover 'Proof before print' --font "$FONT" --source raw/print.mp4 --frame 22
```

The first command creates work/proof.png. Put the following in project/scenes.json to show it over the cut. The cover is work/cover.jpg. Use --position upper to move the title. Check the subject and all glyphs at actual size. Use separate cue images for timed changes. High-volume kinetic typography or animated compositions need a pre-rendered source.

```json
{"schema_version":1,"overlays":[{"path":"work/proof.png","frames":[10,60]}]}
```

### 3. Choose sound

Leave audio.json unchanged for ordinary camera sound. For speech, inspect the original before using any processing.

```sh
python3 -B tools/dialogue.py "$J/raw/print.mp4" "$J/work/scan"
```

Only if the first source has confirmed speech-free room tone from 0.05 to 0.50 seconds, this example reduces steady noise. Choose a real interval of at least 350 ms. Compare the original channels before relying on a mono mix. The optional --hum frequency is for a measured persistent tone.

```sh
python3 -B tools/dialogue.py "$J/raw/print.mp4" "$J/work/clean" --room 0.05 0.50 --reduction 8
python3 -B tools/stem.py "$J" cleaned --replace s001 work/clean/dialogue.wav
```

Each replacement must begin at the original audio stream start. Other sources keep camera sound. For sources without audio, prepare a full-duration mix separately. With a permitted music file already at work/track.wav, create a bed from a chosen starting second.

```sh
python3 -B tools/stem.py "$J" bed --music work/track.wav --start 0.1
```

For both stems use the following project/audio.json. Set either missing stem to null. Regenerate stems with new names after any timeline change. Inspect the stem receipts and audition levels. Stem creation does not automatically adjust loudness or clear music rights.

```json
{"schema_version":1,"mix":"work/cleaned.wav","music":"work/bed.wav","music_db":-20}
```

### 4. Render and inspect

Set project/verification.json using the independent retained dialogue or false for confirmed non-speech material. Check the exact frame holds. Run the renderer, inspect checks.json, listen through review.mp4, compare the opening and ending and review the cover. Record any exceptions and the SHA-256 in qc. Have the caption writer save the reviewed UTF-8 copy to work/post.txt.

```sh
python3 -B tools/reel.py render "$J"
python3 -B tools/package.py "$J" r0001 proof-check work/cover.jpg work/post.txt
```

Use a clean sRGB JPEG. If the cover or video fails the metadata check, follow [the privacy troubleshooting steps](TROUBLESHOOTING.md#embedded-metadata). Select the actual revision. Each new delivery needs an unused slug. The private delivery/proof-check folder contains MP4, JPEG, TXT and manifest.json. The manifest preserves outstanding review flags. A local review package does not certify human approval. No command above sends anything.

## Optional integrations

These workflows live outside automatic discovery. Ask Codex to read the corresponding linked SKILL.md when needed. No service credentials or vendor client code are bundled.

- [Publisher](../integrations/skills/publisher/SKILL.md) works through an available authorized connector. A connector must support the requested fields. Without one, prepare a manual handoff.
- [Competitive Intelligence](../integrations/skills/competitive-intelligence/SKILL.md) uses permitted public examples or exports. Its Instagram calculator reads CSV from stdin.
- [Performance Analyst](../integrations/skills/performance-analyst/SKILL.md) works with authorized owned insights. Its Instagram cohort calculator reads JSON from stdin.

Use exact script paths relative to the relevant optional skill directory. Never pass credentials through a prompt or an example file.
