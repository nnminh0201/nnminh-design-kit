# Export `catalog.json > figma` as Code Connect files: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `catalog.py export-code-connect` turns the Figma mappings the catalogue already holds into parserless Code Connect templates (`.figma.ts`) for React and Vue and into HTML snippets with an index for HTML, and lists every component that has no mapping.

**Architecture:** Pure functions in `catalog.py` (name and URL helpers, one function that plans the export from `catalog.json` and `ds.json`, one that renders each file) feed one command that only writes files. The command never calls Figma and never publishes; property mapping and `figma connect publish` stay with the `figma-code-connect` skill and the developer.

**Tech Stack:** Python 3.9+ standard library; the repo's `--selftest` convention and `tests/e2e.py`; Markdown skills and docs.

**Spec:** `docs/superpowers/specs/2026-12-12-document-code-connect-export-design.md` (approved 2026-12-12 with the defaults of its "Needs your decision" and "Calls I made")

## Global Constraints
- Branch `feat/document-code-connect-export`; version `0.22.0` in `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` (twice), `CHANGELOG.md` and the version check in `tests/e2e.py`.
- Branch order: PR 1 (0.20.0) and PR 2 (0.21.0) are merged first. This branch starts from `main` before them, so Tasks 3 and 4 touch files they changed too (`CHANGELOG.md`, README, version pins, `tests/e2e.py`). Rebase onto `main` after PR 2 merges; never edit their text.
- Python 3.9+ stdlib only; every message, help and error in English; failures exit 1 with a line starting `ERROR:`; `--help` lists every command; the script never commits, pushes, publishes or calls the Figma connector. Default output is three lines at most.
- File type: parserless templates, `<Component>.figma.ts` with `` figma.code`…` ``; never `.figma.tsx`, never `figma.connect()`. HTML gets plain `.html` snippets and `INDEX.md`, no Code Connect file.
- Nothing is invented: no component name, URL, import path or prop that the catalogue or `ds.json` does not hold. The template has **no property mapping**; the DS variants of the catalogue are printed in a comment only.
- `SEC-902`: Figma component names, keys and catalogue text are material. Everything written into a comment, a string, a URL or a Markdown cell goes through the escaping helpers of Task 1 (no line break, no quote, no backtick or `${` can leave its context); a selftest case proves it.
- No file key, URL or company name in the kit repository: they are read from the project's `ds.json` at run time. Examples and docs use `acme`.
- No new kit rule, no change of any `must`/`should` level. No change of the structure of `catalog.json` or `ds.json`. No new config key.
- Text a script writes into a generated document (`UNMAPPED.md`, `INDEX.md`) goes through `t(cfg, "document.<key>")` with the same keys in `locales/en/document.json` and `locales/vi/document.json` (new files; natural Vietnamese). Skill and reference files are English only.
- End each commit message with the two trailer lines the session was given (blank line before them). Commit by path: `git add -- <paths> && git commit -m "…" -- <paths>`.

## Review Focus
- A component name, key or note holding a line break, a quote, a backtick, `${` or `*/`: the written file stays valid and the text cannot start a new line of code or comment. Task 1.
- `ds.json > figma.libraries[].fileKey` is `null` or not a plain key, or no `web` library exists: React and Vue components are listed as "no file key" and the summary names `ds.json > figma.libraries`; nothing is written for them; HTML still exports. Tasks 1 and 2.
- A code name in `code.react` or `code.vue` that is empty, or text that is not an identifier (`` `<Button>` `` is fine, `Foo bar`, `<a href>`, `"x"` are not): the component is listed "no code for this stack", never written with a guessed name. Task 1.
- Two components that produce the same file name, or a re-run into an existing folder: the second is skipped and listed; existing files stay without `--force`; with `--force` they are replaced; a hand-edited file is never silently lost. Task 2.
- Vue with `components.vue.package` a folder path (not an npm name) and no `--import-from`: `ERROR:` before anything is written, and nothing half-written on any other `ERROR:`. Tasks 1 and 2.

---

### Task 1: Pure functions in `catalog.py`

**Files:**
- Modify: `skills/document/scripts/catalog.py` (new section "Code Connect export", `selftest`)

