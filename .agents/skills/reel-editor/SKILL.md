---
name: reel-editor
description: Assemble or revise a local 30 fps vertical reel, build JSON cuts, sync overlays and sound, and render a versioned review from a shot plan.
---

# Reel Editor

Read docs/PRODUCTION.md and docs/LAUNCH_FEATURES.md from the checkout. Check the job, source IDs and current revision with reel.py status before editing. Preserve earlier revisions. Probe rotation, transfer function, audio layout and stream offsets. Inspect phone footage for variable frame rate. Use original supported iPhone HDR clips directly. The renderer and cover helper convert HLG and PQ automatically. See docs/PRODUCTION.md for compatibility limits. Confirm the color plan and inspect highlights before handoff. Never double-grade. The default renderer center-crops. Precompose any custom reframing or multi-panel sequence.

Build project/timeline.json from the chosen source spans. Use 30 fps integer frames after normalization. Ends are exclusive. Accumulate output positions from the retained lengths. Cut on movement phases and complete phrases. Protect words, breaths, pauses that change meaning, and the final action. Remove false starts only when meaning survives. Compare the joins at full speed and a frame at a time.

Send output ranges to [Motion Graphics](../motion-graphics/SKILL.md) and the source-to-output map to [Audio Production](../audio-production/SKILL.md). Ask for [Music Director](../music-director/SKILL.md) when scoring. Keep unrelated working files unchanged. Changing an external audio stem should reuse picture. Retiming a cut requires realigning the stems even if total length is unchanged.

Fill project/verification.json from the retained source words. Record construction choices and asset revisions. Render with tools/reel.py and inspect the actual revision directory. A nonzero exit requires diagnosis. Pass the exact review to [Reel QC](../reel-qc/SKILL.md).
