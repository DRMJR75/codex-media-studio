![Codex Media Studio — from camera roll to first cut](docs/studio.svg)

# Codex Media Studio

Turn a folder of clips into a **vertical video, matching cover and social caption** with Codex. Describe the story in plain language. The studio saves the cuts, audio settings and review results so you can come back tomorrow and change just the music.

Built by **Donnie McDaniel** on [Reel Kit](https://github.com/donnfelker/reel-kit) by **[Donn Felker](https://github.com/donnfelker)**. Donn’s work for Claude shaped the JSON timeline, independent audio revisions and speech checks in this Codex workflow.

[Quick start](#quick-start) · [Example edit](#a-first-cut-in-three-messages) · [11 skills](docs/PRODUCTION.md#included-skills) · [Troubleshooting](docs/TROUBLESHOOTING.md) · [Release notes](CHANGELOG.md)

## Quick start

**Beta preview** · Tested on Apple silicon with macOS. Other platforms remain unverified.

1. Download the repository ZIP and extract it, or use a clean checkout. Open the folder containing `AGENTS.md` in Codex. Keep the hidden `.agents` folder with it.
2. Start with Python 3.9 or newer. Rendering needs FFmpeg and ffprobe. The [setup helper](docs/SETUP.md) checks them and can install Pillow and NumPy in this project’s own environment. On macOS it can also install missing FFmpeg through an existing Homebrew installation with your permission.
3. Paste this into Codex and swap in your business and audience.

> Use $studio-architect to set up my media studio. I run a bike shop called River Wheel and want to reach people who ride to work. Check my setup, then ask me for the details you still need.

The interview gives you a sample opening, two hooks and a caption before you approve a profile. You can pause and come back. For a one-off edit, ask for generic defaults and skip the interview.

**Using Instagram music?** Ask for [three native song choices](docs/INSTAGRAM_MUSIC.md). Review the previews and choose by number before publishing. You can try the selection step offline with fictional data.

**Want to try it without personal footage?** The [local demo](docs/SETUP.md#test-the-production-package) generates a test chart and tone, cuts a three-second video, adds a timed title and packages the result. No social account is needed.

## A first cut in three messages

The fictional River Wheel shop has three phone clips of a flat repair. Supply your own clips and their local paths when trying this example.

**1 · Find the opening**

> Use $reel-director with the River Wheel profile. Review these clips. Start with the bubbles that show the leak, then show the patch and the wheel spinning. Give me a 15-second cut if the footage supports it.

**2 · Make the review package**

> Keep the sound of the pump. Use “Where’s the leak?” on the cover. Write a short caption for a commuter who needs the bike for the ride home. Check the cut and prepare the files for local review.

**3 · Revise just the soundtrack**

> Keep the picture and workshop sounds. Add the instrumental I supplied under the last shot. Save a new revision and verify the picture is unchanged.

Here’s a sample caption for a shop that accepts morning drop-offs.

> That little trail of bubbles is where your ride home went flat. Bring your bike to the service desk before work so we can take a look.

## What you get

| File | What to review |
| --- | --- |
| `flat-fix.mp4` | 1080 × 1920 H.264 video, 30 fps and stereo AAC |
| `flat-fix.jpg` | Matching vertical cover and its centered feed crop |
| `flat-fix.txt` | Caption with a single next step |
| `manifest.json` | Revision, file hashes and outstanding review flags |

These example filenames live in `~/Movies/reels/YYYYMMDD-slug/delivery/flat-fix/`. The editable plan and earlier reviews remain in the job’s `project/` folder.

## How an edit moves through the studio

```mermaid
flowchart LR
    A[Clips and brief] --> B[Shot plan]
    B --> C[JSON timeline]
    C --> D[Picture and titles]
    C --> E[Dialogue and music]
    D --> F[Review render]
    E --> F
    F --> G[Checks and human review]
    G --> H[Local package]
```

- **Phone footage** — Supported [HLG and PQ clips](docs/PRODUCTION.md#iphone-hdr) convert to SDR for the video and cover. Mixed timelines keep SDR clips on their usual path.
- **Revisions** — Separate picture and audio tracks let the renderer reuse unchanged work. [Edit settings](docs/LAUNCH_FEATURES.md) override the business defaults for one job.
- **Quality checks** — Review timing, freezes, loudness and sync. Optional local MLX Whisper can compare a spoken cut with an independent transcript. Watch and listen before handoff.

## Privacy and publishing

Keep footage and business profiles outside the repository. The media tools render locally. Check what you share in the Codex conversation and with any external service. The export workflow limits metadata carryover, but visible details, voices and caption text still need your review.

Publishing, competitive research and analytics are [three optional workflows](docs/PRODUCTION.md#optional-integrations). Each needs its own data or authorized service. Preparing a package leaves it on your computer.

## Project guide

[Manual setup](docs/SETUP.md) · [Production walkthrough](docs/PRODUCTION.md) · [Contributing](CONTRIBUTING.md) · [MIT license](LICENSE) · [Upstream credits and notices](THIRD_PARTY_NOTICES.md)

An independent community project for Codex users.
