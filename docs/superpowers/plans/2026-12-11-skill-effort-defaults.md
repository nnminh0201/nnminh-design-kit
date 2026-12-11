# Effort defaults Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Put an `effort` level in the frontmatter of six mechanical skills and let `kickoff` write a project default `effortLevel` into `.claude/settings.json` without disturbing the file.

**Architecture:** One new script, `skills/kickoff/scripts/claude_settings.py`, owns the safe write. The skill changes are one frontmatter line each plus one `kickoff` step. `tests/e2e.py` gets a strict frontmatter check and a run of the script.

**Tech Stack:** Python 3.9+ standard library; the repo's `--selftest` convention and `tests/e2e.py`; Markdown skills.

**Spec:** `docs/superpowers/specs/2026-12-11-skill-effort-defaults-design.md`

## Global Constraints
- Python 3.9+ standard library only; all messages and help in English; exit 1 with a line that starts with `ERROR:`; `--help` works; the script never commits, pushes or sends anything.
- `effortLevel` accepts `low`, `medium`, `high`, `xhigh`. `max` and every other value are refused.
- Frontmatter values: `share` `low`, `kickoff` `low`, `sync` `medium`, `handoff` `medium`, `document` `medium`, `wireflow` `medium`. No other skill carries `effort`. No `model` key anywhere.
- A project's `.claude/settings.json` keeps every other key, its key order and its indentation; a file that is not valid JSON is never written.
- Examples use the placeholder DS `acme` and app `acme-web`.
- Commit messages end with the two attribution lines required by this session's instructions. Work on branch `feat/repo-skill-effort-defaults`.

## Review Focus
- A settings file with comments or trailing commas (not valid JSON): the script refuses and the file's bytes are unchanged. Task 1.
- A settings file indented with four spaces or a tab: the indentation is kept. Task 1.
- A settings file whose top level is not an object, or a `--root` folder that does not exist: `ERROR:` and exit 1, nothing created. Task 1.
- A typo in a frontmatter level, or an `effort` added to a skill outside the six: the e2e check fails. Task 2.
- The user keeps Claude's default in `kickoff`: nothing is written. The step says so in words and the e2e checks the sentence. Task 3.

---

### Task 1: `claude_settings.py`

**Files:**
- Create: `skills/kickoff/scripts/claude_settings.py`
- Modify: `tests/e2e.py` (the `SELFTESTS` list near line 33 and the `--help` list near line 112)
- Test: the `--selftest` of the new script

**Interfaces:**
- Produces:
  - `LEVELS = ("low", "medium", "high", "xhigh")`.
  - `set_effort(root: Path, level: str) -> Path`: writes `effortLevel` into `<root>/.claude/settings.json` and returns that path. Raises `ValueError` for a level not in `LEVELS`, for a missing `root` folder, for a file that is not valid JSON, and for a JSON top level that is not an object. Creates `.claude/` and the file when missing. Keeps other keys, their order and the file's indentation (first indented line: a tab, or its count of spaces; default 2). An existing `effortLevel` keeps its position. Ends the file with a newline.
- CLI: `claude_settings.py effort <level> [--root <dir>]`. Without `--root` use `kitconf.find_root()`; none found: `ERROR: kit.config.json not found: pass --root`. Prints one line: `effortLevel <level> written to <path>. User-level settings ignore effortLevel for newer models; use /effort there.` `--selftest` prints `claude_settings.py selftest OK`.

- [ ] **Step 1: Write the failing selftest** in `selftest()` of a new file that has only the module docstring, imports, `selftest()` and a `main()` stub. Assertions, in a temp folder `root`:
  - `set_effort(root, "medium")` on an empty folder creates `.claude/settings.json` with `{"effortLevel": "medium"}` and a trailing newline.
  - A file `{"enabledPlugins": {"kit@nnminh-design-kit": true}, "permissions": {"allow": ["Bash(ls)"]}}` indented with 4 spaces: after `set_effort(root, "low")` the parsed keys are `["enabledPlugins", "permissions", "effortLevel"]`, the two earlier values are equal to before, and the text still uses 4-space indentation.
  - Calling again with `"high"` changes the value and keeps its position (still last, no duplicate).
  - A file indented with a tab keeps tabs.
  - `"max"`, `"ultra"` and `""` each raise `ValueError` and leave the file's bytes equal to before.
  - A file `{"a": 1,}` (trailing comma) and a file `// note\n{}` raise `ValueError`; bytes unchanged.
  - A file `[1, 2]` raises `ValueError`; bytes unchanged.
  - `set_effort(root / "nope", "low")` raises `ValueError` and creates nothing.
