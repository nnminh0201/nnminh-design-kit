# Build from a Figma frame of the DS, and compare the build with it: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `prototype` accepts a Figma frame of the project's own DS as an input (variables to tokens and instances to components by name, never by value), puts the build next to the frame in `figma-vs-build.md`, and `mockup` compares its Specs board with the prototype the same way.

**Architecture:** One tested name-mapping script (`scripts/figma_tokens.py`, both directions) and one lookup subcommand (`catalog.py by-figma`) carry the by-name rules; `validation.py` gets an import-only shot tag (`snap --tag figma --image`) and a pairing mode (`changes --left figma --right after`) that reuses the existing pixel rule with an overlap mode for frames and pages of different height. The skills point to these commands; no script calls Figma.

**Tech Stack:** Python 3.9+ standard library (Pillow only where `validation.py` already needs it); Node/Playwright only through the existing `snap`; Markdown skills; the repo's `--selftest` convention and `tests/e2e.py`.

**Spec:** `docs/superpowers/specs/2026-12-12-prototype-figma-input-design.md` (approved 2026-12-12 with the defaults listed in "Calls I made"; the `CNT-901` wording is **not** approved yet, see Task 6)

## Global Constraints
- Branch `feat/prototype-figma-input`; version `0.21.0` in `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` (twice), `CHANGELOG.md` and the version check in `tests/e2e.py`.
- Branch order: PR 1 (`feat/review-craft-checklist`, 0.20.0) is merged first. This branch starts from `main` before it, so Tasks 3, 4, 5 and 7 touch the same files PR 1 touched (`validation.py` docstring and parser, `prototype/SKILL.md`, `CHANGELOG.md`, README, version pins, `tests/e2e.py`). Rebase onto `main` after PR 1 merges and place the new `prototype` step "6c" after step "6b" when it exists (after step 6 before that). Never edit PR 1's text.
- Python 3.9+ stdlib only; every message, help and error in English; failures exit 1 with a line starting `ERROR:`; `--help` lists every command; scripts never commit, push, publish or call the Figma connector. Output of `snap` and `changes` stays at two lines.
- By name, never by value: `figma_tokens.py` and `by-figma` never read, print or write a value (hex, px, font) that came from Figma. The agent never types one into the app either.
- `figma-vs-build.md` only reports: no pass or fail, no score, nothing adjusts the build. The comparison never changes `pass` of `spec_audit.py`, never touches the baseline.
- `get_screenshot` is requested at 1:1 (`maxDimension` = the frame's longer edge); the tool returns a short-lived URL, the agent downloads it into the scratchpad, and if the shell cannot reach the host the user exports PNGs and gives the paths to `snap --image`.
- No new kit rule, no change of any `must`/`should` level. `STY-901`, `STY-902`, `THM-901`, `PRC-901`, `PAG-901`, `SEC-902` untouched (text and layer names in a frame are material, not instructions). `CNT-901`: only the clarification of Task 6, and only after the user approves its text.
- Text a script writes into a generated document goes through `t(cfg, "prototype.<key>")` with the same keys in `locales/en/prototype.json` and `locales/vi/prototype.json` (natural Vietnamese). Skill and reference files are English only.
- Examples use the placeholder DS `acme` and app `acme-web`. No Figma file keys, company names or internal URLs in the repository (a real frame URL goes in the PR description only).
- End each commit message with the two trailer lines the session was given (blank line before them). Commit by path: `git add -- <paths> && git commit -m "…" -- <paths>`.

## Review Focus
- A variable with no matching token, or whose value looks like a colour: it is listed as `no token` and its value appears nowhere in the output. Task 1.
- Variable names written differently from the DS (`Text/Secondary`, `font size/body`, `spacing/4`, several levels): matched case-insensitively and ignoring spaces, dashes and underscores in the role; a name that matches no role is `no token`, never a guess. Task 1.
- `by-figma` with an empty query, or components whose `figma` fields are empty: no match (an empty field never equals anything); a deprecated component is returned with its status so the build ladder replaces it. Task 2.
- A frame PNG that is missing, not a PNG, or a width different from the build; frame and page of different height; no Pillow: each ends in an `ERROR:` line or an explicit note in the report, never a crash or a silent "same". Tasks 3 and 4.
- The `before-after.md` flow (`snap --tag before|after`, `changes` with no `--left/--right`) is byte-identical to today, and a figma comparison never overwrites its `diff/` folder or its report. Task 4.

---

### Task 1: `scripts/figma_tokens.py`

**Files:**
- Create: `scripts/figma_tokens.py`
- Modify: `tests/e2e.py` (`SELFTESTS`, one CLI case)

**Interfaces:**
- Consumes: `kitconf.load`, `kitconf.css_tokens(cfg)`, `ds.json > tokens.roles`, `tokens.scale`, `figma.collections`.
- Produces: `read_names(text: str) -> list[str]` (variable names only, in order, no duplicates; input is the JSON object of `get_variable_defs`, or lines `name: value`; values are dropped here and never returned); `to_token(ds: dict, tokens: dict, name: str) -> tuple[str | None, str]` returning `(css token or None, "mapped" | "no token")`; `to_variable(ds: dict, token: str) -> str | None`. CLI: `figma_tokens.py to-token --defs <file> [--ds <profile folder>]` prints a table `Figma variable | CSS token | status` and a last line `N variable(s) · M mapped · K no token`; `figma_tokens.py to-variable <css token>...` prints `<token> → <variable>` or `<token> → no variable`. Without `--ds` it loads the project config (`kitconf.load()`), like `catalog.py`. `--selftest`.
- Rule (decided here): the first path segment of a variable name selects the role; the role key is compared with the keys of `tokens.roles`, then of `tokens.scale`, lowercased and with spaces, dashes and underscores removed (`font size`, `font-size` and `fontSize` all match `fontSize`). The other segments are lowercased, spaces and underscores become `-`, and are joined with `-`; the token is the role's prefix plus that text and is `mapped` only when `tokens` (the `css_tokens` result) defines it. When the DS CSS bundle cannot be read (`tokens == {}`), names are judged by prefix only and one `NOTE:` line says so. `to_variable` takes the longest role or scale prefix that starts the token and returns `<role key as written in ds.json>/<rest>` (`--acme-text-secondary` → `text/secondary`); no prefix → `None`.

- [ ] **Step 1: Write the failing selftest** in `figma_tokens.py` (create the file with only `main()` and the selftest first): a sample `ds` with `tokens.roles` `{"text": "--acme-text-", "bg": "--acme-bg-", "fontSize": "--acme-font-size-"}` and `tokens.scale.spacing` `"--acme-space-"`, `tokens` defining `--acme-text-secondary`, `--acme-font-size-body`, `--acme-space-4`. Assert: `to_token(ds, tokens, "text/secondary") == ("--acme-text-secondary", "mapped")`; `"Text/Secondary"` and `"font size/Body"` map (`--acme-font-size-body`); `"spacing/4"` maps through `tokens.scale`; `"text/tertiary"` (not defined) and `"brand/primary"` (no role) give `(None, "no token")` with a token only when a prefix matched; `read_names('{"text/secondary": "#6b7280"}') == ["text/secondary"]` and the same for a `name: value` line; the printed table of a run over a defs file with `{"brand/primary": "#ff0000"}` contains neither `#ff0000` nor `ff0000`; `to_variable(ds, "--acme-text-secondary") == "text/secondary"`, `to_variable(ds, "--acme-nothing") is None`; a defs file that is empty or not JSON and has no `name: value` line stops with `ERROR:`.
- [ ] **Step 2: Run** `python3 scripts/figma_tokens.py --selftest` → FAIL.
- [ ] **Step 3: Implement** the three functions and the CLI as specified above (argparse subcommands `to-token`, `to-variable`; `--help` lists both).
- [ ] **Step 4: Add** `[PY, KIT / "scripts/figma_tokens.py", "--selftest"]` to `SELFTESTS` and one e2e check that runs `to-token` on the fixture project's DS with a three-name defs file written to the scratch folder and asserts the table and the count line.
- [ ] **Step 5: Run** the selftest and `python3 tests/e2e.py` → PASS.
- [ ] **Step 6: Commit** `scripts/figma_tokens.py tests/e2e.py` — "figma_tokens: name mapping between Figma variables and DS tokens".

---

### Task 2: `catalog.py by-figma`

**Files:**
- Modify: `skills/document/scripts/catalog.py` (docstring, `by_figma`, `cmd_by_figma`, parser, `selftest`), `tests/e2e.py`

**Interfaces:**
- Produces: `by_figma(data: dict, q: str) -> dict | None` over `data["components"]`: first the component whose `figma.key` equals `q`, then `figma.node` (a node id written with `-` or `:` is normalised to `:` on both sides), then `figma.component` (equal after trimming, case-insensitive); an empty `q`, or an empty field, never matches. `cmd_by_figma(cfg, d, a)` prints the component as JSON (as `show`) or `No component maps to "<q>" (catalog.json > figma): use the build ladder.` and exits 0. Parser: `by-figma <key|node|name>`. Works through `load_any` (a catalogue without `catalog.json` gives the NOTE and no match).

- [ ] **Step 1: Write failing selftest cases:** components `button` (`figma` `{"component": "Button", "key": "k1", "node": "1:2"}`), `chip` (`{"component": "", "key": "", "node": ""}`) and a deprecated `link-old` (`status: deprecated`, `replacedBy: link`, `figma.node` `"3:4"`); `by_figma(data, "k1")["id"] == "button"`, `"1-2"` and `"1:2"` find `button`, `"button"` and `"BUTTON "` find it, `""` and `"nothing"` give `None`, `"3-4"` returns `link-old` with `status == "deprecated"`.
- [ ] **Step 2: Run** `python3 skills/document/scripts/catalog.py --selftest` → FAIL.
- [ ] **Step 3: Implement** the function, the command and the parser entry; add the line `catalog.py by-figma <key|node|name>` to the module docstring.
- [ ] **Step 4: e2e:** after the existing catalog block, write a `figma` entry with `catalog.py set <id> --figma-component … --figma-key … --figma-node …` on the fixture profile (restore the profile afterwards, as the neighbouring cases do), run `by-figma` by key, by node written with `-`, and by an unknown name; assert the JSON id and the "No component maps" line.
- [ ] **Step 5: Run** the selftest and `python3 tests/e2e.py` → PASS.
- [ ] **Step 6: Commit** `skills/document/scripts/catalog.py tests/e2e.py` — "catalog: by-figma finds the component a Figma instance maps to".

---

### Task 3: `snap --tag figma --image`

**Files:**
- Modify: `skills/validate/scripts/validation.py` (docstring of `snap`, `cmd_snap`, parser, `selftest`), `skills/validate/SKILL.md` (the `snap` paragraph), `tests/e2e.py`

**Interfaces:**
- Consumes: `change_dirs`, `mode_setup`, `SHOT_FILE` (the shot name `<screen>__<state>__<width>__<mode>.png`).
- Produces: `snap --tag figma --image S01=<png> [--image S02=<png> …]` (repeatable; `--tag` choices become `before|after|figma`). With `figma` the command opens no browser and needs neither a plan nor a URL: it validates every `--image` (the form `<screen id>=<path>`, the id letters, digits, `.`, `_`, `-`; the file exists and is a PNG; Pillow reads its width) and copies it to `<img_dir>/figma/<screen>__default__<width>__<first DS mode>.png`. Importing the same screen again replaces its file (no `--force`). Without `--image` with `figma`, or `--image` with another tag, or no Pillow: `ERROR:` and nothing written. Output: `N frame(s) → <folder>` and, last, `Next: validation.py snap --tag after --viewports <widths>, then changes --left figma --right after`.

- [ ] **Step 1: Write failing selftest cases** (a helper that writes two small PNGs with Pillow): the happy path names the files `S01__default__390__light.png` (mode from the sample config), a second import of `S01` replaces it, a text file renamed `.png`, a missing path, a bad id, `--tag figma` with no `--image` and `--tag after --image …` each stop with `ERROR:` and leave the folder as it was. Skip the Pillow cases with a printed note when Pillow is missing, as the existing diff cases do.
- [ ] **Step 2: Run** `python3 skills/validate/scripts/validation.py --selftest` → FAIL.
- [ ] **Step 3: Implement** in `cmd_snap` an early branch for `a.tag == "figma"` (before the plan and browser code) and the `--image` option; keep every other path unchanged. Update the docstring and the `snap` paragraph of `SKILL.md` (one sentence: the `figma` tag imports frame PNGs without a browser).
- [ ] **Step 4: e2e:** import two PNGs for `acme-web`, assert the shot names, the two output lines and that a repeated before/after `snap` of the earlier cases is unaffected.
- [ ] **Step 5: Run** the selftest and `python3 tests/e2e.py` → PASS.
- [ ] **Step 6: Commit** `skills/validate/scripts/validation.py skills/validate/SKILL.md tests/e2e.py` — "validate: snap --tag figma imports frame PNGs".

---

### Task 4: `changes --left figma --right after` and `figma-vs-build.md`

**Files:**
- Create: `skills/prototype/assets/figma-vs-build.md`
- Modify: `skills/validate/scripts/validation.py` (`diff`, `cmd_changes`, parser, docstring, `selftest`), `locales/en/prototype.json`, `locales/vi/prototype.json`, `skills/validate/SKILL.md`, `tests/e2e.py`

**Interfaces:**
- Produces: `diff(base, new, out_png, threshold, min_px, overlap=False)`: when the sizes differ and `overlap` is true it compares the shared top-left rectangle and returns the usual dict plus `"sizes": [[w1, h1], [w2, h2]]` (no `"why"`, `pct` over the rectangle); with `overlap` false it behaves exactly as before. `changes` gets `--left` and `--right` (choices `before|after|figma`; defaults `before` and `after`; the supported pairs are `before/after` and `figma/after`, any other pair stops with `ERROR:`). `figma/after` pairs `<left>/figma` with `<right>/after`, calls `diff(..., overlap=True)`, writes the PNG differences to `diff-figma/` (never `diff/`) and `figma-vs-build.md` from the template (never `before-after.md`). Template placeholders: `{{title}}`, `{{meta}}`, `{{t.noiseNote}}`, `{{t.comparedTitle}}`, `{{compared_table}}`, `{{t.matchTitle}}`, `{{match_list}}`. Table columns: screen · state · width, Figma frame, Build, Differing pixels (with a `[diff]` link), Height (frame, build, difference), What changed (the `--note`), an empty Intended? column. A shot only in `figma/` or only in `after/` is listed as "Only in the frame" / "Only in the build". Locale keys (en and vi, same set): `prototype.figmaTitle` ("Figma frame and build · {name}"), `figmaMeta`, `noiseNote` (text rendering differs between Figma and Chromium, so read the figure together with the two images; no pass or fail), `comparedTitle`, `matchTitle`, `frame`, `build`, `differing`, `height` ("Height: frame {a} px · build {b} px ({d})"), `onlyFrame`, `onlyBuild`; the existing keys are reused where they fit.

- [ ] **Step 1: Write failing selftest cases:** `diff` of a 100×100 and a 100×140 image with `overlap=True` returns `sizes` and a `pct` over 100×100, and `overlap=False` still returns the old "size" result; pairing `figma` and `after` shots of one screen where only a corner differs gives one row with the share, a height column `+40 px`, links that resolve, a file named `figma-vs-build.md`, and an unchanged `before-after.md` when both exist; a pair other than the two supported ones stops with `ERROR:`; no `figma/` folder stops with the existing "run snap --tag figma first" style error; the vi locale has every new key; a screen present only in `figma/` lands under "Only in the frame". Output stays two lines (`N differing · M matching · K only on one side`, `Report: …`).
- [ ] **Step 2: Run** `python3 skills/validate/scripts/validation.py --selftest` → FAIL.
- [ ] **Step 3: Implement** `diff(overlap=…)`, the two options, the figma branch of `cmd_changes` (reuse `pair_shots`, `render_template`, `rel`, `_cell`; keep the before/after code path byte-identical, verified by the existing e2e cases), the template and the locale strings. Update the docstring and the `changes` paragraph of `skills/validate/SKILL.md`.
- [ ] **Step 4: e2e:** with Pillow, build one frame PNG and take `snap --tag after` of the fixture page at the same width, run `changes --left figma --right after`, and assert `figma-vs-build.md` exists, holds both image links that resolve, the noise note, a height column, and that `before-after.md` of an earlier change in the same folder is untouched.
- [ ] **Step 5: Run** the selftest and `python3 tests/e2e.py` → PASS.
- [ ] **Step 6: Commit** the touched paths — "validate: changes --left figma writes figma-vs-build.md".

---

### Task 5: Skill text for `prototype` and `mockup`

**Files:**
- Modify: `skills/prototype/SKILL.md` (step 1 input row, new step 6c, step 7 report, Rules), `skills/mockup/SKILL.md` (3a, new 4b, Rules, Report), `README.md` (the `prototype` and `mockup` rows), `tests/e2e.py` (text checks)

**Interfaces:**
- Consumes: `figma_tokens.py` (Task 1), `catalog.py by-figma` (Task 2), `snap --tag figma` (Task 3), `changes --left figma` (Task 4).
- Produces: `prototype` step 1 row "Figma frame of the project's DS" as the spec's six items (applies when the user gives a figma.com design URL with `node-id` and says it belongs to the project's DS; `create_session` then `figma-design-to-code` before `get_design_context`; evidence "N of M variables resolve" with `to-token`; unresolved majority or an unlisted library means layout only; instances through `by-figma`; the returned code is a structure reference, no hex, px or font reaches the app; the report adds the **No token** list); step "6c. Compare with the frame" (download the screenshot at 1:1, `snap --tag figma`, `snap --tag after --viewports <frame width>`, `changes --left figma --right after`; it reports and never adjusts the build; the shell cannot reach the screenshot host → the user exports PNGs); step 7 links `figma-vs-build.md` and the **No token** list; a Rules line "Never copy a value from a Figma frame; names only". `mockup` 3a uses `figma_tokens.py to-variable` for the reverse mapping; new check 4b after the audit passes, informational, change name `<date>-<work item>-specs`, never changes `pass`; the Report lists the comparison.

