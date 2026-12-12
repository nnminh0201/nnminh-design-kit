# Craft checklist for `review` and a craft pass in `prototype` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `review` critique gets a Craft group (tiers A measured, B named principles, C project taste) backed by a `validate` measure mode, `prototype` gets a read-only craft pass, `context` seeds default `dos`, `explore` gets named axes of difference.

**Architecture:** A browser function in `validate.js --craft` collects raw facts per view; `validation.py` judges them against limits from `ds.json > craft` (kit defaults in `kitconf`), so thresholds are never in JS and judging is testable without a browser. The checklist is a reference file (`craft.md`) that `critique.md` always loads; `prototype` step 6b calls the same measure and reads the same file.

**Tech Stack:** Python 3.9+ standard library; Node 18+ with Playwright (installed Chromium); the repo's `--selftest` convention and `tests/e2e.py`; Markdown skills.

**Spec:** `docs/superpowers/specs/2026-12-12-review-craft-checklist-design.md` (approved 2026-12-12)

## Global Constraints
- Branch `feat/review-craft-checklist`; version `0.20.0` in `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` (twice), `CHANGELOG.md` and the version check in `tests/e2e.py`.
- Python 3.9+ stdlib only; every message, help and error in English; failures exit 1 with a line starting `ERROR:`; `--help` lists every command; scripts never commit, push, publish or send anything.
- Widths `1280` and `390`, first DS mode only. Default output of `validation.py craft` is three lines or fewer.
- Craft codes `CR-01` to `CR-09` (tier A), `CR-20` to `CR-32` (tier B, exactly the table of the spec); tier C keeps `DM-n`. Item status vocabulary: Pass, Partly, Missing, N/A, Can't tell. Craft findings are capped at Should fix; `(observed: …)` items at Nice to have. No overall score, no percentage.
- Default limits: `maxTypeSteps` 4, `maxWeightSteps` 3, `alignTolerancePx` 1, `measure` {min 45, max 90}, `groupGapRatio` 1.5, `headingGapRatio` 1.0.
- Config: `prototype.craftPass` default `true` (in `scripts/kitconf.py` and `scripts/kitconf.js`, row in `docs/config.md`, type check in `kitconf.py check`); `ds.json > craft` optional, defaults in both `kitconf` files. `skills.<name>` stays model and effort only.
- No new kit rule, no change of any `must`/`should` level. `STY-901`, `STY-902`, `THM-901`, `PRC-901`, `PAG-901`, `CNT-901`, `SEC-902` untouched. Craft never proposes a colour, font, radius or value outside the DS.
- Sources only: Butterick, Laws of UX, WCAG 2.2, Impeccable (Apache-2.0, commit `66b4191885c0b9bbda07247e85fc13d55e624470`), Wathan and Schoger. Rewrite in kit words, name the principle and the source, no quote longer than one short sentence. No paid-book PDFs, no vendored or enabled outside skills.
- Text a script writes into a generated document goes through `t(cfg, "<skill>.<key>")` with the same keys in `locales/en/<skill>.json` and `locales/vi/<skill>.json`. Skill and reference files are English only.
- Examples use the placeholder DS `acme` and app `acme-web`. No Figma keys, company names or internal URLs.
- Every commit message ends with these two lines (blank line before them):
  `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and `Claude-Session: https://claude.ai/code/session_019B6jcem8XLXKgZuY7ePiya`. Commit by path: `git add -- <paths> && git commit -m "…" -- <paths>`.

## Review Focus
- A view with no visible region or no text (empty page, only hidden content): every tier A row is `N/A`, never `Pass`. Task 2 (selftest) and Task 3 (e2e).
- `ds.json` has no `craft` key, or only some keys: the missing ones use the kit default and the report says "default" for each. Task 1 and Task 2.
- `tokens.roles` has no `fontSize`, `spacing` or `radius` role: CR-07 says `Can't tell` for that kind and names the role, never `Pass`. Task 2.
- Elements that are `display:none`, `hidden`, zero-size or off-canvas do not add font sizes, weights, edges or gaps. Task 3 (e2e fixture has a hidden 99 px element).
- Short text (one line, a label, a button) does not count for the measure; only text blocks of two lines or more do. Task 3.

---

### Task 1: Config keys and defaults

**Files:**
- Modify: `scripts/kitconf.py` (DS_DEFAULTS, default config `prototype`, `check`, `--selftest`), `scripts/kitconf.js` (same two defaults), `docs/config.md`

