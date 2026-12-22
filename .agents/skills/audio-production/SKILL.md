---
name: audio-production
description: Inspect room noise, prepare natural dialogue, align audio cuts and balance stereo music against speech. Use for choppy audio or a sound-only revision.
---

# Audio Production

Listen to the untreated recording and compare left, right and mono at similar speech levels. Check beginnings, pauses and consonants. A quiet interval can contain breath or speech. Identify repeated narrow peaks across several pauses before treating hum. Keep the original. Use tools/dialogue.py for local analysis or a conservative room-profile pass when NumPy is available. See docs/PRODUCTION.md.

Compare each treatment to the original at matched levels. Reject pumping, metallic tails and clipped syllables. If the signal is weak, try the clearer channel, a narrow filter or softer attenuation before stacking suppression. Never process an entire music mix as dialogue. Genuine damaged words require a supported cut or explicit disclosure. Never invent speech.

Use the shared timeline. For manual stems compensate for stream start offsets and resample to 48 kHz before trimming. Blend retained room handles near joins without shortening the cut. Keep camera sound muted when replacing it. Deliver full-length 48 kHz stereo dialogue and music stems with 1,600 samples per output frame per channel. Set mix and music separately in audio.json. Confirm the source-to-output map on every retime.

Leave headroom for the music bed. Check integrated loudness and true peak after encoding. Listen through the full result, including first word, joins, breaths, music lift and tail. Report residual room sound. If playback is unavailable, mark listening pending.