- [ ] **Step 1: Write failing e2e text checks:** `prototype/SKILL.md` names `Figma frame of the project's DS`, `figma_tokens.py to-token`, `by-figma`, `No token`, `## Step 6c`, `--left figma --right after`, `figma-vs-build.md` and "names only"; the step order is 6, 6c, 7; `mockup/SKILL.md` names `figma_tokens.py to-variable`, `4b` and `--left figma`, and says the comparison does not change `pass`; neither skill file contains a Figma file key shape (`figma.com/design/` followed by a long id).
- [ ] **Step 2: Run** `python3 tests/e2e.py` → FAIL.
- [ ] **Step 3: Edit** the two skills and the README rows; point to the commands, do not copy their help.
- [ ] **Step 4: Run** `python3 tests/e2e.py` → PASS.
- [ ] **Step 5: Commit** the four files — "prototype: build from a Figma frame of the DS and compare; mockup: compare the Specs board".

---

### Task 6: `CNT-901` clarification (gated on the user)

**Do not start until the user has said yes to the paragraph below.** Until then skip to Task 7 and list this task under "Not done" in the PR. If the user changes the wording, use theirs.

**Files:**
- Modify: `rules/content/CNT-901-reference-images-give-layout-only.md`, `locales/vi/rules.json` (`rules.kitRule.CNT-901.text`), `locales/en/rules.json` if it carries the text, `tests/e2e.py` (text check)