**Interfaces:**
- Produces in `kitconf.py`: `CRAFT_DEFAULTS = {"maxTypeSteps": 4, "maxWeightSteps": 3, "alignTolerancePx": 1, "measure": {"min": 45, "max": 90}, "groupGapRatio": 1.5, "headingGapRatio": 1.0, "regions": []}`; `DS_DEFAULTS["craft"] = CRAFT_DEFAULTS`; default config `"prototype": {"post": None, "craftPass": True}`; `craft_limits(cfg) -> tuple[dict, dict]` returning `(limits, source)` where `source[key]` is `"ds.json"` when the profile's own `ds.json` declares the key and `"default"` otherwise (read the raw `ds.json`, because the merged `_ds` cannot tell); `craft_problems(ds: dict) -> list[str]` (empty list when valid).

- [ ] **Step 1: Write failing selftest cases** in `kitconf.py --selftest`: `load()` of a config with no `prototype.craftPass` gives `True`; `check` reports `prototype.craftPass must be true or false` for `"yes"`; `craft_limits` on a profile with `{"craft": {"maxTypeSteps": 6}}` returns `limits["maxTypeSteps"] == 6`, `limits["measure"] == {"min": 45, "max": 90}`, `source["maxTypeSteps"] == "ds.json"` and `source["measure"] == "default"`; `craft_problems({"craft": {"maxTypeSteps": "four"}})` and `({"craft": {"nope": 1}})` each return one message naming the key.
- [ ] **Step 2: Run** `python3 scripts/kitconf.py --selftest` → fails on the new cases.
- [ ] **Step 3: Implement** the defaults, `craft_limits`, `craft_problems`, the `check` rule for `prototype.craftPass`, and the same two defaults in `kitconf.js`. `kitconf.py check` also prints the `craft_problems` of the DS profile. `measure` merges per sub-key.
- [ ] **Step 4: Document** two rows in `docs/config.md`: `prototype.craftPass` (default `true`, used by `prototype` step 6b) and `ds.json > craft` (the six keys, defaults, "the report says default when a key is missing", `regions` replaces the region list of `validation.py craft`).
- [ ] **Step 5: Run** `python3 scripts/kitconf.py --selftest` → `selftest OK`.
- [ ] **Step 6: Commit** `scripts/kitconf.py scripts/kitconf.js docs/config.md` — "kitconf: prototype.craftPass and ds.json craft defaults".

---

### Task 2: Judging functions in `validation.py`

**Files:**
- Modify: `skills/validate/scripts/validation.py` (new section "craft", `selftest`)

**Interfaces:**
- Consumes: `kitconf.craft_limits` (Task 1).
- Fact shape produced by the browser (Task 3) and consumed here, one dict per view: `{"screen": str, "state": str, "vp": int, "mode": str, "regions": [Region], "rendered": {"fontSize": [{"px": float, "sel": str}], "space": [...], "radius": [...]}, "scale": {"fontSize": [float] | None, "space": [float] | None, "radius": [float] | None}}`. `Region = {"sel": str, "sizes": [float], "weights": [int], "columns": [{"sel": str, "lefts": [float]}], "measures": [{"sel": str, "charsPerLine": float}], "groups": {"inside": [float], "between": [float]} | None, "headings": [{"sel": str, "above": float, "below": float}]}`. `scale[kind]` is `None` when `tokens.roles` has no such role.
- Produces: `CRAFT_CODES = ("CR-01", "CR-02", "CR-03", "CR-04", "CR-05", "CR-06", "CR-07")`; `craft_judge(views: list, limits: dict, source: dict) -> list[dict]` returning one row per code: `{"code", "status", "checked": int, "failed": int, "places": [str] (at most 3, "<screen> · <state> · <vp> · <region sel>: <value>"), "limit": str, "source": "default" | "ds.json"}`. Status: `N/A` when `checked == 0`; `Pass` when `failed == 0`; `Missing` when `failed == checked`; else `Partly`. CR-07 returns status `Pass`, `Deviates from the DS` or `Can't tell` (a kind whose `scale` is `None`, or no rendered value to compare) and lists off-scale values in `places`; tolerance 0.5 px.
- Rules: CR-01 fails when `len(sizes) > maxTypeSteps`; CR-02 when `len(weights) > maxWeightSteps`; CR-03 when `max(lefts) - min(lefts) > alignTolerancePx` for a column of two or more blocks; CR-04 when a measure is outside `measure.min`..`measure.max`; CR-05 when a region has groups and `median(between) / median(inside) < groupGapRatio`; CR-06 when `above < headingGapRatio * below`. One check per region (per column, measure or heading for CR-03, 04, 06). `source` of a row is `"ds.json"` only when every key its rule reads came from `ds.json`.