- [ ] **Step 2: Run** `python3 skills/kickoff/scripts/claude_settings.py --selftest`. Expected: FAIL (`set_effort` not defined).
- [ ] **Step 3: Implement `set_effort`, `main` and the argparse CLI** as specified above. Approach: read the text, detect the indent, `json.loads`, set the key on the dict (order is kept by the dict), write with `json.dumps(data, indent=indent, ensure_ascii=False) + "\n"`; validate everything before any write.
- [ ] **Step 4: Run** `python3 skills/kickoff/scripts/claude_settings.py --selftest` (expected `claude_settings.py selftest OK`), then `python3 skills/kickoff/scripts/claude_settings.py --help` (expected: the `effort` command is listed).
- [ ] **Step 5: Register it** in `tests/e2e.py`: add `[PY, S / "kickoff/scripts/claude_settings.py", "--selftest"]` to `SELFTESTS` and `[PY, S / "kickoff/scripts/claude_settings.py", "--help"]` to the `--help` list. Run `python3 tests/e2e.py --no-browser`. Expected: exit 0, ends with `checks passed.`
- [ ] **Step 6: Commit** `git add skills/kickoff/scripts/claude_settings.py tests/e2e.py && git commit -m "Add claude_settings.py: write a project effortLevel safely"` (plus the attribution lines).

### Task 2: frontmatter `effort` on six skills

**Files:**
- Modify: `skills/{share,kickoff,sync,handoff,document,wireflow}/SKILL.md` (one line each), `tests/e2e.py` (a new check after the selftests stage), `docs/authoring.md` (line 34, the rule about model and effort), `docs/config.md` (the `skills.<skill>.model`, `skills.<skill>.effort` row)
- Test: `python3 tests/e2e.py --no-browser`

**Interfaces:**
- Consumes: the frontmatter shape of every `SKILL.md` (`---`, `name:`, `description:`, `---`).
- Produces: `frontmatter(path: Path) -> dict` in `tests/e2e.py` (the keys of the leading `---` block, values as written, quotes not stripped).

- [ ] **Step 1: Write the failing check** in `tests/e2e.py`, after the stage `selftests and --help`: a `frontmatter(path)` helper and a loop over every folder in `skills/` that asserts, with `check(...)`:
  - `frontmatter(...)["name"] == <folder name>`;
  - `frontmatter(...).get("effort") == {"share": "low", "kickoff": "low", "sync": "medium", "handoff": "medium", "document": "medium", "wireflow": "medium"}.get(<folder name>)` (so every other skill must have none);
  - no skill has a `model` key.
- [ ] **Step 2: Run** `python3 tests/e2e.py --no-browser`. Expected: FAIL at the first of the six skills ("skill kickoff: effort").
- [ ] **Step 3: Add one line `effort: <level>` directly after the `description:` line** of each of the six `SKILL.md` files, with the levels of Global Constraints.
- [ ] **Step 4: Edit the docs.** `docs/authoring.md`: at the end of the sentence "Never write a model name into a skill; projects choose it in `kit.config.json > skills`." add: ` A mechanical skill may carry \`effort\` in its frontmatter: \`share\` and \`kickoff\` \`low\`; \`sync\`, \`handoff\`, \`document\` and \`wireflow\` \`medium\`. It applies to the skill's own turn and replaces the session level; no other skill carries one.` `docs/config.md`: at the end of the `skills.<skill>.effort` row add: `The hint steers work handed to a sub-agent; it does not override the \`effort\` in the frontmatter of the skill's own turn (see docs/authoring.md).`
- [ ] **Step 5: Run** `python3 tests/e2e.py --no-browser`. Expected: exit 0, `checks passed.`
- [ ] **Step 6: Commit** `git add skills docs tests && git commit -m "Skills: effort in the frontmatter of six mechanical skills"` (plus attribution).

