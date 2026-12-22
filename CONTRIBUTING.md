# Contributing to Codex Media Studio

A useful contribution starts with one edit a creator could reproduce. Describe what you tried, where you got stuck and what the finished cut should look or sound like.

## Choose a starting point

- **Skill or prompt** — Show a fictional brief, the current response and the improved handoff. Update the [skill directory](docs/PRODUCTION.md#included-skills) if a path changes.
- **Renderer or audio** — Include a small generated input and the expected frames, sample counts or metadata. Preserve original media and older revisions.
- **Documentation** — Try the instructions from a clean folder. Mention the platform and the first step that required guessing.

## Keep reports safe to share

Use synthetic inputs. Remove names, usernames, home paths, credentials and private URLs from traces. Keep camera originals, client projects, profile files and production logs outside this repository. Never post sensitive details in a public issue. If a security report needs private evidence, arrange a private channel with the maintainers first.

Keep new artwork and examples original or provide their source and redistribution terms. Preserve [upstream notices](THIRD_PARTY_NOTICES.md). Contributions are intended for distribution under the project's [MIT terms](LICENSE).

## Run the checks

Follow [setup](docs/SETUP.md#install-and-check-dependencies), activate the environment and run from the repository root.

```sh
python3 -B tools/setup_studio.py check
python3 -B -m unittest discover -s tools
python3 -B integrations/skills/performance-analyst/scripts/test_analyze.py
```

For picture, sound, export or timing changes, run the [synthetic package test](docs/SETUP.md#test-the-production-package) and [revision test](docs/SETUP.md#test-revisions-and-start-a-real-edit). Inspect the result at phone size. Include the tests you ran and list anything still unverified.

## Open a pull request

Keep the change focused. Explain the effect on existing jobs, cached renders and private data. Include regression coverage for fixed behavior. Avoid device-specific paths, real account names and optional connectors in the default workflow.