- [ ] **Step 1: Write failing selftest cases** in `selftest()`: a view with a region of five sizes and `maxTypeSteps` 4 → CR-01 `Missing` with one place; a second region with three sizes → CR-01 `Partly`; empty `regions` → every CR-01..06 row `N/A`; a column with lefts `[0, 7, 0]` → CR-03 `Missing`, lefts `[0, 0.5]` → `Pass`; measure `130` → CR-04 `Missing`, `70` → `Pass`; heading above 4 below 24 → CR-06 `Missing`, above 24 below 8 → `Pass`; groups inside `[8, 8]` between `[10]` → CR-05 `Missing`, between `[24]` → `Pass`; CR-07 with `scale["fontSize"] = [12, 14, 16]` and a rendered 13 px → `Deviates from the DS`, with `scale["radius"] = None` and rendered radius values → `Can't tell` for that kind; `source` shows `"default"` for a key absent from `ds.json`.
- [ ] **Step 2: Run** `python3 skills/validate/scripts/validation.py --selftest` → fails.
- [ ] **Step 3: Implement** `craft_judge` and the helpers it needs as pure functions (no I/O, no browser).
- [ ] **Step 4: Run** the selftest → `selftest OK`.
- [ ] **Step 5: Commit** `skills/validate/scripts/validation.py` — "validation.py: craft judging functions".

---

### Task 3: `validate.js --craft` and `validation.py craft`

**Files:**
- Modify: `skills/validate/scripts/validate.js` (usage text, header comment, `CRAFT` flag beside `SHOTS_ONLY`, `craftFacts`, the screen loop), `skills/validate/scripts/validation.py` (`cmd_craft`, `craft_report`, argparse `craft`), `skills/validate/SKILL.md` (one paragraph "Craft measure" under "Shots of one change"), `locales/en/validate.json`, `locales/vi/validate.json`, `tests/e2e.py`

**Interfaces:**
- Consumes: the fact shape of Task 2; `kitconf.craft_limits`; `entry_url`, `mode_setup`, `vdir`, `artifacts_root`, `shown`, `die` (exist).
- Produces: `node validate.js … --craft [--only S01,S02] --craft-roles '<json {"fontSize": "--acme-font-size-", "space": "...", "radius": "..."}>' [--craft-regions '<json list of selectors>']`: like `--shots-only` (no page checks, focus, axe, flows, no screenshot) plus `item.craft` = one view dict of Task 2 (`screen`, `state`, `vp`, `mode` come from the item). `async function craftFacts(page, roles, regions) -> {regions, rendered, scale}`. A region is a landmark, `section`, `dialog`, a DS card root or a direct child of the content root, unless `--craft-regions` is given; hidden, zero-size and off-canvas elements are ignored; measure counts only text blocks of two or more lines; the scale of a role is every custom property with that prefix defined on `:root`, resolved to px (rem times the root font size).
- Produces: `validation.py craft --app <id> [--screens S01,S02] [--viewports 1280,390] [--url U] [--json <file>] [--artifacts <dir>] [--dir <dir>]`. Writes `<paths.validation>/<app>/craft/<YYYY-MM-DD>/craft.json` (facts and rows) and `craft.md` (a table `Code | Item | Status | Checked | Failed | Limit | Where`, "default" beside a limit that came from the kit; plus a line "CR-08 and CR-09: read the validate report"). Prints at most three lines: counts per status, the worst places, the path of `craft.md`. A view with no facts (`fatal`) → `ERROR:` naming it, exit 1. `craft_report(cfg, rows, meta) -> str` text through `t(cfg, "validate.craft.*")`; `CRAFT_CODES` titles come from the same keys.