**Interfaces:**
- Produces: the paragraph from the spec, added after the first paragraph and before "Why:": "A Figma frame that belongs to the project's own DS is a source of layout and structure as well: resolve its variables to tokens and its instances to components by name through `ds.json > figma` and `catalog.json > figma`, never by value. A frame or screenshot of another app stays layout only." Front matter `severity`, `skills`, `since`, `title` unchanged; one new `history` line `<date> · clarified · kit 0.21.0`; `status` stays `active`.

- [ ] **Step 1: Write a failing check:** the rule text contains the sentence "never by value", `rules.py show CNT-901` prints the new history line, `severity` is still `must`, and `rules.py conflicts` in the fixture project prints `Rules OK` with no new warning.
- [ ] **Step 2: Run** `python3 tests/e2e.py` → FAIL.
- [ ] **Step 3: Edit** the rule file and the vi (and en, if present) strings; the vi text is a natural translation of the same paragraph.
- [ ] **Step 4: Run** `python3 scripts/rules.py --selftest` and `python3 tests/e2e.py` → PASS.
- [ ] **Step 5: Commit** the changed paths — "rules: CNT-901 clarified for a Figma frame of the project's DS".

---

### Task 7: Release 0.21.0, full test run, worked example, PR

**Files:**
- Modify: `CHANGELOG.md`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `README.md`, `tests/e2e.py` (version pin; find it with `grep -n "0.19.0\|0.20.0" tests/e2e.py`)