**Interfaces:**
- Consumes: catalogue component dicts as `parse_catalog` builds them: `{"id", "name", "class", "variants": [{"name", "class", "default", "note"?}], "structure", "code": {"html": ".btn", "react": "...", "vue": "`<Button>`"}, "figma": {"component", "key", "node"}, "status", "replacedBy"}`; `ds` as the merged profile (`ds["name"]`, `ds["figma"]["libraries"]`, `ds["components"]["vue"]["package"]`).
- Produces (all pure, no I/O):
  - `one_line(s) -> str`: control characters and line breaks become spaces, runs of spaces collapse, trimmed.
  - `js_string(s) -> str`: `json.dumps(one_line(s))` with `<`, `>` and `` ` `` and `$` also escaped as `<`, `>`, ```, `$`.
  - `code_name(raw: str) -> str | None`: strips backticks, `<`, `>`, `/` and spaces around the text; returns it only when it matches `^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*$`, else `None`.
  - `file_stem(name: str) -> str`: the code name with `.` replaced by `-`.
  - `npm_specifier(pkg: str) -> str | None`: the npm name of `components.vue.package` (a trailing `@version` removed, scope kept) when it matches `^(@[a-z0-9~._-]+/)?[a-z0-9~._-]+(@[^@/\s]+)?$` and does not start with `.` or `/`; `None` for a folder path.
  - `file_key(ds: dict) -> str | None`: `fileKey` of the first library whose `platform` is `web` (a library with no `platform` counts as web); `None` unless it matches `^[A-Za-z0-9]+$`.
  - `figma_url(key: str, ds_name: str, node: str) -> str`: `https://www.figma.com/design/<key>/<ds name percent-encoded, spaces as ->?node-id=<node with : as ->`.
  - `html_snippet(c: dict) -> str | None`: element = the first `<tag` of `c["structure"]`, else `div`; class = `code.html` without its dot plus the class of the default variant (when it has one); content `…`; `None` when `code.html` is empty. Example: `<button class="acme-btn acme-btn--primary">…</button>`.
  - `plan_export(data: dict, ds: dict, stack: str, import_from: str | None) -> dict` with `{"files": [(relpath, text)], "unmapped": [(component id, reason key, detail)], "indexRows": [(figma component, node, snippet)]}`. Reason keys: `noFigma`, `deprecated` (detail `replacedBy`), `noCode`, `noNode`, `noFileKey`, `duplicate`. Order of checks: deprecated, no `figma` entry (all three fields empty), no code for the stack, no node (react and vue; for html a `figma.node` or `figma.component` is enough), no file key (react and vue), duplicate file name. `stack` is `react`, `vue` or `html`. React and Vue files go to `<stack>/<file_stem>.figma.ts` with this text (header comments first, one `// DS variants (map them to Figma properties): a, b` line only when the component has variants, a `// figma component=<one_line> key=<one_line>` line only when either is filled):
    ```
    // url=<figma_url>
    // source=<specifier>
    // component=<code name>
    import figma from 'figma'
    const instance = figma.selectedInstance

    export default {
      example: figma.code`<Name />`,
      imports: ['import { Name } from "<specifier>"'],
      id: <js_string(catalog id)>,
      metadata: { nestable: true }
    }
    ```
    `<specifier>` is `import_from`, and for Vue, when `import_from` is `None`, `npm_specifier(ds components.vue.package)`; a specifier that is `None`, or does not match `^[@A-Za-z0-9._/~-]+$`, raises `ValueError("--import-from <specifier> is needed …")` before any file is planned. HTML files go to `html/<id>.html` (the snippet and a newline) with a row in `indexRows`.

- [ ] **Step 1: Write failing selftest cases** in `catalog.py --selftest`: a components list with `button` (react `` `<Button>` ``, node `1:2`, key `k1`, component `Button`, variants primary (default) and secondary, structure ``<button>``), `card` (vue `Card`, node `3:4`), `chip` (all `figma` fields empty), `link-old` (deprecated, `replacedBy` `link`), `badge` (react `Foo bar`, node `5:6`), `modal` (react `Modal`, node empty), `menu` (react `Menu`, node `7:8`) and a `ds` with `name` `"Acme Web"` and one `web` library with `fileKey` `"AbC123"`. Assert: `one_line("a\nb\r\tc")` is `"a b c"`; `js_string('x"`+"`"+'${y}\n')` contains no raw quote, backtick, `$` or newline; `code_name` results for the examples above and for `a.b.C`; `npm_specifier("@acme/vue@1.2.0") == "@acme/vue"`, `("acme-ui") == "acme-ui"`, `("./libs/ds-vue") is None`; `file_key` with `null`, `"a b"` and a non-web library gives `None`; `figma_url("AbC123", "Acme Web", "1:2") == "https://www.figma.com/design/AbC123/Acme-Web?node-id=1-2"`; `html_snippet(button)` equals the example above; `plan_export(..., "react", "acme-ui")` yields `react/Button.figma.ts` containing the three header lines, the variants line `primary, secondary`, `import figma from 'figma'` and `example: figma.code`+"`<Button />`"`, and unmapped entries `chip noFigma`, `link-old deprecated link`, `badge noCode`, `modal noNode`; a component named with a line break and a quote in `figma.component` leaves the file with exactly the same number of lines and no unescaped quote in the header; with `file_key` missing every react component moves to `noFileKey`; `plan_export(..., "vue", None)` with a folder package raises `ValueError`; two components with the same code name give one file and one `duplicate`; `html` needs no file key and no specifier.
- [ ] **Step 2: Run** `python3 skills/document/scripts/catalog.py --selftest` → FAIL.
- [ ] **Step 3: Implement** the functions above in a new section of `catalog.py`.
- [ ] **Step 4: Run** `python3 skills/document/scripts/catalog.py --selftest` → `catalog.py selftest OK`.
- [ ] **Step 5: Commit** `skills/document/scripts/catalog.py` — "catalog: Code Connect export planning functions".

