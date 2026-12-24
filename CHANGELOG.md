# Release notes

## Unreleased

- Music Director and Publisher now wait for a choice from three songs when using native Instagram music. The [offline helper](docs/INSTAGRAM_MUSIC.md) preserves the order and checks account, date, duration and duplicate songs.

## 0.1.0-beta.1 · December 22, 2026

The first preview brings a business interview, editing tools and local review packages together in Codex.

### Try it

Start with the [three-message walkthrough](README.md#a-first-cut-in-three-messages) or run the [synthetic demo](docs/SETUP.md#test-the-production-package). For a previous preview, use a fresh folder. Keep your profiles and jobs in their existing locations outside the checkout.

### Included

- Eleven production skills and three optional integrations for publishing, competitive research and performance analysis.
- Guided setup, system checks, isolated Python dependency repair and resumable business profiles.
- Versioned JSON timelines, separate audio revisions, timed graphics, a vertical cover and caption handoff.
- Automatic SDR conversion for compatible iPhone HDR footage and matching cover frames.
- Checks for timing, loudness, frozen frames and optional transcript differences.

### Changes since the HDR preview

- Video rendering disables automatic transfer of source metadata and chapters. Packaging checks older reviews for common private tags and blocks covers with extra metadata. Re-render older reviews before sharing and recheck exported files.
- A 30,000-unit MP4 movie timescale preserves exact durations for short 30 fps trims.
- The repository ignore rules keep the Delivery skill while excluding private delivery folders.

### Known limits

Testing has focused on Apple silicon and macOS. The default renderer produces 9:16 video at 30 fps with a center crop. Check the framing of landscape shots. Dolby Vision conversion uses supported base layers. Optional speech comparison needs local MLX Whisper and a model. A passing automated report still needs human review.
