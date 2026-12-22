# Conversation guide

Use the prompts as branches. Keep the conversation proportionate to the business. A solo maker may be ready in two rounds. A multi-location business may need separate voices and routing for different brands.

## Essential answers

- **name, offer** — What do customers call you, and which service or product should the first video feature? If they have several, ask which one should lead. Keep the others as context.
- **audience, obstacle** — Picture one person who would benefit. What do they worry about, misunderstand or keep putting off? Favor a concrete situation over a broad demographic.
- **goal, cta** — What would a useful response look like this month? What single step can a viewer actually take, and where does it lead? Separate a goal such as more consultations from the action of booking one. If no booking path exists, propose a save or a genuine question.
- **voice** — Ask for a phrase they would say to a customer and a phrase they would never use. If examples are available, infer a short voice description and test two versions of the same opening. Ask which sounds more like them.

## Ask when it changes the edit

- **website, market, difference, evidence** — Public homepage, service area, a verifiable distinction and short source notes with dates. No site is required. A remote shop may care more about shipping regions than neighborhoods.
- **speaker, example, avoid, claims** — Who speaks, how they refer to the business, a representative sentence, language to avoid and any review requirements. For regulated work ask who checks claims. For customer footage ask what can be shown.
- **visuals, assets, accessibility** — Existing look, permitted logo versions, fonts, subtitles, contrast, pronunciation and safe framing. Record references rather than copying files. Missing palette? Offer a temporary pair and identify it as provisional. Keep exact hex values in style.brand.primary and style.brand.accent.
- **formats, music** — Preferred platform, video length, energy, speech priorities and music rights. Record preferences even if this renderer only supports vertical 30 fps. Tell the user about format gaps. Leave technical gain and QC defaults alone unless a specific override is requested.
- **channels, reviewer, delivery** — Public handle per brand, approving role, delivery method and export constraints. Keep these in private interview notes. Do not request login credentials. No delivery preference confers authorization.
- **open_questions** — Later decisions and missing assets. Never turn a guess into a confirmed fact.

## Persistence

Use the matching path for the installed studio. The example uses a fictional repair shop. Replace it with the owner's actual answers. All answers are short strings. Partial updates preserve existing fields. Use null to clear a mistaken answer in a new draft.

```sh
python3 -B tools/architect.py list
python3 -B tools/architect.py draft river-wheel <<'JSON'
{
  "answers": {
    "name":"River Wheel",
    "offer":"Same-day flat tire repairs",
    "audience":"People who bike to work",
    "obstacle":"They need the bike for the ride home",
    "goal":"More weekday repair visits",
    "voice":"Plainspoken mechanic, warm and concise",
    "cta":"Bring your bike to the service desk before work",
    "avoid":"Competitive race jargon",
    "open_questions":"Confirm logo artwork"
  },
  "style":{"brand":{"primary":"#183C36","accent":"#FFC247"}}
}
JSON
python3 -B tools/architect.py show river-wheel
```

A useful voice test might pair a close-up of an air leak with “Flat tire before work? Let's get you home.” Compare that with “Hear that hiss? Here's where your tube gave out.” The first emphasizes service and the second teaches a skill. Let the owner choose based on the stated goal.

The helper returns missing fields and a review_id. Once approved substitute the reviewed identifier below. The ID detects changes and cannot establish consent on its own.

```sh
python3 -B tools/architect.py confirm river-wheel --review-id "$REVIEW_ID"
python3 -B tools/architect.py approved river-wheel
```

Profiles live under ~/.codex-media-studio/profiles/SLUG/ in numbered draft and version folders. Treat these as private local files. A correction creates a new version and leaves older records intact. A draft does not replace the last approved version. Do not commit these folders or publish them.

For standalone intake use `python3 -B tools/intake.py --profile river-wheel "$J" "$CLIP"`.
