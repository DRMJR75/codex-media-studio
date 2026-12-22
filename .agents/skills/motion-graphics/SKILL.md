---
name: motion-graphics
description: Design branded covers, timed captions, explanatory graphics and end cards for vertical reels. Use for on-screen typography and motion cues.
---

# Motion Graphics

Resolve primary and accent colors from the job business and override files. Check permitted logo variants, font coverage, contrast and user-requested language. If no assets are cleared, use a type-led design with an available permitted font. Keep brand marks intact.

Sketch the hierarchy at phone size. Favor one message per frame, short phrase breaks and one meaningful change. Keep faces, hands, product details and burned-in words uncovered. Inspect the center crop and current platform controls. A calendar can switch from an empty hour to a booked slot using successive PNGs. Use measured times for countdowns and label illustrative data.

Use tools/artwork.py as described in docs/PRODUCTION.md or create original 1080×1920 RGBA PNGs. Place background artwork in scenes.json and subtitle layers in captions.json with output frame ranges. The renderer displays still layers in list order. For continuous animation pre-render the motion in a local source. An overlay cannot extend the timeline. Include the closing hold and audio tail in the edit itself.

For the cover choose a sharp representative frame and a short title that survives a center crop. Save a separate high-quality vertical JPEG. Inspect the first frame, every layer transition and longest line. Record text, font provenance, palette and frame cues with the job.