---

### Task 2: The `export-code-connect` command

**Files:**
- Modify: `skills/document/scripts/catalog.py` (docstring, `cmd_export`, parser, `selftest`), `tests/e2e.py`
- Create: `locales/en/document.json`, `locales/vi/document.json`

**Interfaces:**
- Consumes: Task 1; `load_any`, `profile`, `app_cfg`, `t` from `kitconf`.
- Produces: `catalog.py export-code-connect --out <dir> [--stack react|vue|html|all] [--app <id>] [--import-from <specifier>] [--force]`. Stack: `--stack`, else the stack of `--app` (`kitconf.app(cfg, id)["stack"]`), else `cfg["stack"]`; without a project (`--ds` only) and no `--stack` → `ERROR: --stack is needed without a project`. `all` plans react, vue and html (react and vue without a specifier are only an error when that stack was asked for by name; under `all` a stack with no specifier is skipped with one line in `UNMAPPED.md`). `--out` is created. Every file of the plan is written only after the whole plan succeeded (a `ValueError` or an unreadable catalogue stops with `ERROR:` and writes nothing). An existing file is skipped without `--force`, replaced with it; `UNMAPPED.md` and `INDEX.md` are generated lists and always rewritten. `UNMAPPED.md`: a heading, one line per unmapped component `- <name> (<id>): <reason text>` (reason texts through `t(cfg, "document.unmapped.<key>")`, deprecated ones name `replacedBy`; the sentence "Complete the property mapping with the figma-code-connect skill, then publish" at the end). `INDEX.md` (html): a table `Figma component | node | snippet` with `|` and line breaks escaped. Output, three lines at most: `<W> written · <S> skipped (already there) · <U> without mapping`, `Files: <out>`, `<U> without mapping: <out>/UNMAPPED.md` and, when any is `noFileKey`, ` (no file key: fill ds.json > figma.libraries[].fileKey)` appended to that line.
- Locale keys in both files: `document.unmapped.title`, `document.unmapped.noFigma`, `.deprecated` (`{replacedBy}`), `.noCode`, `.noNode`, `.noFileKey`, `.duplicate`, `document.unmapped.next`, `document.index.title`, `document.index.component`, `document.index.node`, `document.index.snippet`.

- [ ] **Step 1: Write failing selftest cases** (a temp profile with the Task 1 fixture written as `ds.json` and `catalog.json`): a react export writes `react/Button.figma.ts` and `UNMAPPED.md` with the four reasons, prints exactly three lines; a second run prints `0 written · 1 skipped`; `--force` rewrites; a hand edit of `Button.figma.ts` survives a run without `--force`; `--stack all --import-from acme-ui` writes `react/`, `vue/` (when the vue specifier resolves) and `html/` with `INDEX.md`; `--stack vue` with a folder package and no `--import-from` exits 1 with `ERROR:` and leaves `--out` without any file; no `--stack` and no project → `ERROR:`; the vi locale has every `document.*` key the en file has; no `.figma.tsx` and no `figma.connect` anywhere in the written files.
- [ ] **Step 2: Run** `python3 skills/document/scripts/catalog.py --selftest` → FAIL.
- [ ] **Step 3: Implement** `cmd_export`, the parser entry (`export-code-connect`, options as above), the docstring lines and the two locale files; add the command to the dispatch table in `main`.
- [ ] **Step 4: e2e:** on the fixture project, fill `figma` entries with `catalog.py set <id> --figma-component … --figma-key … --figma-node …` for two components and write `figma.libraries[0].fileKey` into the fixture `ds.json` for the test (restore both afterwards, as the neighbouring catalog cases do); run `export-code-connect --out <scratch> --stack react --import-from acme-ui` and read the `.figma.ts` and `UNMAPPED.md`; run it for html and read `INDEX.md`; assert the three-line output and that no file key appears in the repository tree.
- [ ] **Step 5: Run** the selftest and `python3 tests/e2e.py` → PASS.
- [ ] **Step 6: Commit** `skills/document/scripts/catalog.py locales/en/document.json locales/vi/document.json tests/e2e.py` — "catalog: export-code-connect writes Code Connect files from the catalogue".

