---
name: reel-qc
description: Check a specific encoded reel, dialogue, captions and cover for release problems, including missing words, freezes and synchronization.
---

# Reel QC

Identify the exact job and revision. Run tools/reel.py status and reconcile the selected revision against the brief. Inspect render.json, review.json, checks.json, resolved.json and the contact sheets together. Check hashes, 1080×1920 H.264, 30 fps, SDR, stereo AAC, duration, peak and loudness. See docs/LAUNCH_FEATURES.md for threshold behavior.

Compare the retained source wording with the encoded transcript. Listen through the file, especially quiet in-word damage, cuts, ambience, consonants and tail. Transcription can invent words. Distinguish planned omissions from unexpected dropouts. Check actual lip sync and actions. Inspect each unexpected still interval, black flash, subtitle boundary, first shot and ending at frame level. Declare only genuine holds.

For HDR jobs verify spec.colors in render.json and compare the BT.709 review with the cover for skin tone, whites and highlight detail. Check the cover at phone size and center crop. Verify copy, rights evidence, credits and delivery constraints. Record findings with revision, digest, checks performed, unresolved flags and reviewer in a new job qc file. Never convert unavailable listening or uncertain rights into a pass. Use recheck for changed verification inputs.

A failed technical gate blocks handoff as a finished export. Preserve the evidence and return the defect with a timestamp to [Reel Editor](../reel-editor/SKILL.md). If only a review is requested, explicitly label outstanding checks. Recheck every compressed derivative independently.