- [ ] **Step 1: Write the failing e2e check** in `tests/e2e.py` (browser section, after the `--shots-only` checks): write `craft/index.html` (inline `px` values, it is a fixture, not a DS page) with `<main>` holding: a section with five font sizes and four weights; a column of three blocks with left edges 0, 7 and 0 px; a paragraph that renders about 130 characters per line at 1280; an `h2` with 4 px above and 24 px below; a one-line label (must not count for the measure); a `hidden` element with `font-size:99px`; and a second, clean section (two sizes, aligned, 70 characters per line). Run `validation.py craft --app acme-web --dir <chg> --viewports 1280` with a two-screen plan. Assert from `craft.json`: CR-01 `Partly`, CR-02 `Partly`, CR-03 `Partly`, CR-04 `Partly`, CR-06 `Partly`; `99` appears in no region's `sizes`; the measure list holds the paragraph only; the printed output has at most three lines and names `craft.md`; a plan with an empty page gives `N/A` rows; `--screens S99` stops with `ERROR` naming `S99`.
- [ ] **Step 2: Run** `python3 tests/e2e.py` → the new check FAILS (unknown command).
- [ ] **Step 3: Implement** the flag and `craftFacts` in `validate.js` (reuse `openPage`, `settle`, `prepareJs`, the step runner and the theme setters exactly as the screen loop does; no threshold in JS).
- [ ] **Step 4: Implement** `cmd_craft` and `craft_report` in `validation.py`: build the command like `cmd_snap` (same `--url`, `--viewports`, `--modes` first mode, `--theming`, `--set-theme`), pass `--craft-roles` from `ds.json > tokens.roles` (`fontSize`, `spacing` as `space`, `radius`) and `--craft-regions` from `limits["regions"]`, read `results.json`, call `craft_judge`, write the two files.
- [ ] **Step 5: Add** the `validate.craft.*` strings to both locale files (same keys; Vietnamese translated), and the `validate` SKILL.md paragraph: "`validation.py craft` measures the CR-01 to CR-07 items for `review` critique and `prototype` step 6b; it never writes a baseline".
- [ ] **Step 6: Run** `python3 tests/e2e.py` → the new checks PASS and no earlier check changes; run `python3 skills/validate/scripts/validation.py --selftest` (locale key parity included) → OK.
- [ ] **Step 7: Commit** the files above — "validate: craft measure mode and validation.py craft".

---

### Task 4: `craft.md` and the NOTICE

**Files:**
- Create: `skills/review/references/craft.md`, `skills/review/references/NOTICE`
- Test: `tests/e2e.py` (text checks)

**Interfaces:**
- Consumes: `validation.CRAFT_CODES` (Task 2).
- Produces: `craft.md` in this order: source line (as `heuristics-rubric.md` has), reader note (Aesthetic-Usability Effect: a Craft Pass never raises an H score), tier A table (`Code | Item | Script | Threshold key`, `CR-01`..`CR-09`, "yes" exactly for `CRAFT_CODES`), tier B (`CR-20`..`CR-32`, each with Source · How to check · Fail signs · Fix with DS components), tier C (how to read `dos` and `references`, the `DM-n` rule, the `(observed: …)` cap, "write once under the CR code"), "AI slop signs" table `sign | CR code | how to see it`, status and severity rules (cap at Should fix). Each source named in the spec is cited by principle name; before writing an item, read the named source page or Impeccable file and rewrite its idea in kit words. `NOTICE` holds the spec's source table and the Impeccable commit hash.

- [ ] **Step 1: Write failing e2e text checks:** `craft.md` exists; every code `CR-01`..`CR-09` and `CR-20`..`CR-32` appears once as a row key; the tier A rows marked `yes` are exactly `validation.CRAFT_CODES`; every tier B item has the four labels; every `CR-` code in the slop table is defined; no line of `craft.md` quotes more than 25 words inside quotation marks; `NOTICE` contains `66b4191885c0b9bbda07247e85fc13d55e624470` and each source name.
- [ ] **Step 2: Run** `python3 tests/e2e.py` → FAIL (file missing).
- [ ] **Step 3: Write** `craft.md` and `NOTICE`. Take the slop list from the Impeccable files named in the spec, rewritten; each sign maps to one or more CR codes already defined.
- [ ] **Step 4: Run** `python3 tests/e2e.py` → PASS.
- [ ] **Step 5: Commit** the three files — "review: craft checklist reference and NOTICE".

---

### Task 5: Critique mode wiring

**Files:**
- Modify: `skills/review/references/critique.md` (steps 2, 3, 4), `skills/review/references/heuristics-rubric.md` (line 5), `skills/review/SKILL.md` (description, step 0 critique row, Rules line)
- Test: `tests/e2e.py`