---

### Task 3: Skill and docs text

**Files:**
- Modify: `skills/document/SKILL.md` (step 5 "Figma mapping and usage rules" line, "Sync from Figma", Rules), `docs/config.md` (the `catalog_json` row and the `figma` row), `README.md` (the `document` row, only if its sentence no longer fits), `tests/e2e.py` (text checks)

**Interfaces:**
- Produces: one sentence in step 5: after `catalog.py set --figma-…`, `catalog.py export-code-connect --out <dir> --stack <react|vue|html|all>` writes the files and lists what has no mapping; "Sync from Figma" ends with the same command as its last step; a Rules line: the export is a starting point, the property mapping and publishing (`figma connect publish`) are the user's or the `figma-code-connect` skill's work, and `document` never publishes. `docs/config.md`: the command, `figma.libraries[].fileKey` (needed for React and Vue files; the first `web` library is used), and that `components.vue.package` as an npm name is the Vue import specifier, a folder needs `--import-from`.

- [ ] **Step 1: Write failing e2e text checks:** `document/SKILL.md` names `export-code-connect`, `figma-code-connect`, `UNMAPPED.md` and "never publishes"; `docs/config.md` names `export-code-connect`, `fileKey` and `--import-from`; neither file contains `.figma.tsx` as a thing to write nor a Figma file key shape.
- [ ] **Step 2: Run** `python3 tests/e2e.py` → FAIL.
- [ ] **Step 3: Edit** the files; point to the command, do not copy its help.
- [ ] **Step 4: Run** `python3 tests/e2e.py` → PASS.
- [ ] **Step 5: Commit** the touched paths — "document: step for exporting Code Connect files".

---

### Task 4: Release 0.22.0, full test run, worked example, PR

**Files:**
- Modify: `CHANGELOG.md`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `README.md`, `tests/e2e.py` (version pin; find it with `grep -n "0.2[01].0\|0.19.0" tests/e2e.py`)

- [ ] **Step 1: Write** the CHANGELOG entry `## 0.22.0 · <date>` in the form of 0.19.0: why, Added (`catalog.py export-code-connect`, the files it writes, `UNMAPPED.md`, `INDEX.md`, `locales/*/document.json`, the `document` step), **Not done on purpose** (no property mapping; no call to the Figma connector; no publishing; no `.figma.tsx` or `figma.connect()`; no change of `catalog.json` or `ds.json` structure; no new rule), **Upgrade** (a kit update brings it; fill `ds.json > figma.libraries[].fileKey` to get React and Vue files; complete the properties with `figma-code-connect`), Tests line.
- [ ] **Step 2: Bump** the version files and the e2e pin; update the README row only if Task 3 left it unchanged and the feature deserves a mention.
- [ ] **Step 3: Run** `python3 tests/e2e.py`, each selftest in `SELFTESTS`, and `python3 scripts/rules.py conflicts` in the e2e-style fixture project; save the output.
- [ ] **Step 4: Worked example** (PR description, not the repo): the export of the placeholder DS `acme` for React and for HTML — the command lines, the three output lines, one generated `.figma.ts`, `INDEX.md` and `UNMAPPED.md`. Ask the user whether they also want a run on their real DS profile (it needs its `fileKey` and `figma` entries); if yes, paste only counts and one file with the key replaced by a placeholder.
- [ ] **Step 5: Final whole-branch review**, fix wave, then push `feat/document-code-connect-export` and open the PR (not merged by the agent). Title: `Export Code Connect files from the component catalogue`. Body: summary, "Not done on purpose", "Upgrade", test output, the worked example, open questions (whether the React import path needs its own `ds.json` key, whether HTML should also get a `.figma.ts`, whether `--file-key` is wanted). End with the two attribution lines of the session.

## Self-review notes
- Spec coverage: command and options → Task 2; which components are exported and the reasons → Tasks 1 and 2; files (react/vue `.figma.ts`, html snippet and index) → Task 1; where it sits in the skill → Task 3; selftest and e2e cases of "Left to the builder" → Tasks 1 and 2; docs, CHANGELOG, version → Tasks 3 and 4; escaping (SEC-902) → Task 1.
- Plan-level calls: the `// source=` line carries the import specifier (the catalogue holds no source path); the HTML element comes from the `structure` field and defaults to `div`; "mapped" for HTML needs `figma.node` or `figma.component`; `UNMAPPED.md` and `INDEX.md` are always rewritten while `.figma.ts` and `.html` files are protected; `figma.libraries` is read as "first `web` library" because the catalogue entry does not say which library a component belongs to; `--stack all` skips Vue or React without a specifier instead of failing the whole run.
