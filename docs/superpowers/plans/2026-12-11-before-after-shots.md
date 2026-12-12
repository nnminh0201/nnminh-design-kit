# Before/after screenshots Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** When `prototype` edits a screen that already exists, it captures "before" shots first, "after" shots when done, and writes one Markdown file in a fixed template that shows what changed.

**Architecture:** `validate.js` gets a shots-only mode (no checks, no flows) and a screen filter, so a capture takes seconds. `validation.py` gets two commands: `snap` (run that mode into a named change folder) and `changes` (pair the shots, reuse `diff()`, fill the template). `prototype` gets a step 3b and one line in steps 6 and 7. No new Playwright script.

**Tech Stack:** Python 3.9+ standard library (Pillow only through the existing `diff()`); Node 18+ with Playwright; the repo's `--selftest` convention and `tests/e2e.py`; Markdown skills.

**Spec:** `docs/superpowers/specs/2026-12-11-before-after-shots-design.md`

## Global Constraints
- Python 3.9+ standard library; every message, help and error in English; exit 1 with a line that starts with `ERROR:`; `--help` lists every command; scripts never commit, push, publish or send anything.
- Widths `1280` and `390`, first DS mode only (light), screens touched by the change only. No new `kit.config.json` key. No new kit rule.
- Output folder `<paths.validation>/<app>/changes/<name>/` with `before/`, `after/`, `diff/` and `before-after.md`; images go to `<validate.artifactsDir>/<app>/changes/<name>/` when that is set (the Markdown still links them, by relative path).
- The `validate` baseline is never read or written by these commands.
- Text in the generated file goes through `t(cfg, "prototype.<key>")`: `locales/en/prototype.json` and `locales/vi/prototype.json` carry the same keys.
- Examples use the placeholder DS `acme` and app `acme-web`. Default output of a command: three lines or fewer.
- Commit messages end with the two attribution lines required by this session's instructions. Work on branch `feat/prototype-before-after-shots`.

## Review Focus
- `snap --tag before` run a second time after editing has begun would overwrite the true "before": it refuses unless `--force`. Task 2.
- `changes` with no `before/` or no `after/` folder: `ERROR:` naming the missing one, nothing written. Task 3.
- A screen or state present on one side only (a state the change added): listed as new or removed, never dropped. Task 3.
- Pillow missing, or the two images differ in size: the file is still written, with "n/a" or the size change instead of a percentage. Task 3.
- `validate.artifactsDir` set: the image links in the Markdown still resolve from its folder. Task 3.

---

### Task 1: shots-only mode in `validate.js`

**Files:**
- Modify: `skills/validate/scripts/validate.js` (header usage text, `args` use near line 72, the screen loop near line 640, the flow loop near line 689)
- Test: `tests/e2e.py` (browser section; one new check)

**Interfaces:**
- Produces: `node validate.js ... --shots-only [--only S01,S02]`. In shots-only mode: no `pageChecks`, no `focusCheck`, no `axeCheck`, no flows. Each item in `results.json > items` keeps `screen`, `state`, `vp`, `mode`, `shot`. Screens not in `--only` are skipped. An id in `--only` that is not in the plan: print `ERROR: screen <id> is not in the plan`, exit 1, before any browser work.

- [ ] **Step 1: Write the failing check** in `tests/e2e.py` (browser section, after the `validate run` checks): write a two-screen plan for the `vt` page, run `node validate.js --url <vt> --plan <plan> --out <dir> --viewports 390 --shots-only --only S01`, and assert `results.json` has one item, `items[0].shot` ends with `.png` and exists, `items[0]` has no `axe` and no `focus` key, `flows` is empty; a second run with `--only S99` exits 1 and prints `S99`.
- [ ] **Step 2: Run** `python3 tests/e2e.py` → the new check FAILS (the flag is unknown, so every screen is checked).
- [ ] **Step 3: Implement** the two flags in `validate.js`: read `A['shots-only']` and `A.only` once after `args()`; validate `--only` against `plan.screens` before launching Chromium; in the screen loop `continue` for screens outside `--only`; in shots-only mode skip the `pageChecks` / focus / axe block and the `plan.flows` loop. Add both flags to the usage line and the file header comment.
- [ ] **Step 4: Run** `python3 tests/e2e.py` → PASS, no earlier check changes.
- [ ] **Step 5: Commit** `git add skills/validate/scripts/validate.js tests/e2e.py && git commit -m "validate.js: shots-only mode and --only screen filter"`

---

### Task 2: `validation.py snap`

**Files:**
- Modify: `skills/validate/scripts/validation.py` (module docstring, new functions near `cmd_baseline`, argparse in `main`, `selftest`)
- Test: `tests/e2e.py`