**Interfaces:**
- Consumes: `craft.md` (Task 4), `validation.py craft` (Task 3).
- Produces: critique step 2 "always: `craft.md` with the rubric"; step 3 "rendered screen → `python3 <kit>/skills/validate/scripts/validation.py craft --app <id> --screens <ids>`; without a browser tier A is Can't tell"; step 4 report item "Craft" table `Code | Item | Status | Note` after the screen checklist tables; the severity cap; the "write once under the CR code" rule; "no overall score" unchanged. `heuristics-rubric.md` line 5 reads: style follows the DS; visual craft inside the DS is `craft.md`.

- [ ] **Step 1: Write failing e2e text checks:** `critique.md` names `craft.md`, `validation.py craft`, "Should fix" cap and the Craft table; `heuristics-rubric.md` names `craft.md`; `review/SKILL.md` description contains "visual craft"; none of the three files mentions "score" next to "Craft" in a way that creates a total (grep for `Craft score`, `% of items` → absent).
- [ ] **Step 2: Run** `python3 tests/e2e.py` → FAIL.
- [ ] **Step 3: Edit** the three files. Keep `description` within the existing style and keep the "Also use for the same request in any language." ending.
- [ ] **Step 4: Run** `python3 tests/e2e.py` → PASS.
- [ ] **Step 5: Commit** — "review: critique loads craft.md and reports a Craft group".

---

### Task 6: `prototype` craft pass

**Files:**
- Modify: `skills/prototype/SKILL.md` (new step 6b, step 7 report line, Rules line unchanged)
- Test: `tests/e2e.py`

**Interfaces:**
- Consumes: `prototype.craftPass` (Task 1), `validation.py craft` (Task 3), `craft.md` (Task 4).
- Produces: step "6b. Craft pass" after step 6: when `kit.config.json > prototype.craftPass` is not `false`, run `python3 $V craft --app <id> --screens <ids of this wave>`, read tier B and the slop table of `craft.md` for those screens, write the findings under a report heading "Craft"; edit nothing; unattended runs do it too. `false` → one line in the report saying it was skipped and why. Step 7 report lists the Craft findings and the path of `craft.md`.

- [ ] **Step 1: Write failing e2e text checks:** `prototype/SKILL.md` has "Step 6b", `craftPass`, `$V craft`, "edit nothing" (or the exact sentence used), and the report bullet.
- [ ] **Step 2: Run** `python3 tests/e2e.py` → FAIL.
- [ ] **Step 3: Edit** `SKILL.md`; the pass reuses step 6's screen list and never repeats step 6's checks.
- [ ] **Step 4: Run** `python3 tests/e2e.py` → PASS.
- [ ] **Step 5: Commit** — "prototype: read-only craft pass after validate".

---

### Task 7: Default `dos` in `design.py init`

**Files:**
- Modify: `skills/context/scripts/design.py` (`skeleton`, `--selftest`), `locales/en/context.json`, `locales/vi/context.json`, `skills/context/SKILL.md` (DESIGN.md setup step 1), `tests/e2e.py`

**Interfaces:**
- Produces: `dos_defaults(cfg) -> list[str]`: five lines `- <text> (observed: kit default)` from keys `context.design.dos.1`..`context.design.dos.5`. Texts (English): one primary action per region, secondary actions quieter; never a card inside a card; an icon only when it carries meaning or has a visible label; few font sizes and weights inside one region; left-aligned paragraphs of comfortable length. `skeleton(cfg)` puts them under the existing `dos` prompt. The literal `(observed:` stays English in the Vietnamese file because `OBSERVED` matches it.

- [ ] **Step 1: Write failing selftest cases:** a fresh `skeleton(cfg)` parsed with `parse()` has `dos["observed"] == 5`; `init` on an existing file leaves it byte-identical; `check` prints a NOTE that counts five observed items; `pack` with `dos` confirmed drops all five and reports `observed_dropped == 5`; both locales have the same five keys.
- [ ] **Step 2: Run** `python3 skills/context/scripts/design.py --selftest` → fails.
- [ ] **Step 3: Implement** `dos_defaults`, the `skeleton` change, the locale strings (Vietnamese translated), and one sentence in `context/SKILL.md`: "`init` seeds five default `dos` marked `(observed: kit default)`; delete or confirm them".
- [ ] **Step 4: Run** the selftest → OK; `python3 tests/e2e.py` still passes its DESIGN.md checks (update any that count observed items).
- [ ] **Step 5: Commit** — "context: design.py init seeds default dos".

---

### Task 8: `explore` axes of difference

