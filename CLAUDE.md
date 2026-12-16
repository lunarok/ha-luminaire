# Working on ha-luminaire

Home Assistant custom integration (domain `luminaire`), distributed through HACS.

## Rules

- **Public repository: no personal context.** No person's name, real entity
  id, address, password or key in code, tests, fixtures, screenshots, docs or
  release notes. Use neutral examples ("Kitchen pendant",
  `light.kitchen_pendant_left`).
- **No links to AI chat sessions** in commits, pull requests, releases or docs:
  no `Claude-Session:` trailer and no link to a chat conversation or project.
  Generic lines (a `Co-Authored-By` trailer, a link to public documentation)
  are fine. CI rejects a PR whose title, body or commits break this rule.
- Code and technical identifiers in English. User interface, docs and release
  notes in **English and French**, with the same translation keys in
  `strings.json`, `translations/en.json` and `translations/fr.json`.
- Modern integration: config flow only (no YAML), stable `unique_id`,
  `has_entity_name`, `translation_key` everywhere, diagnostics, repairs,
  translated exceptions. Target the Silver tier of the Integration Quality Scale.

## Pull requests

- Fill both `## English` and `## Français` sections of the PR template: they
  become the release notes.
- Every merged PR ships a release. Do not bump the patch number: the release
  workflow does it on merge. Edit `version` in
  `custom_components/luminaire/manifest.json` only for a minor or major release.
- Merging a PR on `main` commits the version and `CHANGELOG.md` to `main`,
  creates the tag and the GitHub release, and attaches `luminaire.zip`.

## Checks to run locally

```sh
pip install -r requirements_test.txt ruff
ruff check . && ruff format --check .
pytest
python3 scripts/check_translations.py
```
