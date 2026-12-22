# Setup and first edit

Open the repository root in Codex with Python 3.9+ available. Start with one message. The manual commands below are optional.

> Use $studio-architect to set up my media studio. I run a bike shop and want more commuters to come in for repairs.

Codex checks your system first. If setup needs work, it can offer to install or repair the local environment and check again. You can finish the interview while a technical issue is pending. The studio reports production readiness after both the system check and profile approval succeed.

A public website or sample caption is optional. The interviewer asks about missing details, demonstrates a first shot, hooks and a caption, and waits for you to approve the profile. Return later with “Resume my studio interview for River Wheel” or “Update River Wheel’s brand voice.” A saved draft leaves the last confirmed version in use.

Profiles are local to this computer, under `~/.codex-media-studio/profiles/`. Treat that folder as private. Profile IDs identify the reviewed data and do not authenticate a person. Use the confirmed slug on each new job. Existing jobs keep their snapshots. Run `python3 -B tools/test_architect.py` to exercise the profile safeguards in a disposable home.

## Inspect onboarding manually

Run `python3 -B tools/first_run.py` for a read-only JSON report. Add `--profile river-wheel` to check a specific business. The report lists missing fields without printing saved answers. Exit 0 means the system passed. Check production_ready for the selected profile. Exit 1 indicates a system or verification problem.

Add `--prepare` to allow one installation or repair attempt when needed. The helper repeats diagnostics and sends setup logs to stderr. On macOS, `--prepare --with-ffmpeg` also allows Homebrew to install missing media tools. Neither option confirms a profile or starts production.

## iPhone HDR footage

Import original clips as usual. The renderer and cover tool automatically convert supported iPhone HDR footage to SDR BT.709. Conversion happens on selected frames before titles and captions. No separate full-length transcode is required. See [supported color formats and review steps](PRODUCTION.md#iphone-hdr).

## Install and check dependencies

From the repository root, start with Python 3.9+ and a working FFmpeg and ffprobe on PATH. On macOS or Linux, run the following to install Pillow and NumPy into a private .venv for this checkout. Activate it in each new terminal before using the examples.

```sh
python3 -B tools/setup_studio.py install
source .venv/bin/activate
python3 -B tools/setup_studio.py check
```

For a read-only check before installation, run the last command alone. It checks the managed environment if present, otherwise the current interpreter. It checks Python libraries, image and font support, FFmpeg filters and encoders, then verifies a small H.264/AAC clip in memory. A nonzero exit means setup is incomplete.

On macOS with Homebrew already installed, use `python3 -B tools/setup_studio.py install --with-ffmpeg` to explicitly allow a Homebrew installation if either media utility is absent. The ordinary install command never runs Homebrew. Python and Homebrew themselves are prerequisites for this option. No models, credentials or business profiles are installed. Optional speech verification has separate [requirements](LAUNCH_FEATURES.md).

The installer requires compatible binary packages and may need internet access. It refuses to take over an unrelated .venv. Keep .venv out of distribution archives.

## Repair dependencies

If a check reports a missing or broken Python environment, close running studio jobs and run this from the checkout with a working Python 3.9+ interpreter.

```sh
python3 -B tools/setup_studio.py repair
```

Repair checks the media tools first. A healthy managed environment stays in place. For a missing or broken one, repair builds a fresh .venv with the studio requirements, checks the interpreter location, exercises Pillow and NumPy and runs pip check. Downloads may require internet access. Extra packages and custom versions are not carried over. Reactivate the environment after a rebuild.

The prior managed folder is retained under .studio-recovery-*/previous. On a caught installation or verification failure, repair moves the incomplete environment to failed and restores the previous folder if present. A forced shutdown can interrupt restoration. If .venv is absent, rename the reported previous folder back to .venv before retrying. Keep recovery folders private and out of releases. Unrelated environments and symlinked targets are refused.

On macOS with Homebrew, add `--with-ffmpeg` to allow installation of missing media tools. Existing incompatible FFmpeg builds require manual correction on PATH. Homebrew changes are outside Python rollback. Repair does not install Python, speech models or hardware drivers. Checks and diagnostics never initiate repair.

## Check system capabilities

Run from the studio folder with the environment above. The second example asks for a 10 GiB free-space minimum for this run only. Choose the amount your project needs.

```sh
python3 -B tools/diagnostics.py
python3 -B tools/diagnostics.py --json --min-free-gib 10
```

The report checks CPU architecture, available CPU details, installed memory, free space on the job volume, directory permissions, media tools and Python libraries. If the jobs directory is absent, it checks the nearest existing parent without creating folders. Permission checks are estimates. The report omits the computer name, user paths and device identifiers.

The encoder test generates twelve 1080×1920 frames in memory and checks the encoded stream with ffprobe. It tests libx264 and selected available hardware backends, including VideoToolbox on macOS. This is a short compatibility check. It does not benchmark speed or change the renderer. An optional accelerator failure, unavailable CPU details or missing speech model does not fail the base check. The transcription check only inspects local files and command availability. No media, packages or models are downloaded.

Exit 0 means the standard software, media and storage checks passed. Exit 1 indicates an unmet requirement. Validated on macOS with Apple silicon. Other hardware paths still need on-device testing.

## Test the production package

After setup, use an installed TrueType font that you have permission to use. This example uses a common macOS font. Change the path if needed and choose an unused job name on each run.

```sh
J="$HOME/Movies/reels/$(date +%Y%m%d)-print-demo"
FONT="/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf"
python3 -B tools/test_production.py "$J" "$FONT"
```

The test generates a chart and a tone, checks the timing of a title across two shots and verifies the delivery hashes. The tone is intentional. Start playback at low volume. Look in `$J/delivery/proof-check/` for the video, cover, caption and manifest. The generated source MP4 sits beside the job for inspection.

## Test revisions and start a real edit

Run these from the repository root, choosing unused dated job names. Create the parent folder first if needed with `mkdir -p "$HOME/Movies/reels"`. The smoke test creates a private 2.5-second synthetic example and four review revisions.

```sh
python3 -B tools/test_launch.py
python3 -B tools/test_launch.py --smoke "$HOME/Movies/reels/$(date +%Y%m%d)-revision-demo"
python3 -B tools/reel.py status "$HOME/Movies/reels/$(date +%Y%m%d)-revision-demo"
```

For a confirmed business, replace river-wheel with your profile slug. Omit --profile to use the generic defaults. The example settings in templates show the supported fields. Use a fresh job under ~/Movies/reels. Start with a vertical SDR clip at least three seconds long.

```sh
J="$HOME/Movies/reels/$(date +%Y%m%d)-first-edit"
python3 -B tools/intake.py --profile river-wheel "$J" /path/to/video.mp4
```

In project/timeline.json set cuts to `[{"source":"s001","frames":[0,90]}]` for the first three seconds. Each cut uses source frames at 30 fps and excludes the end. Inspect the center crop. Optional transparent 1080×1920 PNG overlays go in scenes.json or captions.json as `{"path":"work/title.png","frames":[0,45]}` in the overlays array. Set the dialogue reference and audio as described in [the workflow](LAUNCH_FEATURES.md).

```sh
python3 -B tools/reel.py status "$J"
python3 -B tools/reel.py render "$J"
```

Review project/revisions/r0001/review.mp4 and checks.json. Change only the working plan and use new filenames for new assets. A changed plan creates a new revision. A failed QC exit still retains review evidence. Use one renderer per job. No uploads or account connections are required.

See [Reel Kit attribution and license](../THIRD_PARTY_NOTICES.md).