**Interfaces:**
- Consumes: `node validate.js --shots-only --only` (Task 1); `vdir(cfg, app_id)`, `artifacts_root(cfg, a)`, `entry_url`, `mode_setup(cfg)`, `shown(cfg, p)`, `die(msg)` (all exist).
- Produces:
  - `change_dirs(cfg, a, name: str) -> tuple[Path, Path]`: `(md_dir, img_dir)`. `md_dir = vdir(cfg, a.app) / "changes" / name`; `img_dir` is `md_dir`, or `artifacts_root(cfg, a) / a.app / "changes" / name` when an artifacts folder is set. `name` must match `^[A-Za-z0-9][A-Za-z0-9._-]*$`, else `die("--name: letters, digits, '.', '_' and '-' only")`.
  - `cmd_snap(cfg, a)`: arguments `--app` (required), `--name` (required), `--tag` (`before` or `after`, required), `--screens` (comma list of plan screen ids; default all screens of the plan), `--viewports` (default `1280,390`), `--url`, `--force`, `--artifacts`, `--dir`. Writes PNGs to `<img_dir>/<tag>/`. Prints at most two lines: `N shot(s) → <path>` and, for `after`, the next command to run.

- [ ] **Step 1: Write the failing selftest** in `selftest()`: `change_dirs` returns `<root>/docs/validation/a/changes/<name>` for both with no artifacts folder, returns the artifacts path for `img_dir` when `a.artifacts` is set, and `die`s (SystemExit) on `../x` and on an empty name.
- [ ] **Step 2: Run** `python3 skills/validate/scripts/validation.py --selftest` → FAIL (`change_dirs` not defined).
- [ ] **Step 3: Implement `change_dirs`** as specified, then re-run the selftest → PASS.
- [ ] **Step 4: Write the failing e2e check** (browser section, on the `acme-web` fixture that `validation.py run --app acme-web` already uses): `snap --tag before --viewports 390,1280` exits 0 and `<img_dir>/before/` holds one PNG per screen and width; the same command again exits 1 with `ERROR:` and `--force`; with `--force` it exits 0; `--tag before --screens S99` exits 1 with `S99` in the output.
- [ ] **Step 5: Implement `cmd_snap`** and register `snap` in `main` (parser, `--dir` loop, dispatch dict). Build the `validate.js` call the way `cmd_run` does (same `--url`, `--plan`, `--mode-attr`, `--theming`, `--project`, `--set-theme`), plus `--shots-only`, `--only`, `--viewports`, `--modes <first mode of mode_setup>`, `--shots <img_dir>/<tag>`, `--out` a temp folder inside `md_dir` that is removed afterwards. No plan.json yet: run `cmd_init`'s starter plan the way `cmd_run` does (write the entry-page plan) and print its NOTE line. Refuse a second `--tag before` into a non-empty folder unless `--force`.
- [ ] **Step 6: Run** `python3 skills/validate/scripts/validation.py --selftest` and `python3 tests/e2e.py` → PASS.
- [ ] **Step 7: Commit** `git add skills/validate/scripts/validation.py tests/e2e.py && git commit -m "validation.py: snap command for before/after shots"`

---

### Task 3: `validation.py changes` and the template

**Files:**
- Create: `skills/prototype/assets/before-after.md`, `locales/en/prototype.json`, `locales/vi/prototype.json`
- Modify: `skills/validate/scripts/validation.py`
- Test: `tests/e2e.py`

**Interfaces:**
- Consumes: `change_dirs` (Task 2); `diff(base, new, out_png, threshold, min_px) -> dict` (status `same`, `changed`, `skipped` or no file); `pixel_limits(cfg, a)`; `t(cfg, key, **kw)` from `kitconf`.
- Produces:
  - `pair_shots(before: Path, after: Path) -> list[dict]`: one dict per file name found in either folder, sorted by name, with `file`, `screen`, `state`, `vp` (int), `mode` (parsed from `<screen>__<state>__<vp>__<mode>.png`) and `side` = `"both"`, `"before"` or `"after"`.
  - `render_template(text: str, values: dict, tr) -> str`: replaces `{{t.<key>}}` with `tr(key)` and `{{<name>}}` with `values[name]`; an unknown placeholder raises `ValueError(placeholder)`.
  - `cmd_changes(cfg, a)`: arguments `--app`, `--name` (required), `--note S01=text` (repeatable), `--threshold`, `--min-pixels`, `--artifacts`, `--dir`. Writes `<img_dir>/diff/*.png` (only for changed shots) and `<md_dir>/before-after.md`. Prints at most two lines: `N changed · M unchanged · K new or removed` and `Report: <path>`.
- Template placeholders: `{{t.title}}`, `{{title}}`, `{{meta}}`, `{{changed_table}}`, `{{unchanged_list}}`, `{{t.<key>}}` for fixed labels. Table columns: screen · state · width, before, after, changed, what changed (the `--note` for the screen id, else empty), `{{t.intended}}` (empty cell for the reviewer). Unchanged shots are one comma list of `<screen> · <state> · <vp>` with no images.

