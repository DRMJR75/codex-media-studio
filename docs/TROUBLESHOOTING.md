# Troubleshooting

Run commands from the folder containing `AGENTS.md`. Keep existing footage and earlier revisions intact.

| Symptom | First check |
| --- | --- |
| Codex cannot find a skill | Open the extracted project root. Check that `.agents/skills/delivery/SKILL.md` exists. Ask Codex to read a specific file from the [skill directory](PRODUCTION.md#included-skills). |
| Setup stops mid-interview | Run `python3 -B tools/first_run.py --profile river-wheel` with your slug. You can finish a draft while resolving a dependency. |
| FFmpeg is missing or a filter fails | Run `python3 -B tools/setup_studio.py check`. Confirm that ffmpeg and ffprobe are on PATH. Use a build with libx264, AAC, lut3d, setparams and sidedata. See [setup](SETUP.md#install-and-check-dependencies). |
| Python cannot import PIL or NumPy | Activate the project environment with `source .venv/bin/activate` on macOS or Linux. If the managed environment is damaged, follow [repair](SETUP.md#repair-dependencies). |
| The system reports a storage issue | Run `python3 -B tools/diagnostics.py`. Check available space and local write access under `~/Movies/reels`. |
| The image looks washed out | Inspect the source transfer tags and the color plan in `render.json`. Avoid a second LUT. Read [iPhone HDR](PRODUCTION.md#iphone-hdr) for supported inputs. |
| A revision has the wrong music timing | Regenerate aligned stems with new names after changing cuts, even if the total duration stayed the same. |
| Speech is unchecked | Supply the retained words and configure [local transcription](LAUNCH_FEATURES.md). Listen for missing or damaged words. Use `false` only for confirmed non-speech material. |
| The review fails verification | Open the revision’s `review.json` and `checks.json`. Fix the working plan and render again. Keep the failed review as evidence. |
| The delivery name already exists | Choose a new slug such as `flat-fix-v2`. Check the selected revision before packaging. |

## Embedded metadata

A camera file can carry location or creator details. New renders disable automatic metadata and chapter copying at the final mux. Packaging also screens for common private video tags, JPEG comments and extra application segments.

- **Video** — Re-render older jobs with the current renderer and review the new revision. If a tag persists, keep the file private and investigate its source.
- **Cover** — Export a separate sRGB JPEG with metadata disabled. The conservative check can also reject an embedded ICC profile. Compare the colors and framing, then select the new file explicitly.

Never attach a whole job to a public issue. Share a short, redacted error and steps using synthetic inputs. [Return to the quick start](../README.md#quick-start).