**Files:**
- Modify: `skills/explore/scripts/explore.py` (`cmd_init`, `check_errors`, compare page, `--selftest`), `skills/explore/SKILL.md` (step 2, Rules), `locales/en/explore.json`, `locales/vi/explore.json`, `tests/e2e.py`

**Interfaces:**
- Produces: `explore.py init … --axes density,layout,motion` (any subset); `directions.json` gets top-level `"axes": [..]` and each direction `"axes": {"<axis>": ""}`. `axis_options(cfg) -> {"density": [values of ds.json > theming.density.values], "layout": [pattern ids from catalog patterns], "motion": [duration token names under tokens.roles.duration]}`. `axis_errors(options: dict, axes: list, direction: dict) -> list[str]`: ERROR for an empty value, a `density` or `motion` value not in options, an axis whose options are empty for `density` or `motion` (the DS offers none); `layout` outside the patterns is a WARN-level message in the `warns` list of `check_errors`, not an error. `compare.html` prints `axis: value` under each direction. `brief.md` template gains a line listing the chosen axes. Directions must still differ in structure: `SKILL.md` step 2 and Rules say axes add to that difference and never replace it.

- [ ] **Step 1: Write failing selftest cases:** `axis_errors` for a density value not in the DS; a motion axis on a DS with no duration role; an empty value; a valid set → `[]`; `init --axes density,bogus` stops with `ERROR:` naming `bogus`; `compare` output contains the axis value; locale key parity.
- [ ] **Step 2: Run** `python3 skills/explore/scripts/explore.py --selftest` → fails.
- [ ] **Step 3: Implement** the pieces above; no `--axes` keeps every earlier output byte-identical.
- [ ] **Step 4: Run** the selftest → OK; `python3 tests/e2e.py` explore checks → PASS (add one case that runs `init --axes density`, fills the axis, `check`, `compare`).
- [ ] **Step 5: Commit** — "explore: named axes of difference".

---

### Task 9: Release 0.20.0, full test run, worked example, PR

**Files:**
- Modify: `CHANGELOG.md`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `README.md` (the `review` and `prototype` rows and the references sentence), `tests/e2e.py` (version line 195–197 to `0.20.0`)

- [ ] **Step 1: Write** the CHANGELOG entry `## 0.20.0 · <date>` in the form of 0.19.0: why, Added (craft.md and NOTICE, `validate.js --craft`, `validation.py craft`, `prototype.craftPass`, `ds.json > craft`, critique Craft group, `prototype` step 6b, default `dos`, explore axes), **Not done on purpose** (no new rule or level change; no score; no vendored or enabled outside skill; no auto-fix; `CR-08` and `CR-09` read from `validate`, not measured twice; Figma input is PR 2), **Upgrade** (a kit update brings it; a project may add `ds.json > craft`; `design.py init` does not touch an existing DESIGN.md), Tests line.
- [ ] **Step 2: Bump** the three version files and the e2e pin; update the README rows.
- [ ] **Step 3: Run** `python3 tests/e2e.py`, then each selftest listed in `SELFTESTS`, then `python3 scripts/rules.py conflicts` → all pass. Save the output.
- [ ] **Step 4: Worked example.** Build the e2e fixture project (adopt + kickoff, as `tests/e2e.py` does) from `templates/html`, add a screen with a crowded block, run `validation.py craft`, and write the critique of that screen following `critique.md` with the Craft table. Keep it in the PR description, not in the repo.
- [ ] **Step 5: Commit** "0.20.0: craft checklist, craft pass, default dos, explore axes". Push `feat/review-craft-checklist`.
- [ ] **Step 6: Open the PR** (not merged by me). Title: `Craft checklist for review and a craft pass in prototype`. Body mirrors the repo PR template if there is one, with: summary, the "Not done on purpose" and "Upgrade" text of the CHANGELOG, the pasted test output, the worked example, and the open questions from the spec still unanswered. End the body with the two attribution lines of this session.

---

## Self-review notes
- Spec coverage: §1 craft.md → Task 4; §2 sources and NOTICE → Task 4; §3 critique → Task 5; §4 measure mode and `ds.json > craft` → Tasks 1–3; §5 craft pass → Task 6; §6 default `dos` → Task 7; §7 explore axes → Task 8; release and example → Task 9.
- Plan-level calls: no `review.json` strings (a critique is written in the conversation, so no script writes Craft text; the spec listed `review.json` for that); `kitconf.py` carries `craft_limits` so both `validation.py` and later callers read one source; CR-08 and CR-09 get no code, only text.