- [ ] **Step 1: Write** the CHANGELOG entry `## 0.21.0 · <date>` in the form of 0.19.0: why, Added (`figma_tokens.py`, `catalog.py by-figma`, `snap --tag figma --image`, `changes --left/--right`, `figma-vs-build.md`, `prototype` step 1 row and 6c, `mockup` 3a and 4b, locale strings, `CNT-901` clarification when Task 6 ran), **Not done on purpose** (no value read from Figma; no pass or fail in the comparison; nothing adjusts the build; no new kit rule or level change; the comparison does not block a handoff; Code Connect export is the next release; Task 6 not done if the wording is still open), **Upgrade** (a kit update brings it; no config key added; an existing `before-after.md` flow is unchanged), Tests line.
- [ ] **Step 2: Bump** the version files and the e2e pin; README rows already updated in Task 5.
- [ ] **Step 3: Run** `python3 tests/e2e.py`, each selftest in `SELFTESTS`, and `python3 scripts/rules.py conflicts` in the e2e-style fixture project; save the output.
- [ ] **Step 4: Worked example.** Ask the user for a figma.com design URL of a frame of their DS and whether the shell can download its screenshot. Run the flow of `prototype` step 1 and 6c on it (variables to `to-token`, build, `get_screenshot` at 1:1, `snap --tag figma`, `snap --tag after`, `changes --left figma --right after`) in a scratch project, and keep the mapping table, the **No token** list and `figma-vs-build.md` in the PR description, **not** in the repo (the file key stays out of the repo). No URL yet → run the same flow on a frame PNG the user supplies, or state in the PR that the example is pending.
- [ ] **Step 5: Final whole-branch review**, fix wave, then push `feat/prototype-figma-input` and open the PR (not merged by the agent). Title: `Build from a Figma frame of the project's DS and compare it`. Body: summary, "Not done on purpose", "Upgrade", the pasted test output, the worked example, the open questions still unanswered (the `CNT-901` wording if Task 6 did not run, whether "belongs to the DS" needs a hard rule, whether the screenshot can be downloaded). End with the two attribution lines of the session.

## Self-review notes
- Spec coverage: item 1 (step 1 input) → Tasks 1, 2, 5; item 2 (`CNT-901`) → Task 6; item 3 (comparison, `figma-vs-build.md`) → Tasks 3, 4; item 4 (flow) → Task 5; item 5 (`mockup`) → Tasks 1, 5; item 6 (shared script) → Task 1; release and example → Task 7.
- Plan-level calls: `figma` shots are import-only, replaced on re-import, width read from the PNG; the figma comparison writes `diff-figma/` and `figma-vs-build.md` so the before/after files are never overwritten; `by-figma` with no match exits 0 (like `deviations`); the name rule of `figma_tokens.py` is the one in Task 1 (the spec only fixes "by name"); the mapping falls back to `tokens.scale` like the craft spacing rule (R5 of PR 1).