- [ ] **Step 1: Write the failing selftest cases** in `selftest()`: `pair_shots` on two temp folders gives `side` both, before and after for a shot in both, only-before, only-after; `render_template("a {{x}} {{t.k}}", {"x": "1"}, lambda k: "T"+k)` equals `"a 1 Tk"` and `"{{nope}}"` raises `ValueError`; a full `cmd_changes` run on temp folders whose images are made with Pillow when it is installed (one identical pair, one pair with a changed block, one after-only file, one pair of different size) gives a file that contains the changed row with both image links, lists the identical one only in the unchanged line, marks the after-only file new, and shows the size change in words. Run it once more with `diff` replaced by a stub returning `{"status": "skipped", "why": "Pillow not installed"}` and assert the file is still written with `n/a`.
- [ ] **Step 2: Run** `python3 skills/validate/scripts/validation.py --selftest` → FAIL.
- [ ] **Step 3: Implement `pair_shots` and `render_template`** per Interfaces; selftest cases for them pass.
- [ ] **Step 4: Write `skills/prototype/assets/before-after.md`** with the placeholders above, and the two locale files with the same keys: `title`, `meta`, `screen`, `before`, `after`, `changed`, `what`, `intended`, `unchanged`, `new`, `removed`, `nothing`, `noPillow`, `sizeChange`. Vietnamese strings with diacritics; English strings short. Find how the repo checks that `en` and `vi` have the same keys (`grep -rn "locales" tests scripts`) and keep it passing.
- [ ] **Step 5: Implement `cmd_changes`**: `die` with `ERROR: no before shots at <path> (run snap --tag before first)` or the same for `after` when a folder is missing or has no PNG; diff each `both` pair into `<img_dir>/diff/`; image links are `os.path.relpath(<image>, md_dir)` with forward slashes; `meta` holds the date, DS version label (`ds.json > version_label.text` through the loaded profile) and the widths. Register `changes` in `main`.
- [ ] **Step 6: Run** `python3 skills/validate/scripts/validation.py --selftest` → PASS.
- [ ] **Step 7: Write the e2e check** (browser section, continuing Task 2's `acme-web` change): after the `before` snap, edit a visible text in `apps/acme-web/index.html`, `snap --tag after`, run `changes --note S01="Heading text changed"`; assert `before-after.md` exists, contains the note, an image link that resolves to a real file, and a changed row for the edited screen; restore the page. A second case with `--artifacts <folder>` asserts the same links resolve from the Markdown's folder.
- [ ] **Step 8: Run** `python3 tests/e2e.py` → PASS.
- [ ] **Step 9: Commit** `git add skills/prototype/assets skills/validate/scripts/validation.py locales tests/e2e.py && git commit -m "validation.py: changes command and before/after template"`

---

### Task 4: skill text, docs, release

**Files:**
- Modify: `skills/prototype/SKILL.md` (new step 3b after step 3; one line in step 6; one bullet in step 7), `skills/validate/SKILL.md` (list `snap` and `changes` as commands it owns), the docstring of `validation.py` (the command list), `README.md` (`prototype` and `validate` rows), `CHANGELOG.md` (new `0.19.0` entry above `0.18.0`), `.claude-plugin/plugin.json` and `.claude-plugin/marketplace.json` (version `0.19.0`, three places)
- Test: `tests/e2e.py`

**Interfaces:**
- Consumes: the commands of Tasks 2 and 3.
- Produces: the skill text an agent follows.

- [ ] **Step 1: Write the failing e2e check**: `prototype/SKILL.md` contains `Step 3b`, `validation.py snap` and `validation.py changes`; `validate/SKILL.md` names both commands; the version string is identical in `plugin.json` and `marketplace.json`.
- [ ] **Step 2: Run** `python3 tests/e2e.py` → FAIL.
- [ ] **Step 3: Edit `prototype/SKILL.md`.** Step 3b "Before shots (only when the request changes a screen the app already has)": name `<date>-<slug>`; list the touched screens and states from the step 3 mapping; `V=<kit>/skills/validate/scripts/validation.py`; `python3 $V snap --app <id> --name <name> --tag before --screens <ids>` before the first edit; new screen, new app or new page: skip and say so in the report; unattended: same. Step 6 line, after `validate`: `snap --tag after` with the same `--screens`, then `changes --name <name> --note <id>="<one line>"` for every changed screen; open `before-after.md` and read the changed rows. Step 7: link `before-after.md` in the report, and say that the reviewer fills the "intended?" column. Keep the style of the file (imperative, short). Never copy rule text.
- [ ] **Step 4: Edit `validate/SKILL.md`** (one short paragraph: the two commands, owned here, called by `prototype`; they never touch the baseline), the `validation.py` docstring, and the README rows.
- [ ] **Step 5: CHANGELOG `0.19.0`** in the format of `0.18.0`: the problem in two sentences, Added, Not done on purpose (HTML overlay page, `sync`/`explore`/`verify`, config key, rule), Upgrade, Tests. Bump the version in the three places.
- [ ] **Step 6: Run** `python3 tests/e2e.py` → PASS; run `python3 scripts/rules.py --selftest`.
- [ ] **Step 7: Commit** `git add skills README.md CHANGELOG.md .claude-plugin tests/e2e.py && git commit -m "0.19.0: before/after shots in prototype"`, then `git push`.
