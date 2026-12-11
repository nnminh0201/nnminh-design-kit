# Effort defaults: per-skill `effort` and a project effort level

Status: approved by the owner on 2026-12-11 (the approach and the list of skills). Details below marked "call" are the author's.

## Intent and why
Usage runs out because every skill runs at the session's effort, even jobs that are mostly running scripts and filling templates. Claude Code lets a skill state its own effort in the `SKILL.md` frontmatter (`effort`, applies to that skill's turn and overrides the session level) and lets a project set a default for sessions (`effortLevel` in `.claude/settings.json`). The kit uses neither today: `kit.config.json > skills.<name>.effort` only reaches work handed to a sub-agent.

## Goals
- The mechanical skills carry an `effort` in their frontmatter, so a kit update lowers their cost in every project with no config.
- `kickoff` offers to set a project default effort and writes it safely.
- Judgment skills (`define`, `explore`, `prototype`, `review`, `verify`, `annotate`, `validate`, `context`, `contribute`, `adopt`, `mockup`, `brief`) are untouched and follow the session level.

## Non-goals
- No `model` in any frontmatter (`docs/authoring.md` keeps the rule: never a model name in a skill).
- No change to `kit.config.json > skills.<name>` (it still steers sub-agent work).
- No sub-agent delegation rule, no summarising of long inputs (separate work).
- No tool that changes the effort of the running session (only the user does, with `/effort`).

## Anti-goals (failure even if it works)
- Overwriting or reformatting a project's own `.claude/settings.json`: only `effortLevel` is added, every other key stays.
- A judgment skill that gets worse because its effort was lowered.
- A skill that quietly raises a user's low session to a higher level: the author lists this trade-off below and keeps `medium` only where a script run needs care.

## Approaches considered
- **A. Frontmatter `effort` on the mechanical skills plus a `kickoff` step for the project level (chosen).** Ships with the kit, needs no project config, project level is one optional question.
- **B. Only `kit.config.json > skills.<name>.effort` defaults.** Does not touch the skill's own turn; only sub-agents.
- **C. Only a project `effortLevel`.** One level for every skill; cannot make `share` cheaper than `prototype`.

## Design

### 1. Frontmatter (call: the values)
Add one line `effort: <level>` after `description` in `skills/<name>/SKILL.md`:

| Skill | effort | Why |
|---|---|---|
| `share` | `low` | Drafts an email from a finished package; never sends |
| `kickoff` | `low` | Asks a few questions and runs the scaffold script |
| `sync` | `medium` | Runs the sync scripts; a wrong change reaches every app |
| `handoff` | `medium` | Packaging checks with a cost when they are missed |
| `document` | `medium` | Edits DS tokens and docs |
| `wireflow` | `medium` | Drives a Figma board through scripts |

Known trade-off: the frontmatter level replaces the session level in both directions. A `medium` skill run from a `low` session costs more than before; a `low` skill run from a `high` session costs less. Accepted: the skills listed are the ones where a script run needs a normal level of care.

### 2. `skills/kickoff/scripts/claude_settings.py`
`claude_settings.py effort <low|medium|high|xhigh> [--root <dir>]` writes `effortLevel` into `<root>/.claude/settings.json` (default root: the project root found by `kitconf`). It creates the file when it is missing, keeps every other key and the file's key order, refuses `max` and any other value, and exits 1 with `ERROR:` without writing when the file is not valid JSON. `--selftest` checks create, merge, refusal of `max`, refusal of an invalid file. Prints one line, including that user-level settings ignore `effortLevel` for newer models (use `/effort` there).

`skills/kickoff/SKILL.md` gets one step after the project is set up: ask once, as one question of its own after the project files, because step 2 already holds the four questions it allows, "Default effort for sessions in this project?" with: keep Claude's default (writes nothing), `low`, `medium`, `high`. Never choose for the user; never write when the user keeps the default.

### 3. Docs, version, tests
- `docs/authoring.md`: the "Model and effort" rule keeps "never a model name"; add that a mechanical skill may carry `effort` in its frontmatter and that the table in this design lists which.
- `docs/config.md`: on the `skills.<skill>.effort` row, say it steers sub-agent work and does not override the frontmatter of the skill's own turn.
- `CHANGELOG.md` entry `0.18.0`; version in `.claude-plugin/plugin.json` and `marketplace.json` (call: this branch starts from `main` before the router branch merges, so its CHANGELOG entry and version will need a rebase onto whichever merges first).
- Tests: `claude_settings.py --selftest` registered in `tests/e2e.py`; an e2e check that every `SKILL.md` has `name` equal to its folder and, when `effort` is present, a level of `low`, `medium`, `high`, `xhigh` or `max`, and that only the six skills above carry it; an e2e run of `claude_settings.py` in the fixture project.

## Open risks (not decided here)
- Not confirmed from here that every Claude Code version honours `effort` in a plugin skill's frontmatter. Where it is not supported the key is ignored: no harm, no saving. The owner can check with `/effort status` after calling `/kit:share`.
- `effortLevel` in user-level settings is ignored for the newest models; the project file is the target.
