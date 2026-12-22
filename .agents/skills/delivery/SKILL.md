---
name: delivery
description: Package a verified local video, cover and post caption with checksums. Use for client handoff or review. Publication is a separate step.
---

# Delivery

Resolve the requested revision by name and digest. Read [Reel QC](../reel-qc/SKILL.md) and the manual review record. Check that the cover depicts this edit and the caption contains the correct CTA and credits. Never select by modification time alone.

Run tools/package.py using the exact job, revision, job-relative cover and copy paths, and a new lowercase slug. See docs/PRODUCTION.md. The resulting local package carries review status and hashes. Inspect the manifest and report paths, size and unresolved review items. If asked for an approved final, confirm human checks and the owner's selection of the exact revision separately.

If packaging detects embedded metadata, keep the original private. Follow [the metadata guide](../../../docs/TROUBLESHOOTING.md#embedded-metadata) and recheck the new revision or cover before handoff.

If there is a byte limit, keep the master. Budget bitrate using duration and a safety margin, create a separate derivative, measure actual bytes and repeat QC. Offer the verified smaller copy only if it meets the requested limit.

Preparation is local. A separate request to send must specify the destination and material. Check for previous sends, verify the actual attachment rather than sending a local path, and log the result once. For a requested public post use the optional Publisher workflow. Never infer upload, archive, overwrite or deletion authority from a request to package.