### Task 3: `kickoff` step, e2e run, release

**Files:**
- Modify: `skills/kickoff/SKILL.md` (a new step after "Step 6b"), `docs/superpowers/specs/2026-12-11-skill-effort-defaults-design.md` (the one sentence about the question), `tests/e2e.py` (a stage in the fixture project near the `kickoff` check), `CHANGELOG.md`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`
- Test: `python3 tests/e2e.py` (full, with browser)

**Interfaces:** Consumes `claude_settings.py effort <level> [--root <dir>]` from Task 1.

- [ ] **Step 1: Write the failing e2e checks** in the `adopt + kickoff` stage, after the `kitconf.py check` run of the fixture project `d`: run `claude_settings.py effort medium --root <d>` and assert `d/.claude/settings.json` parses to `{"effortLevel": "medium"}`; run it with `max` and assert exit 1 (`expect=1`) and the file unchanged; assert `skills/kickoff/SKILL.md` contains `claude_settings.py` and the sentence `keeps Claude's default`; delete `d/.claude` at the end of the stage so later stages see the fixture as before.
- [ ] **Step 2: Run** `python3 tests/e2e.py --no-browser`. Expected: FAIL on the `kickoff` text check (the script checks pass).
- [ ] **Step 3: Add to `skills/kickoff/SKILL.md`** a section `## Step 6c. Default effort (optional)` after "Step 6b": ask one AskUserQuestion of its own (step 2 already holds the four questions it allows): "Default effort for sessions in this project?" with `keep Claude's default` (writes nothing), `low`, `medium`, `high`. When the user picks a level run `python3 <kit>/skills/kickoff/scripts/claude_settings.py effort <level>` from the project root and report its one line. The step says: a user who keeps Claude's default gets nothing written; never choose a level for the user; `max` is not offered.
- [ ] **Step 4: Amend the spec** (`docs/superpowers/specs/2026-12-11-skill-effort-defaults-design.md`, section 2): replace "in the same question round as the others" with "as one question of its own after the project files, because step 2 already holds the four questions it allows". Commit it with the skill change.
- [ ] **Step 5: Release files.** `CHANGELOG.md`: a `0.18.0 · 2026-12-11` entry in the format of earlier entries (problem paragraph on usage, Added: frontmatter `effort` on the six skills with their levels and the trade-off that it replaces the session level in both directions, `claude_settings.py`, the `kickoff` step; Not done on purpose: no `model` in frontmatter, no change to `skills.<name>`; Upgrade: a kit update brings the frontmatter, a project sets `effortLevel` only if the user answers the `kickoff` question or runs the script; Tests). Set `0.18.0` in `.claude-plugin/plugin.json` and in both places of `.claude-plugin/marketplace.json` (replace `0.16.0`).
- [ ] **Step 6: Run** `python3 tests/e2e.py` (full). Expected: exit 0, `checks passed.`
- [ ] **Step 7: Commit** `git add -A skills docs tests CHANGELOG.md .claude-plugin && git commit -m "0.18.0: effort defaults"` (plus attribution). Do not push without the user's word on the branch name.

---

## Self-review notes
- **Spec coverage:** goals 1 and 3 → Task 2 (and the e2e that no other skill carries `effort`); goal 2 → Tasks 1 and 3; docs, version and tests → Tasks 2 and 3; the trade-off and the unconfirmed-support risk are in the CHANGELOG entry (Task 3 step 5) and the spec.
- **Spec amendment:** the effort question is a separate question after the project files, because `kickoff` step 2 allows four questions and has four; Task 3 step 4 edits the spec.
- **Type consistency:** `set_effort(root: Path, level: str) -> Path` and `LEVELS` are used the same way in the selftest, the CLI and the e2e; the frontmatter mapping is the same in Global Constraints, Task 2 and the spec table.
