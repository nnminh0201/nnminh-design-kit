# Before/after screenshots when `prototype` edits an existing screen

Date: 2026-12-11 · Size: small change · Status: waiting for approval

## Intent
When an agent changes a screen that already exists, the reviewer has only a text report and must open the app and guess what moved. The agent takes a "before" capture before it edits, an "after" capture when it is done, and writes one Markdown file in a fixed template. The reviewer sees the difference in one place.

## Approaches
| | What | Trade-off |
|---|---|---|
| A | HTML page with before, after and an overlay | Best to look at, but more code and a new format to carry. |
| **B (chosen)** | One Markdown file with embedded images and a pixel-change figure | Light and quick. Pastes into a PR description. Images live next to it. |
| C | Both | Most work, two outputs to keep in step. |

The user chose the lighter and faster way: B.

## Design
- **Where in the skill.** `prototype`, only when the request changes a screen the app already has. New screens, new apps and new pages are skipped.
  - New step 3b "Before shots", placed before any file is edited (after step 3, so the touched screens are known). It captures only those screens and their named states.
  - Step 6 gets one more line, after `validate`: capture "after", build the file.
  - Step 7 report links the file.
- **What is captured.** The screens and states the change touches, light mode, 1280 px and 390 px. Screens come from the app's `validate` plan; no plan yet: `validation.py init` for the pages in question. Capture runs in the browser through the existing `validate` machinery in a shots-only mode (no axe, no flows, no rule checks), so "before" costs seconds. No new Playwright script (authoring rule: one owner per check).
- **Output.** `<paths.validation>/<app>/changes/<YYYY-MM-DD>-<slug>/` with `before/`, `after/`, `diff/` and `before-after.md` (images go to `validate.artifactsDir` when it is set, as `validate` does).
- **Template.** `skills/prototype/assets/before-after.md`, text through `t(cfg, "prototype.*")` with `locales/en/prototype.json` and `locales/vi/prototype.json`. Content: what changed (one agent line per screen), a table `screen · state · width | before | after | changed %`, an "intended?" column left for the reviewer, DS version and date. Screens with no pixel change are listed as "unchanged" without images, so the file stays short.
- **Comparison.** Same pixel compare as `validate` (Pillow, `minPixels`, threshold), reused, not rewritten. Pillow missing: the file is still written, without the figure and the diff.
- **Does not touch** the `validate` baseline. Accepting a baseline stays a human step.

## Goals / non-goals / anti-goals
- Goals: a reviewer sees what changed on each touched screen in one file, with no setup; low cost for the agent.
- Non-goals: HTML overlay page; `sync`, `explore` and `verify` (a DS update touches every screen, so it needs its own design); a new kit rule; a config key.
- Anti-goals: a full `validate` run before editing; silent baseline updates; a file so long nobody reads it.

## Calls I made (change any)
- Widths 1280 and 390, light mode only. More widths and modes stay in `validate`.
- Capture only touched screens, not the whole app.
- No on/off switch in `kit.config.json`.
- Branch name to propose before the first push: `feat/prototype-before-after-shots`.

## Left to the builder
- How shots-only mode is added to `validate.js` / `validation.py` (new command such as `validation.py snap`) and its `--selftest`.
- The exact text of the template and locale strings.
- Docs: README row, `docs/config.md` only if a path is documented there, CHANGELOG entry and version, a case in `tests/e2e.py`.
