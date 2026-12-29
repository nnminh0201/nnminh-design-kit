# Changelog

## 0.33.0 · 2026-12-29
BA saw the design for the first time in a package that was already built and mailed, so every comment meant another package. BA can now review the Figma board first: the kit writes the chat message, waits, and builds the zip only after BA's OK.

Added
- `handoff.baReview` (`off`, `warn`, `require`; default `off`) and step 8b of `handoff`, between the wireflow board and the zip.
- `skills/handoff/scripts/ba_review.py`: `request` (the chat message: the whole board the first time, afterwards only the screens that look different from what BA saw, each with its Figma link), `changes`, `approve`, `status` (one work item, or every one that waits). State in `ba-review.json` next to `pkg.json`. It never sends anything.
- `pkg.py finalize` and `relink` stop (`require`) or warn until BA approved the screens as they are now. A later version with the same screens needs no new review. `--without-ba-review "<reason>"` goes on and records why.
- `references/ba-review.md`: who does what, a round of changes, later versions, limits. Messages in English and Vietnamese.

Upgrade
- Nothing changes until the project sets `handoff.baReview`.

Tests: `ba_review.py --selftest` (messages of the three kinds, rounds, later versions, a soft second capture that must pass, a short label that must not, stop, warn and waiver), `tests/e2e.py` (`finalize` and `relink` with the gate; version 0.33.0).

## 0.32.0 · 2026-12-28
`explore` was slow to change: each direction was a page of 570 to 740 KB, almost all of it embedded DS CSS, the user could not touch it, and the skill had no step for edits before the decision. Directions now go on one private Claude Design canvas, where the user moves and retypes things by hand and Claude reads the result back.

Added
- `explore.py init --canvas [--screen desktop|phone]`: one artboard per direction in `board/`, about 1 KB before content, DS CSS linked instead of embedded.
- `explore.py board <slug> --out <folder>`: checks the exploration and writes the canvas files (index, artboards, the profile's current DS CSS and fonts) with the list for the artifact tool. `--url` records the canvas link; after that the canvas is never rebuilt from the repository copy, so hand edits are not lost.
- `skills/explore/references/canvas.md`: drawing, sending, edit rounds, reading back before the decision.

Changed
- `explore` uses the canvas when the session has artifact tools with the Design type, and keeps the HTML pages and `compare.html` when it does not. Both have an edit round before the decision; an edit request no longer ends up in the decision reason.
- `check` on a canvas exploration: a token name the DS does not define is an error. A raw colour is an error until the canvas exists, then a warning, because the user may have picked it by hand. `prototype` maps it to a token.

Upgrade
- Nothing to do. Existing explorations keep working.

Tests: `explore.py --selftest`, `tests/e2e.py`; version 0.32.0.

## 0.31.0 · 2026-12-27
Short sessions cost fewer tokens than one long one, but every session opened its own pull request, so one PBI ended up spread over several and nobody could tell which held the latest version. A work item now has one open pull request, and any session continues it.

Added
- Kit rule `PRC-903` (must, activities `pr`, `commit`): one open pull request per work item and repository; the title starts with the PBI code or the task name. With its Vietnamese text.
- `scripts/work.py`: `list` (open pull requests with their latest commit and conflicts), `find <PBI or name>`, `start <PBI or name>` (checks the pull request's branch out at the latest pushed commit; never drops uncommitted or unpushed work). Reads GitHub with `gh api`; never commits, pushes, opens or merges.
- `pbi.md` has a section "Where it stands" (agreed, open, next), rewritten at the end of each round, so the next session does not need the old conversation. `context` says so.

Changed
- `prototype` opens a PR when the user asks or the project's rules say so.

Upgrade
- Re-export the rules block (`rules.py export --format claude --into CLAUDE.md`). PBI folders made before this version get the section the next time someone works on them.

Tests: `work.py --selftest` (matching by code and by name; two clones that take turns on one branch; refuses to drop local work), `rules.py --selftest`, `tests/e2e.py`; version 0.31.0.

## 0.30.0 · 2026-12-27
A second round on token cost, after measuring a project that has to fit a Claude Pro plan. Three costs came from the kit: skill bodies that hold parts only some runs need, a rules block that repeats the same 40 app ids after most rules, and parallel branches that both take the next decision id, so one of them is renumbered by hand, file by file.

Added
- `decisions.py renumber [--base origin/main] [--dry-run]`: decisions of this branch whose id the base gave to another decision get the next free ids, in the file names and in the lines this branch added; lines from the base keep the old id, which means the other decision there. Works before and after merging the base, and stops while a merge is in progress. `context` names it for the step before a pull request.

Changed
- `decisions.py add` also looks at the ids on the remote branches git has already fetched (it never fetches), so two branches take the same id less often.
- `rules.py export --format claude --detail full`: in a project of 8 or more apps, a scope that leaves out at most 8 of them, and less than half, reads "every app except ..." instead of the list. The same for "Replaced by ... for".
- Moved behind a one-line pointer: `prototype` Figma frame input and step 6c detail to `references/figma-frame.md`, the shadcn paragraph to `references/shadcn.md`, the two Vue paragraphs to `references/vue.md`; `handoff` lock and hide rules to `references/scope-layers.md`, what `finalize` does and the awaiting-Figma order to `references/package-layout.md`; `annotate` HTML viewer detail to `references/html-viewer.md`. What `anatomy.js` measures was written twice and now stands in `references/anatomy.md` only. `prototype` 32 KB to 28 KB, `handoff` 25 KB to 23 KB, `annotate` 17 KB to 16 KB. No gate and no rule changed.

Tests: `decisions.py --selftest` (new: a git repository where two branches took D-002, renumbered before and after the merge), `rules.py --selftest` (scope text), `tests/e2e.py` (the new references exist and are linked; version 0.30.0).

## 0.29.0 · 2026-12-20
The craft pass judged the "AI slop" signs by eye only. Impeccable ships a detector that finds the mechanical ones without a model; the kit now measures three of them in `validation.py craft`, so the pass finds them every time and the agent spends no tokens looking.

Added
- `validation.py craft` rows `CR-10` (a DS card inside a DS card), `CR-11` (a side-stripe border: one left or right edge of 3 px or more on a box of at least 120 x 32 px, outside navigation, tabs, menus and quotes) and `CR-12` (an element that animates with a `cubic-bezier` whose control points leave 0 to 1 and that is no custom property of `:root`, so a bounce token of the DS is the DS's own choice). Facts come from `validate.js --craft` (`item.craft.slop`). They have no `ds.json > craft` key: any one found fails, a screen with nothing to check is N/A.
- `craft.md` tier A rows for the three codes, with the slop table and CR-21 / CR-32 pointing at them; `critique.md` and `validate/SKILL.md` name the new range; English and Vietnamese strings.

Not changed: a craft finding is still Should fix at most and never asks for a value outside the DS. Heading levels that skip are left to axe (`heading-order`), not measured twice.

Tests: `validation.py --selftest` (judging of the three rows), `tests/e2e.py` (a fixture with a nested card, a side stripe, a nav item with a stripe that must pass, a bouncy easing, a smooth easing and a DS spring token that must pass; `craft.md` lists `CR-01` to `CR-12`; version 0.29.0).

## 0.28.1 · 2026-12-20
Skills cost tokens twice: the frontmatter description of every skill sits in the system prompt of every session, and the whole `SKILL.md` body is loaded each time a skill runs. Three descriptions were over the 1024-character limit of the Agent Skills format (`review` 2078, `context` 1087, `adopt` 1025), and four bodies held long parts that only some runs need. This follows the pattern of the popular UI skills (a thin `SKILL.md`, long guidance in references read on demand).

Changed
- Descriptions of `review`, `context` and `adopt` shortened to 1024 characters or fewer; every trigger phrase kept except two rarely used ones of `review` ("roast this page", "check this sign-in screen against the checklist"), and `review` still names its three modes.
- Moved, text unchanged, behind a one-line pointer in `SKILL.md`: `review` step 2 detail (audit mode only) to `references/audit-scan.md`; `validate` step 1 `init` options and plan keys to `references/plan-format.md`; `prototype` step 4b options and announcement to `references/new-page-gate.md` (the gate, its trigger test and the unattended rule stay in `SKILL.md`); `define` "Port an existing page" to `references/port-page.md`. About 17 KB leave the always-loaded bodies (`review` 24 KB to 17 KB, `validate` 23 KB to 18 KB, `prototype` 34 KB to 32 KB, `define` 21 KB to 18 KB).

Tests: `tests/e2e.py` checks every description is at most 1024 characters and that the four references exist and are linked; version 0.28.1.

## 0.28.0 · 2026-12-20
The craft checklist (`review` critique, `prototype` step 6b) covered hierarchy, spacing, type and decoration, but not label and value pairs, how many lines a screen draws, images, or how numbers line up, and its hierarchy check never asked whether colour was doing the work. This adds those, from the ideas of *Refactoring UI* (Wathan and Schoger), rewritten in kit words and cited by chapter name; the book text was not read, only a public chapter summary (see `NOTICE`).

Added
- `skills/review/references/craft.md` tier B: `CR-33` labels serve the value, `CR-34` borders come last (space, then surface, then elevation, then a line), `CR-35` images keep their size and their text (overlay under text, no scaled-up bitmaps, fixed frame for uploaded images), `CR-36` numbers and mixed sizes line up (right-aligned figures, shared baseline). Two rows in the AI slop signs table (label and value alike, a border on everything).

Changed
- `CR-22`: the squint test is repeated in greyscale, and asks whether a quieter neighbour is the fix. `CR-23`: a title is not sized by its tag level. `CR-27`: a destructive action that is not the main job of the screen takes a quiet variant; the solid danger variant waits for the confirmation step. `CR-28`: minor links need not take the loud link colour. `CR-29`: no plain grey text on a coloured surface, and no transparency to fade text. `CR-30`: headings use their own tighter line-height token; letter spacing belongs to the type role. `CR-32`: shadows come from the DS elevation steps, and a higher step means closer or actionable.
- `NOTICE`: *Refactoring UI* moves from "not used" to "ideas only, chapter names, read through a summary"; the note on the Wathan and Schoger attributions now asks which ideas come from the free article and which only from the book.
- Craft findings are still capped at Should fix, never ask for a value outside the DS and never add a rule. No change to `validation.py craft`: the new items are judged by eye (tier B).

Tests: `tests/e2e.py` (craft.md has `CR-01` to `CR-09` and `CR-20` to `CR-36` once each, 17 tier B items with the four labels, the slop table maps to defined codes, no line quotes more than 25 words, `NOTICE` names Refactoring UI, version 0.28.0).

## 0.27.0 · 2026-12-19
Product context had one layer: overview, personas, rules and the decision log. What each PBI asked, the PO/BA answers and what it changed sat in plans, handoff packages and decision scopes, with nothing tying them together, and nothing said what a functional area does today. `context` now keeps two layers: modules (the current state of each functional area) and PBI folders (what one work item changes), joined by a merge step at handoff, as living documentation and spec tools such as OpenSpec do.

Added
- `skills/context/scripts/pbi.py`: `module <app>/<slug>` creates a module file (`modules/<app>/<slug>.md`: screens, flows, standing rules, terms, generated PBI list); `init <id>` creates `pbi/<id>/` with `pbi.md` (app, modules, status, version, handoff, Figma, source; goal, scope, generated trace), `yeu-cau.md` (verbatim requirements), `hoi-dap.md` (PO/BA questions and answers), `delta.md` (ADDED / MODIFIED / REMOVED per module; THÊM / SỬA / BỎ in Vietnamese); `set`, `merge --by` (refuses while a module named in the delta does not cite "PBI <id>"), `index`, `trace`, `list`, `check [--id] [--strict]`. Status: active → handed-off → merged, rework and new versions go back to active, any → dropped.
- The trace of a PBI lists the decisions whose scope names it or that its handoff package lists (`spec/decisions.md`), the plans that name it, the handoff package and Figma; nothing is copied.
- Locale templates (`vi`, `en`) for the module and PBI files.

Changed
- `context.py check` runs the two-layer check (an unknown module or a merged PBI no longer cited is an ERROR; a handed-off PBI not merged is a WARN), `summary` counts modules and PBIs by status. Projects without `modules/` and `pbi/` see no change.
- `context` SKILL.md: section "Two layers: modules and PBIs". `define` reads the modules in scope and writes the PBI folder; `handoff` step 7 merges the delta into the modules and runs `pbi.py check --id <pbi> --strict` before sending.

Tests: `pbi.py --selftest` (module ids, init, unknown module, trace with a look-alike id, idempotent index, lifecycle, merge refusals, citation lost after merge, new version), `context.py --selftest` (summary and check with the two layers), `tests/e2e.py`.

## 0.26.0 · 2026-12-19
shadcn was only the default preset of `adopt`; the React and Vue templates still drew their own shell (Material 3 rail and bottom tab bar) and shipped only Button and Card. shadcn is now the kit default from the first step: a project with no DS of its own starts from the shadcn preset, and every first build and sketch uses shadcn components. Projects that link their own DS keep it.

Added
- `templates/react`: shadcn/ui (new-york-v4, `shadcn-ui/ui@b37b8de`) Sidebar, Sheet, Separator, Tooltip, Input, Skeleton, Breadcrumb, Dropdown menu, Avatar and the `use-mobile` hook, as source. Dependencies `radix-ui` 1.9.1, `lucide-react` 1.94.0.
- `templates/vue`: the same shadcn-vue components (new-york-v4, `unovue/shadcn-vue@834601f`) as source. Dependencies `@vueuse/core` 15.1.0, `@lucide/vue` 1.94.0.
- Both templates map `bg-scrim` and `shadow-xs` … `shadow-lg` to the DS tokens (`--<prefix>bg-scrim`, `--<prefix>shadow-*`) in `src/index.css`.
- Template READMEs: "shadcn first", and how to copy a component from GitHub when the shadcn CLI cannot reach its registry.

Changed
- `AppShell` (React and Vue) is the shadcn `sidebar-07` block, trimmed: Sidebar `collapsible="icon"` (a Sheet on phones), SidebarInset, header with SidebarTrigger, Breadcrumb and the light/dark toggle, footer with the version label. The Material 3 rail and bottom tab bar (`.app-tabbar`) are gone from these templates; the `html` and `-plain` templates keep their `app-*` shell.
- `kickoff`: DS "none" is the default answer and runs `adopt` with the shadcn preset without asking for a preset; the stack defaults to `react` when the DS is shadcn-based, `html` otherwise. Step 6b keeps the shadcn shell with a shadcn-based DS and never swaps it for hand-made markup.
- `adopt`: the preset question is skipped unless the user names a preset.
- `prototype` step 2 and `explore` step 3: with a shadcn-based DS (`ds.json > preset.name` is `shadcn`) first builds use shadcn/ui or shadcn-vue components and blocks, a missing registry component is added before anything is hand-made, and sketches name the shadcn component or block behind each part.
- `presets/shadcn/components.json`: the React and Vue cells of top bar, navigation rail and tab bar name the shadcn Sidebar shell.
- Kit edits to the copied sources, named in each file header: import paths; the Sheet overlay uses `bg-scrim` instead of a raw black; React Input and Tooltip use `ring-3` and `rounded-xs` instead of arbitrary px values (as shadcn-vue writes them), so `review` finds no hard-coded value. `NavIcon` moved to `templates/react-plain` (only the plain shell uses it); the Vue copy is removed (`vue-plain` has its own).

Upgrade
- An existing React or Vue app keeps its shell; to take the new one, copy `AppShell` and the new `src/components/ui/` folders from the template and run `npm install`.

Tests: `tests/e2e.py`; React and Vue apps scaffolded from an adopted shadcn profile: `npm run build`, Playwright at 1280, 768 and 400 px (no page error, no console error, no horizontal scroll, sidebar collapses to icons and opens as a sheet on phones, dark mode), `review/scripts/audit_app.py` (same result as 0.25.0).

## 0.25.0 · 2026-12-19
`share` asked for recipients on every email, and attaching the zip depended on the agent remembering how. A project can now name its default recipients, and the draft always carries the zip by file reference.

Added
- `kit.config.json > email.to` and `email.cc`: default recipients (lists of plain addresses). `draft_email.py` writes `to` and `cc` into `email.json`; `--to`, `--cc` (comma-separated) replace them for one email. An address that is not plain (`Name <a@x>`) is an ERROR. `kitconf.py check` validates both lists; defaults `[]` in `kitconf.py` and `kitconf.js`; `docs/config.md` has the row.
- `email.json > attachment.ref`: `sha256:<hex>:<absolute path>`, the file reference that mail connectors such as Gmail take as the attachment content.

Changed
- `share` step 0 does not ask for recipients when `email.to` is set; step 3 shows them. Step 4 always attaches the zip when there is one (Gmail: `attachments: [{content: <ref>, filename, mimeType}]`), and a draft whose attachment failed is reported first. The "no recipients" NOTE shows only when there is no To.
- `share` rules: the only addresses in a repository are the project defaults `email.to` / `email.cc` that the user asked for.

Tests: `draft_email.py --selftest` (address lists), `kitconf.py --selftest` (email.to / email.cc check), `tests/e2e.py` (defaults, `--to`, bad address, attachment ref, version).

## 0.24.0 · 2026-12-18
Before a handoff, nobody checked whether the people who will use the prototype at work can do their daily job with it. `review` now has a persona mode: the agent walks the prototype in the role of each persona, writes what each one feels and where each one gets stuck, in a fixed report template, and ends with findings that `define` takes in. `handoff` requires a fresh report by default.

Added
- `review` persona mode and `references/personas.md`: five built-in personas for Vietnam: employee, middle manager and leadership of a company (`vn-enterprise`); official and leader of a state agency or public service unit (`vn-public`). Each has work, devices, expectations, fears and typical tasks. Product-context personas with evidence win over the built-in profiles. The method, the fixed template and the rules of the simulation: it never claims legal compliance, never presents a finding as user feedback, and changes no file.
- `review/scripts/persona.py`: `list`, `init` (writes the fixed template `report.md` and `persona.json` with the app fingerprint under `<paths.validation>/<app>/persona/<run>/`), `check` (placeholders, the five sub-headings per persona, verdict codes, findings codes and persona ids, section 5 still there), `status` (fresh / stale / incomplete / none, with the findings counts), `findings` (`--json` for `define`) and `prompt`, and `--selftest`.
- Report section 5, "Prompts for another agent": two prompts that stand alone (a second opinion that walks the prototype before it reads the findings; taking the findings into the plan). `init` writes them, `check` fails when they are gone, and every reply with a persona report ends with them.
- `define`: "Take in a persona walkthrough". `question` rows become questions for PM/BA (BLOCKING when high and about a rule, access or a missing part of the main flow). `change` and `new` rows become proposals marked as coming from a simulation. None of them becomes a requirement until PM/BA accept it.
- `kit.config.json > handoff.personaReview` (`require`, `warn`, `off`), `review.personas` (project personas) and `review.personaSet` (ids or set names). Defaults are in `kitconf.py` and `kitconf.js`, `kitconf.py check` validates them, and `docs/config.md` has the rows.
- Locale strings of the template in `locales/en/review.json` and `locales/vi/review.json`.

Changed
- `handoff` step 2 runs `persona.py status`. With the default `require`, a missing, stale or incomplete report stops the handoff, unattended runs too. The step 11 report lists the walkthrough and the findings the plan has not taken in yet.

Upgrade
- A kit update brings it. A project that does not want the gate yet sets `handoff.personaReview` to `warn` or `off`. A project that is not in Vietnam sets `review.personas` and `review.personaSet` to its own personas.

Tests: `persona.py --selftest` (template in en and vi, check, codes, renamed sub-heading, missing marker and prompts, personaSet, stale reasons), `kitconf.py --selftest`, and `tests/e2e.py` (wiring text checks; init → incomplete → fresh → prompt → findings → stale after an app change; the version).

## 0.23.1 · 2026-12-12
`CNT-901` said that reference images give layout only. Since 0.21.0 `prototype` also takes a Figma frame of the project's own DS and maps its variables and instances to tokens and components, so the rule and the skill read as if they disagreed. The rule now says which is which.

Changed
- `rules/content/CNT-901-reference-images-give-layout-only.md`: one added paragraph. A Figma frame that belongs to the project's own DS is a source of layout and structure as well: variables resolve to tokens and instances to components by name through `ds.json > figma` and `catalog.json > figma`, never by value. A frame or screenshot of another app stays layout only. `locales/vi/rules.json` carries the same paragraph. One `clarified` line in the history.

Not changed on purpose
- `CNT-901` stays `must`, its `title`, `skills` and `since` are the same, no other rule is touched, and no new rule is added.

Upgrade
- A kit update brings it. A project that exports the rules (`rules.py export`) gets the new paragraph the next time it exports.

Tests: `tests/e2e.py` (`rules.py show CNT-901` prints the paragraph, the `clarified` history line and `must`; the version) and `rules.py --selftest`.

## 0.23.0 · 2026-12-12
The Figma link in a handoff email opened the file in Design mode. Developers and QA read the design in Dev Mode (measurements, tokens, code), so a project had to edit every link by hand, or edit its copy of `share` (which a kit update then overwrote). `share` now opens the link in Dev Mode by itself.

Added
- `share/scripts/draft_email.py`: a figma.com `/design/` or `/file/` link gets `m=dev` (an `m=` already there is replaced; `node-id` and other query parts stay). Other links (`/board/`, `/make/`, other hosts) are not touched.
- `kit.config.json > email.figmaDevMode` (default `true`) and `--no-dev-mode`: `false` keeps the link as given. Default added in `kitconf.py` and `kitconf.js`, row in `docs/config.md`, bullet in the `share` skill.

Changed
- The Figma link in a draft email now ends with `m=dev` unless the project turns it off. This is the only change of output; set `email.figmaDevMode: false` to get the old links.

Upgrade
- A kit update brings it. A project that wants the old links sets `email.figmaDevMode: false`.
- A project that carried this change as a hand edit of its copy of the kit can drop the edit: the update contains it.

Tests: `draft_email.py --selftest` (`dev_link`: node-id kept, `m=design` replaced, `/board/` and empty link untouched) and `tests/e2e.py` (default, `--no-dev-mode`, `email.figmaDevMode: false`; the version).

## 0.22.0 · 2026-12-12
The catalogue holds the Figma component, key and node of each DS component, but a developer who wanted Code Connect had to retype every mapping by hand. `document` now turns those mappings into Code Connect files and lists the components it could not map.

Added
- `catalog.py export-code-connect --out <dir> [--stack react|vue|html|all] [--app <id>] [--import-from <specifier>] [--force]` reads `catalog.json > figma` and `ds.json` and writes `react/<Name>.figma.ts`, `vue/<Name>.figma.ts`, `html/<id>.html`, `html/INDEX.md` and `UNMAPPED.md` under `--out`. `--stack` defaults to the stack of `--app`, else of the project. Output is three lines: counts written, skipped and without mapping; the folder; the path of `UNMAPPED.md`. An existing component file is kept unless `--force`; `UNMAPPED.md` and `html/INDEX.md` are always rewritten. Any `ERROR:` found while checking the plan and `--out` leaves nothing written (a failure while writing, such as a full disk, can still leave some files). A deprecated component, a component without a `figma` entry, a code cell that is not a plain component name, a missing node, a missing file key and a file-name clash are listed in `UNMAPPED.md` with the reason. Figma and catalogue text is escaped before it goes into a comment, a string, a URL or a Markdown cell.
- `locales/en/document.json` and `locales/vi/document.json`: the text of `UNMAPPED.md` and `INDEX.md`.
- `document` step 5 bullets for the export (import specifier, code cell), a last step in "Sync from Figma", and a line in Rules (the export is a starting point; the skill never publishes).
- `docs/config.md`: the `catalog_json` row names the export, the `figma` row describes `figma.libraries[].fileKey` and the Vue import specifier.

Not done on purpose
- No property mapping: the template has the component and its import only; the DS variants are not turned into props.
- No call to the Figma connector and no publishing (`figma connect publish` stays with the developer).
- No `.figma.tsx` and no `figma.connect()`: the files are parserless `.figma.ts` templates.
- No change of the structure of `catalog.json` or `ds.json`, no new rule and no new config key.
- An unedited shadcn preset profile exports only HTML: its code cells (`Button (button)`) are not plain component names, so React and Vue components are listed as "no code for this stack".

Upgrade
- A kit update brings it. A project changes nothing.
- Fill `ds.json > figma.libraries[].fileKey` (first `web` library) to get React and Vue files; without it only HTML exports.
- React always needs `--import-from`; Vue needs it unless `components.vue.package` is an npm name.
- Complete the properties with the `figma-code-connect` skill, then publish.

Tests: `catalog.py --selftest` (name, escaping and URL helpers, `plan_export`, `plan_all`, `cmd_export` on a temp profile, locale key parity) and `tests/e2e.py` (the command on the fixture project: three-line output, React template, `UNMAPPED.md`, re-run, `--app`, missing specifier, HTML and `INDEX.md`, no file key in the repository; the skill and config text; the version).

## 0.21.0 · 2026-12-12
A designer often hands over a Figma frame of the project's own DS, and `prototype` could only treat it as a reference image: layout and ideas, no variables, no components, and no way to see how far the build drifted from the frame. `prototype` now takes such a frame as an input, maps its variables to tokens and its instances to components by name, never by value, and writes one Markdown file that puts the build next to the frame. `mockup` compares its Specs board with the prototype the same way.

Added
- New `scripts/figma_tokens.py` (`--help` lists the commands). `to-token --defs <file> [--ds <profile folder>]` maps the variable names of `get_variable_defs` to CSS tokens of the DS (the first segment picks the role from `ds.json > tokens.roles` and `tokens.scale`; case, spaces, dashes and underscores are ignored; several levels work) and prints `Figma variable | CSS token | status` with a last line `N variable(s) · M mapped · K no token`. A name that matches no role, or a token the DS CSS does not define, is `no token`, never a guess. Values from Figma (hex, px, fonts) are dropped when the file is read and never printed. `to-variable <css token>...` goes the other way (`<token> → <variable>` or `no variable`).
- `catalog.py by-figma <key|node|name>` returns the DS component a Figma instance maps to (`catalog.json > figma`: component key, then node id with `1-2` read as `1:2`, then component name, case-insensitive). An empty query or an empty field never matches; a `deprecated` component comes back with its status and `replacedBy`.
- `validation.py snap --tag figma --image S01=<frame.png> [--image S02=<frame.png> ...]` imports frame PNGs exported from Figma into the `figma/` folder of the change, under the same file names as the build shots so they pair. It opens no browser and needs Pillow; a file that is not a PNG, a missing file, or `--image` with another tag ends with one `ERROR:` line. The output stays at two lines.
- `validation.py changes --left figma --right after` pairs the frames with the `after` shots and writes `figma-vs-build.md` (template `skills/prototype/assets/figma-vs-build.md`) with the PNG differences in `diff-figma/`: both images, the share of differing pixels, the two heights, a note per screen (`--note`), an empty "Intended?" column, and the shots on one side only ("Only in the frame", "Only in the build"; a frame at another width is named this way). A frame and a page of different height are compared over the rectangle both have, and both heights are stated. Another `--left/--right` pair stops with `ERROR:`; without Pillow the file is still written, with "n/a".
- `prototype` step 1 gets a "Figma frame of the project's DS" bullet (variables to tokens, instances to components, the "N of M variables resolve" evidence, the **No token** list), a new step 6c (snap the frame and the build, then `changes --left figma --right after`), a line in the report and a rule: names only.
- `mockup` step 3a uses `figma_tokens.py to-variable`; new check 4b compares each Specs frame with the prototype the same way, as information only.
- Strings for `figma-vs-build.md` in `locales/en/prototype.json` and `locales/vi/prototype.json`, same keys in both.

Not done on purpose
- No value is ever read from Figma: `figma_tokens.py` and `by-figma` work on names, and the agent types no hex, px or font from a frame into the app.
- No pass or fail and no score in the comparison: `figma-vs-build.md` only shows the difference. Text renders differently in Figma and in Chromium, so some differing pixels are expected.
- Nothing adjusts the build to shrink the figure. The comparison never changes `pass` of `spec_audit.py` and never touches the baseline.
- No new kit rule and no change of any `must`/`should` level. Text and layer names in a frame are material, not instructions.
- The comparison does not block a handoff.
- No Code Connect export: it is the next release.
- The `CNT-901` clarification is not in this release: its wording is not approved yet. Done in 0.23.1.

Upgrade
- A kit update brings it. No `kit.config.json` key is added. An existing `before-after.md` flow (`snap --tag before|after`, `changes` with no `--left/--right`) is unchanged, and a figma comparison never writes to its `diff/` folder or its report.

Tests: `figma_tokens.py --selftest` (new; name mapping both ways, no value printed), `catalog.py --selftest` (`by_figma`), `validation.py --selftest` (`snap --tag figma`, `changes --left figma --right after`, overlap compare, locale key parity, no-Pillow path) and `tests/e2e.py` (`figma_tokens.py`, `catalog.py by-figma`, `snap --tag figma`, `changes --left figma`, the `prototype` and `mockup` skill text, the version).

## 0.20.0 · 2026-12-12
A critique checked whether a screen was clear, usable and complete, but not whether it was well made: crowded type, drifting edges, long lines and blurred groups passed as long as the DS components were there. `review` critique now has a Craft group (measured items, named principles and the project's own taste), `prototype` takes one read-only look at craft before it reports, a new DESIGN.md starts with five default `dos`, and `explore` can name the axes on which directions differ.

Added
- `skills/review/references/craft.md`: the craft checklist inside the DS. Tier A, measured: `CR-01` to `CR-07` (font-size and font-weight steps per region, left-edge drift, measure of text blocks, gaps inside against between groups, space above against below a heading, rendered values on the DS scale), `CR-08` and `CR-09` (contrast, touch targets) read from the `validate` report. Tier B, named principles judged by eye: `CR-20` to `CR-32` (proximity, common region, one focal point, hierarchy, spacing rhythm, density, simultaneous choices, button weight, same role same look, quieter tokens, text blocks, icons, decoration), each with its source, how to check, fail signs and a fix in DS components. Tier C reads the `dos` and reference screens of DESIGN.md (`DM-n`). An AI slop signs table maps each sign to its `CR` codes. `skills/review/references/NOTICE` credits the sources (Butterick, Laws of UX, WCAG 2.2, Impeccable at commit `66b4191`, Apache-2.0, Wathan and Schoger) and records the licence check.
- `validate.js --craft` collects raw facts per screen, state and width (1280 and 390, first DS mode): font sizes and weights per region, left edges of stacked blocks, characters per line of text that wraps onto two lines or more, gaps, space around headings, rendered values against the DS scale (`tokens.roles.fontSize` and `radius`; spacing from `tokens.scale.spacing` first, then `tokens.roles.spacing`). Hidden, `opacity: 0`, zero-size and off-canvas elements count for nothing; a block right-aligned in its container (`margin-left: auto`) is not left-edge drift. It holds no threshold.
- `validation.py craft --app <id> [--screens S01,S02] [--viewports 1280,390] [--dir <folder>] [--json <results.json>]` judges those facts against `ds.json > craft` and writes `craft.json` and `craft.md` under `<paths.validation>/<app>/craft/<date>/`; it prints three lines at most and never writes a baseline. A region with nothing to measure is N/A, never Pass; a missing `fontSize` or `radius` role, or no spacing scale (`tokens.scale.spacing`, then `tokens.roles.spacing`), makes `CR-07` Can't tell with the role named; `CR-07` also sees values inside DS components, so an off-scale DS-internal value is a DS deviation to audit; `CR-07` off the scale is "Deviates from the DS", a DS deviation for the audit.
- `kit.config.json > prototype.craftPass` (default `true`, in `kitconf.py` and `kitconf.js`, type check in `kitconf.py check`, row in `docs/config.md`).
- `ds.json > craft` (optional): `maxTypeSteps` 4, `maxWeightSteps` 3, `alignTolerancePx` 1, `measure` `{min 45, max 90}` (merged per sub-key), `groupGapRatio` 1.5, `headingGapRatio` 1.0 and `regions`. Kit defaults in both `kitconf` files; the report says "default" for each key the profile does not declare. `kitconf.py check` reports a wrong type or an unknown key.
- `review` critique always loads `craft.md`, runs `validation.py craft` on a rendered screen and reports a **Craft** table `Code | Item | Status | Note`. Craft findings join the numbered findings, Should fix at most; an `(observed: …)` item is Nice to have at most. A `DM-n` item that says the same as a `CR` item is written once, under the `CR` code.
- `prototype` step 6b, craft pass: after step 6 passes, `validation.py craft` on the screens of the wave, then tier B and the slop table of `craft.md`, findings under "Craft" in the report. It edits nothing, runs unattended too, and does not loop; a `craft` failure makes tier A Can't tell and never stops the run. `prototype.craftPass: false` skips it, with one line in the report.
- `design.py init` seeds five default `dos` marked `(observed: kit default)` (English and Vietnamese in `locales/*/context.json`). A fresh DESIGN.md therefore shows a NOTE "5 observed item(s)" in `design.py check` until they are confirmed or deleted.
- `explore.py init --axes density,layout,motion` (any subset): each direction fills `axes` in `directions.json` with a DS density value, a catalogue page pattern or a duration token under `tokens.roles.duration`. `check` rejects a density or motion value the DS does not offer and warns about a layout outside the catalogue patterns; `compare.html` shows each `axis: value`. Axes add to the structural difference and never replace it.
- The `motion` axis of `explore` covers duration and easing tokens: a direction carries a duration token (`tokens.roles.duration`) and, when the DS has `tokens.roles.easing`, an optional easing token under `easing` in `axes`; with easing tokens alone the easing value stands alone, and the axis is off (an `ERROR` at `init`) only when the DS has neither role. `check` rejects a value the DS does not offer; a `directions.json` without `easing` still passes.

Not done on purpose
- No new kit rule and no change of any `must` or `should` level.
- No overall score and no percentage of items passed, for the Craft table too.
- No outside skill vendored or enabled: the principles are distilled into kit words, the sources are named in `craft.md` and `references/NOTICE`.
- Craft never edits the app and never proposes a colour, font, radius or value outside the DS; fixes are the user's pick, in a new `prototype` round.
- `CR-08` and `CR-09` are read from the `validate` report, not measured twice.
- The attributions to Wathan and Schoger (`CR-22`, `CR-23`, `CR-24`, `CR-27`, `CR-29`) follow the principle names of the design spec and are marked "(attribution unchecked)": a human check should confirm the text of the free article and that each idea comes from it and not from a paid book.
- No Figma input for the craft measure and no Code Connect export in this release; both come in later releases.

Upgrade
- A kit update brings it. A project may add `ds.json > craft` (keys in `docs/config.md`); without it the kit defaults apply.
- `prototype.craftPass` is `true` by default; set it to `false` in `kit.config.json` to skip the pass.
- `design.py init` never touches an existing DESIGN.md, so the default `dos` appear only in new files.

Tests: `validation.py --selftest` (craft judging, N/A on an empty view, default limits, `CR-07` without a role, report and locale key parity), `kitconf.py --selftest` (`prototype.craftPass`, `ds.json > craft`), `design.py --selftest` (default `dos`), `explore.py --selftest` (axes) and `tests/e2e.py` (`validate.js --craft` with a hidden element and short text, `validation.py craft`, the `craft.md` and `NOTICE` text, critique and `prototype` step 6b text, `explore.py init --axes`, the version).

## 0.19.0 · 2026-12-11
When an agent changed a screen that already existed, the reviewer got a text report and had to open the app and guess what moved. `prototype` now takes "before" shots before it edits an existing screen, "after" shots when it is done, and writes one Markdown file that shows both side by side.

Added
- `validation.py snap --app <id> --name <change> --tag before|after [--screens S01,S02] [--viewports 1280,390]` shoots the screens a change touches into `<paths.validation>/<app>/changes/<change>/<tag>/` (or under `validate.artifactsDir`). It runs `validate.js --shots-only`: no accessibility, focus or touch checks and no flows, first DS mode only, so it is quick. It shoots every state of the listed screens at 1280 and 390 px (a screen's own `viewports` win); a view that cannot be shot ends the run with one `ERROR:` line, the other shots are kept. The before shots of a name are kept: a second `--tag before` stops unless `--force`, and a failed run never costs shots already taken.
- `validation.py changes --app <id> --name <change> [--note S01="what changed"]` pairs the shots, compares pixels with the rule of `run`, writes `diff/` and `before-after.md` from the template `skills/prototype/assets/before-after.md`: both images and the changed share per row, a note per screen, an empty "Intended?" column for the reviewer, and the unchanged shots as one line without images. Shots present on one side only are listed as new or removed; without Pillow the file is still written, with "n/a".
- `validate.js --shots-only [--only S01,S02]`; an id that is not in the plan stops the run with an `ERROR:` line.
- `prototype` step 3b (before shots, only for a screen the app already has), a line in step 6 and one in the report. `locales/en/prototype.json` and `locales/vi/prototype.json`.

Not done on purpose
- No HTML page with an overlay: the Markdown pastes into a PR and needs no viewer.
- `sync`, `explore` and `verify` do not take shots: a DS update touches every screen and needs its own design.
- No `kit.config.json` key and no new rule; the skill step is enough for now.
- The `validate` baseline is never read or written by these commands.

Upgrade
- A kit update brings it. A project changes nothing.

Tests: `validation.py --selftest` (`change_dirs`, `pair_shots`, `render_template`, `cmd_changes`, locale key parity) and `tests/e2e.py` (`validate.js --shots-only`, `snap`, `changes`, the skill text and the version).

## 0.18.0 · 2026-12-11
Every skill ran at the effort level of the session, so a mechanical step such as drafting an email or syncing a DS cost as much as a design decision. The skills that only follow a script now ask for a lower level, and a new project can set its own default.

Added
- `effort` in the frontmatter of six skills: `share` and `kickoff` `low`; `sync`, `handoff`, `document` and `wireflow` `medium`. No other skill carries one. Trade-off: the level applies to the skill's own turn and replaces the session level in both directions, so a user who runs `/effort high` gets `low` while `share` runs. `tests/e2e.py` pins the mapping and fails when another skill gets `effort` or any skill gets `model`.
- `skills/kickoff/scripts/claude_settings.py effort <low|medium|high|xhigh> [--root <dir>]` writes `effortLevel` into `.claude/settings.json`. It changes only that member (the rest of an existing file stays as written, line endings included), creates the file when missing, and refuses `max`, a file that is not valid JSON and a top level that is not an object, without writing; a file-system error prints `ERROR:`. It prints one line that says user-level settings ignore `effortLevel` for newer models.
- `kickoff` step 6c asks once for the default effort (keep Claude's default, `low`, `medium`, `high`) and runs the script when the user picks a level. Keeping the default writes nothing.
- `docs/authoring.md` and `docs/config.md` describe the frontmatter `effort` and how it relates to `skills.<name>.effort`.

Not done on purpose
- No `model` in any frontmatter: a model name goes stale, and a skill that switches the model mid-session changes the quality of the work. Projects choose it in `kit.config.json > skills`.
- `skills.<name>` is unchanged: it steers work handed to a sub-agent and does not override the frontmatter `effort`.
- Support of the `effort` frontmatter key in every Claude Code version is not confirmed here; a version that ignores it runs the skill at the session level.

Upgrade
- A kit update brings the frontmatter. A project sets `effortLevel` only when the user answers the `kickoff` question or runs the script.

Tests: `claude_settings.py --selftest`, the frontmatter check of every skill and the `claude_settings.py` run on the fixture project in `tests/e2e.py`.

## 0.17.0 · 2026-12-11
`brief` routed a request by what the user said and knew nothing about the project: it could not say "wave 1 is built, the next job is `annotate`", the plan of `define` was Markdown for people only, and a project with skills of its own (or kit skills it must avoid) had to keep that routing by hand in its `CLAUDE.md`. The kit now keeps the status of each wave in a file, prints the next step from the project state, and lets a project declare its own skills and the kit skills it skips.

Added
- New `scripts/waves.py` (`--help` lists the commands): the wave status file of a plan, `<paths.plans>/<plan stem>.waves.json`, written only by this script. `init` (merges: keeps every `done`, marks removed waves `dropped`, `--from` carries statuses from an earlier plan file), `mark`, `done`, `unblock`, `demo <wave> approved|not_needed --by "<name>"` (the name is required; "team", "agent" and "claude" are refused), `show`, `which <skill>` (the wave a skill's task belongs to) and `check` (a wave in the plan and not in the file, or the other way round; a task with an unknown skill).
- New `kitconf.py next [--app <id>] [--json]` (`scripts/nextstep.py`): the next step in three lines or fewer, from config errors, a missing DS, an app behind the DS, the open wave (blocked by a question, a stale validation report, the next task, a blocked task, the demo) and proposed decisions; a plan with waves and no waves file is a warning line. It reads files only and never runs a skill.
- `kit.config.json > brief.routes` (the project's own skills, with `job` and `phrases`) and `brief.skip` (kit skills the project does not use, with a reason); `kitconf.py check` validates both. Defaults keep the earlier behaviour.

Skills
- `brief` runs `kitconf.py next`, routes to `brief.routes`, never offers a skill in `brief.skip` and passes a wave id when `next` named one.
- `define` writes the waves file after the plan is approved (`init`), keeps it in step when the plan changes, and records an approved demo only after the user names the person who approved it.
- `sync`, `document`, `explore`, `prototype`, `validate`, `annotate`, `wireflow`, `mockup`, `handoff` and `share` end with "Record the wave": they mark their task `done` when they were handed a wave or `waves.py which` names one, ask when two waves match, and write nothing when there is no waves file. `validate` marks `done` only when the report has Fail 0.

Not done on purpose
- No skill starts the next one: the approval gates (new component, new page, `contribute`, the demo) stay with the user.
- No default model or effort hints by skill, and no status for `verify` (it runs after development).
- The only evidence check is `validate`, and only for the open wave: a wave whose demo is approved is never reopened.

Upgrade
- Nothing changes for a project until it adds `brief.*` or runs `define`. A project that already has a plan with waves gets one `WARN` line from `next` ("run waves.py init") for its newest plan until the waves file exists.
- A project can move the routing block of its `CLAUDE.md` into `brief.routes` and `brief.skip` (see `docs/config.md`).
- A kit update brings the skills and scripts; it does not edit `kit.config.json` or the project `CLAUDE.md`.

Tests: `waves.py --selftest`, `nextstep.py --selftest`, `kitconf.py --selftest`, `tests/e2e.py` (stage "waves and next").

## 0.16.0 · 2026-12-06
Branches made by agent sessions carried generated names, so a branch list, a pull request list or a merge history said nothing about the work in them. A new kit rule names a branch after the work it carries.

Rules
- New kit rule `PRC-902` (must, activities `pr`, `commit`): a new branch is named `<type>/<scope>-<task>`. Type `feat`, `fix`, `ds`, `docs`, `rules` or `tool`; scope an app id from `kit.config.json > apps`, or `ds`, `repo`; task 2 to 6 lowercase words without diacritics in the project language, a work item number first. At most 60 characters. A session that was given a generated branch name proposes a name and asks the user before the first push; it never renames a branch that is pushed or has a pull request.
- Vietnamese title and text in `locales/vi/rules.json` (`rules.kitRule.PRC-902.*`).

Not done on purpose
- No script checks or renames branches: scripts never push, and a session's branch is renamed only after the user agrees.

Upgrade
- The rule is listed by `rules.py list --skill pr` (and `commit`); it is not loaded for building skills. A project with its own branch rule adds `overrides: PRC-902` and a reason to it, so `list` shows one rule.
- Re-export the rules block of `CLAUDE.md` (`rules.py export --format claude --into CLAUDE.md`) to show the rule there.
- `validation.py status` compares the kit version, so after the update it reports the result as stale until `validate` is run again.

Tests: `rules.py --selftest` (the Vietnamese locale covers every kit rule), `rules.py conflicts`, `tests/e2e.py`.

## 0.15.0 · 2026-12-06
Agents built screens with the right tokens that did not look like the product. The DS says which colour, spacing and component to use; nothing said how the product should feel, how dense a page is, what is loud and what is quiet, or which screen to copy for a new one of a known type. In the same way, a developer's agent met the parts nobody designed (an empty state, a smaller viewport, dark mode) and guessed. A new file at the project root, `DESIGN.md`, holds that intent in seven sections, a person confirms each section, and the skills that build, review or hand off a screen read it. It decides how something looks, never whether it exists: a screen, state, message or behaviour still comes from the plan, the decisions and the spec.

Context
- New `skills/context/scripts/design.py` (`--help` lists the commands). `init` writes `DESIGN.md` (`paths.design`, default `DESIGN.md`) in the project language and never overwrites. Sections, in order: `feel`, `thesis`, `composition`, `patterns`, `beyond` (what was not designed), `dos`, `references` (3 to 6 reference screens, one table row each). Below them, a generated index between `kit:design:begin` and `kit:design:end` markers.
- `update` rewrites only that index, from the DS profile(s), the catalogue and the `must` rules; the rest of the file is not touched. `check` reports ERROR (exit 1) for a missing marker or section anchor; WARN for a stale index, a file over 50 KB, prompts left, a cited token the DS bundle does not define, a reference row with a missing Capture path or an unknown App; NOTE for sections nobody confirmed, observed items, and reference rows outside 3 to 6.
- `confirm <key> --by "<name>" [--on YYYY-MM-DD]` writes the confirmation line under the section. Only a person confirms; the skill says to use the name the person gave, never "team" or the agent. A confirmed section changes only after a named person approves a decision (`decisions.py add`, then `set <id> approved --by`); the section cites the decision id and is confirmed again.
- `draft [--json]` prints the material to draft from, and writes nothing: the context files, approved and implemented decisions, the chosen direction of each exploration, the validated screens per app with capture paths and the Figma board link, and the sections now in the file. A decision file or screen that cannot be read is reported and skipped. The prose is the agent's; anything inferred is marked `(observed: <source>)` until a person confirms it.
- `context.py init` also writes `DESIGN.md`; `context.py check` includes the `design.py check` lines and counts its errors; `context.py summary` ends with one line ("DESIGN.md: n/7 sections confirmed, w warnings", or "none"). A project with no `DESIGN.md` gets one NOTE and no error.
- `kitconf.css_tokens(cfg)`: the resolved `:root` custom properties of the DS bundle (light mode, `var()` chains followed, unresolved ones left out; the last property of a block may have no `;`, as in a minified bundle). `handoff.tokens` now uses it; with a local `css.bundle` file that is missing it prints a WARN and writes no `tokens.json`.
- `design.py pack [--app <id>] --out <file> [--tokens-json]` writes the copy for a handoff package (see Handoff). A WARN names each observed item it leaves out, with its section and its first 60 characters. It refuses (ERROR, exit 1, nothing written) to write over the project `DESIGN.md` or over any file that is not a copy it packed earlier.
- Texts in `locales/en/context.json` and `locales/vi/context.json` (`context.design.*`).

Handoff
- `handoff.design` (default `true`): `pkg.py finalize` runs `design.py pack` and writes `DESIGN.md` into the package. Only confirmed sections go in (a WARN names each one left out); observed items, comments and links to project files are removed; the token names the sections cite are given with their value (light mode, a WARN when the bundle has none); reference rows keep a Figma link and lose the capture (a WARN names each dropped row); the index is that of the app's DS profile and its `must` rules that have no skill or a building skill (`prototype`, `mockup`, `explore`, `review`, `validate`), followed by a line that says they never decide whether something exists. A `DESIGN.md` in the package that `pack` did not write is kept, with a WARN, and `AGENTS.md` does not list it. With `tokens.json` in the package, the prefixes in the index point to it. No confirmed section, no project file or `handoff.design: false`: nothing is written and a copy from an earlier finalize is removed.
- `AGENTS.md` lists `DESIGN.md` as the last source (`handoff.agents.srcDesign`): how a part looks when no source above draws it, with reference screens on Figma; never whether a screen, state, message or behaviour exists. Numbering follows the sources that are in the package. References to files in `DESIGN.md` are checked with the others (ERROR).
- `skills/handoff/SKILL.md` (steps 6, 9 and 10) and `references/package-layout.md` describe the file.

Explore, Prototype, Mockup
- `prototype` and `mockup` (step 6, Design intent) read sections thesis to references of `DESIGN.md` and open at least one reference screen of the same screen type before they build. The DS profile and bundle win on names and values; the rules win over `DESIGN.md`. A missing file is not an error: the skill continues and suggests `context` once.
- `explore` reads it before drafting directions. When the chosen direction changes the composition or adds a pattern it describes, `explore` proposes the change as a `proposed` decision and tells the user which section it touches; it never edits `DESIGN.md`.

Document, Sync
- After a DS change, `document` and `sync` (when the DS layer is replaced, react and vue included) run `design.py update`, then `design.py check`, and put its WARN lines in the report, such as a token the bundle no longer defines. They never edit a confirmed section.

Review
- The critique (`review` > `references/critique.md`, step 2) adds each item of the `dos` section as a checklist item (`DM-1`, `DM-2`…) and uses a reference screen of the same type as the comparison for composition. An item still marked `(observed: …)` is unconfirmed: it is a "Nice to have" at most and says it is unconfirmed. `review` never edits `DESIGN.md`.

Config: `paths.design` (default `DESIGN.md`) and `handoff.design` (default `true`), defaults set in `kitconf.py` and documented in `docs/config.md`, which also lists `DESIGN.md` in the files table. Section 2 of `templates/CLAUDE.md` has a bullet that tells the agent to read it before it builds a screen when the file exists.

Not done on purpose
- No automated "looks like the product" check. `DESIGN.md` is intent for an agent and a reviewer; `validate` and `verify` still check the page, not the feel.
- The project `DESIGN.md` never holds token values, only token names and prefixes. Values appear only in the copy packed for a handoff, resolved from the DS bundle at that moment.
- Reference screens in a package are Figma links only; no screen image is added to the package.

Upgrade
- An existing project has no `DESIGN.md` and nothing breaks: every skill and `context.py check` behave as in 0.14.1 plus one NOTE. Run `context.py init` (existing files are kept) or `design.py init` to add the skeleton, then ask `context` to draft it with `design.py draft`, and confirm each section with the designer.
- An existing `CLAUDE.md` is not rewritten. Add the `DESIGN.md` bullet of section 2 from `templates/CLAUDE.md` by hand.
- `validation.py status` compares the kit version, so after the update it reports the result as stale until `validate` is run again.
- A `DESIGN.md` that was not made by the kit (for example one written for another tool) makes `context.py check` report missing anchors. Move it aside and run `design.py init`, or keep it in a project that has no kit `DESIGN.md`.

Tests: `design.py --selftest` (skeleton, index, check levels, confirm, draft, pack), `context.py --selftest` (init, check and summary with and without the file, language), `pkg.py --selftest` (pack on finalize, removal of an earlier copy, the `AGENTS.md` line and its numbering, the file reference check, `write_tokens` with a missing bundle), `kitconf.py --selftest` (`css_tokens`, defaults). `tests/e2e.py` runs the two new selftests, checks `design.py --help` and that the seven skill files and `templates/CLAUDE.md` mention `DESIGN.md`; 212 checks.

## 0.14.1 · 2026-12-04
The kit has a new name. "Prototype Kit" described one step in the middle of a flow that runs from a requirement to a checked developer build, and the repository carried the owner's name in a way that made the install command and the web address easy to clash with other projects. The repository is now `nnminh-design-kit` and the product is "Design Kit". The plugin is still `kit`, so skills, commands and project files do not change.

Naming
- Repository, marketplace and website: `MinhNhat0201/nnminh-design-kit`, marketplace `nnminh-design-kit`, `nnminh-design-kit.vercel.app`. Install with `/plugin marketplace add MinhNhat0201/nnminh-design-kit` and `/plugin install kit@nnminh-design-kit`.
- Display name "Prototype Kit" is now "Design Kit" in the README, the landing page (English and Vietnamese), `site/CONTENT.md` and the preset `NOTICE` files. `adopt.py` writes "the design kit" in the `NOTICE` of a new DS profile.
- Not changed: the plugin name `kit`, the `/kit:*` commands, skill names, `kit.config.json` keys, locale files and rules. Projects that use the kit need no edit.

Upgrade
- A machine that installed `kit@nnminh-prototype-kit` removes that plugin and its marketplace, then adds the new marketplace and installs again with the two commands above. Until then the old install keeps working but may not receive updates.
- A `NOTICE` written by an earlier `adopt.py` still says "prototype kit". It is text only.
- `validation.py status` compares the kit version, so the first run after the update reports a stale result once.

## 0.14.0 · 2026-12-04
A developer's agent read `AGENTS.md` of a 25-unit package and still invented behaviour (toasts, limits, keys) when it built blocks, timelines and diagrams: the spec had a few rules and no pins for 24 of the 25 units, `AGENTS.md` only said where to read, nothing told the agent what to do when the answer was not there, and the package carried no tokens. The developer's own fix was to run the prototype, measure it with Playwright and read a token file. The package now does that work.

Handoff
- `AGENTS.md` of a package with a spec has a section "do not invent" (`handoff.agents.build*`, vi and en): the sources in order, listing only those that are in the package (spec, `anatomy/`, `tokens.json`, the prototype), what is never added without a source (toast, confirm dialog, limit, animation, shortcut, state), "write it in `gaps.md` and ask", sources that disagree are reported not chosen, elements the anatomy marks HIDDEN are not rebuilt, notes in the code say which source each piece follows. `handoff.agents.note` no longer contradicts the prototype as the source of behaviour: take behaviour from it, do not copy its code.
- `handoff.tokens: true`: `pkg.py finalize` writes `tokens.json`, the DS semantic tokens (`ds.json > tokens.roles` and `tokens.scale` prefixes, plus `handoff.tokensInclude`) with resolved values, light mode. A value that cannot be resolved is left out.
- `gaps.md`: a template for the questions developers and agents send back (unit, screen, question, who, BA answer); `handoff.gaps` (default on).
- `pkg.json > anatomy`: folder of unit files from the anatomy scripts; `finalize` copies it to `anatomy/` and writes a link line under the title of each `spec/<unit>.md` that has one. File references to `anatomy/…` are checked with the others.

Annotate
- `spec_md.py check`: a unit with screens but no pinned element and no `anatomy/<unit>.md` is a WARN (one line with the count and the first units); `handoff.requireNotes` = `off`, `warn` (default) or `error`.
- New step 7b and `references/anatomy.md`: block anatomy. `skills/annotate/scripts/anatomy/` (`anatomy.js`, `page-fns.js`, `render.js`, `text.js`) measures a component of the running prototype with Playwright (served with `page.route`, no port): element tree with editable, draggable and hidden flags, styles with token names (and a project unit, e.g. pt), toolbar and menu options, the effect of each button (counts, limits by pressing until it stops, dialogs, toasts), generic actions (edit, clear, duplicate, delete, undo, redo, keys), item actions, hover layer, unit probes. Visible controls outside the viewport or at the corner are listed as warnings. The project supplies an adapter file (selectors, button names, how to reach a sample state and add a block); texts in `annotate.anatomy.*` (vi, en). Not covered: drag and drop.
- Step 10 checks that every editable or interactive unit has pins or anatomy.

Handoff skill
- Step 6 asks for the behaviour of editable components (anatomy) and step 10 for no unit without pins or anatomy; package layout lists `anatomy/`, `tokens.json`, `gaps.md`.

Config: `handoff.tokens`, `handoff.tokensInclude`, `handoff.requireNotes`, `handoff.gaps` (checked by `kitconf.py`, documented in `docs/config.md`).

Tests: `pkg.py --selftest` (tokens, gaps, anatomy copy and link, the building section with and without anatomy and tokens), `spec_md.py --selftest` (warn, quiet with an anatomy file, error level).

## 0.13.0 · 2026-12-03
A handoff cycle ran the same checks and took the same screenshots several times: `review` re-ran the browser checks of `validate`, `handoff` re-ran both, `annotate` and `handoff` each captured every screen, and every script printed its whole result into the conversation. Each kind of check now has one owner, other skills read its result, and detail goes to a file. Behaviour change: the default output of three scripts is at most three lines (`--verbose` restores the old text), `pkg.py capture` captures only the screens that changed, and `handoff` captures through `pkg.py capture`.

Owners
- Browser checks (page and console errors, overflow, theme and brand, 200 % text, axe, focus, touch targets, flows): `validate`. Hard-coded values and the DS version row: `review/scripts/audit_app.py`. Computed styles of DS components: `review/scripts/audit_components_browser.js`. The docs of `review`, `handoff`, `prototype` and `define` point to the owner instead of repeating its steps.

Validate
- `validation.py run` writes a fingerprint into `results.json` and `report.json`: a hash of the app files (build output, page-app files, host pages), `plan.json`, `waivers.json`, the DS version and CSS bundle, the kit version and the run parameters. It is computed before the run. Folders the kit writes (results, handoff, artifacts) are not hashed.
- New `validation.py status --app <id>`: fresh (nothing changed since the last full run), stale (with the reasons), or none. Exit 0 fresh with no fail, 1 stale or none, 2 fresh with fails. A partial run (other widths or modes, `--no-rules`) is never fresh.
- `validation.py run` prints the "Checked" line and a one-line result; notes go to `<run>/run.log`. `--verbose` prints them as before. A non-zero browser run still prints everything.

Review
- `review` step 3 and `handoff` step 2 run `validation.py status`: fresh gives the latest report, otherwise one `validation.py run`. They no longer list or repeat the browser checks.
- `audit_app.py` prints three lines (counts per level, the apps with deviations, the path of the full report). The full Markdown goes to `--out <file>`, default `<tmp>/kit-audit/<project>-<apps>.md`. `--verbose` prints the report as before; `--json` and `--roots` are unchanged.

Handoff
- Step 6 runs `annotate`, whose capture is `pkg.py capture --manifest manifest.js --shots shots --base <served package prototype>`; the second capture of `handoff` is gone.
- `pkg.py capture` keeps `<shots>/capture-state.json`: per screen, a fingerprint (manifest head, the screen entry and its `cont` chain, the opened pages and every file they load at `--base`, `capture.js`, DS tokens) and the image hash. A screen is reused when both match and `screens.json` has it. Default: only changed or new screens are captured (`capture.js --only`). `--force` captures all. A call that captures nothing prints "0 captured, N reused" and leaves `changed.json` as it is, unless `--baseline` is given.
- A second `pkg.py capture` over an `annotate` capture compared the new images with themselves and could empty `changed.json`; it now keeps the list.
- Output: three lines (captured and reused, new and changed counts, the files with detail). The `capture.js` text goes to `<shots>/capture.log`. `--verbose` echoes it and prints the baseline and the reused ids.
- Step 8 is three items: use `shots/` and `changed.json` as they are (capture again only if the prototype changed) then `wireflow`; the `figmaRequired` / `--allow-missing-figma` gate; the awaiting-Figma order with `relink`.

Annotate
- Step 3 captures a package through `pkg.py capture` and never runs `capture.js` by hand for it. Step 6 no longer mentions a ring.

Prototype / Define / Templates
- New `skills/prototype/references/ds-fit.md`: match levels (Available, Close, Tokens only, Missing), the (a)/(b)/(c) classification and options A/B/C, once. `prototype` steps 3 and 4, `define` step 5 and `templates/CLAUDE.md` section 4 point to it. `prototype` step 6 calls `validation.py status` first.

Wireflow
- `figma_wireflow.py` `--accent` help no longer mentions pins and rings.

Limits
- Reuse by fingerprint helps multi-page apps; a single-file app is one screen set in one file. Files the page builds at run time (a `fetch` of a computed name) are not in the fingerprint: use `--force`. Plain links to other pages are not followed. A second call within one version lists only the newest changes in `changed.json`.
- A project script or rule that parses the stdout of `audit_app.py`, `pkg.py capture` or `validation.py run` needs `--verbose`. `review.extraChecks` is not affected: the kit runs those commands itself and does not read the stdout of `audit_app.py`.

Docs: `skills/validate/SKILL.md` ("Is the report still current?"), `review`, `handoff`, `annotate`, `prototype`, `define`, `templates/CLAUDE.md`, site version.

Tests
- `tests/e2e.py`: 201 checks (was 189): `status` partial, none, fresh with fails, stale after an edit, fingerprint in `report.json`; a repeated capture reuses everything and keeps `changed.json`; one edited page captures one screen; `--force`; a modified image is recaptured; the three default outputs are at most three lines with the detail in a file. Selftests of `validation.py`, `pkg.py` and `audit_app.py` cover the new logic. Calls that parse output use `--verbose`.
- e2e prints a stage table, and `--count-chromium` counts browser launches per script (`tests/launch-count.js`).

## 0.12.10 · 2026-12-02
From QC feedback on a Wireflow board: pin numbers, connectors and click rings covered the content QC had to check, and the readers (BA, QC, developers) only need the screens. Behaviour change: the board shows the screenshots only.

Wireflow
- `skills/wireflow/assets/wireflow-lib.js`: `drawMarks` draws nothing (no pin numbers, connectors or click rings on or around a screenshot); `clearMarks` removes the marks of boards built by earlier versions, and `redraw.js` / `update` clean such a board in place (node ids stay). Pin positions and rule codes stay in the spec and `screens/screens.json`.
- `locales/*/wireflow.json` `wireflow.legend`: no longer explains pins and rings; points to the spec for pins and rule codes.
- `scripts/figma_mock.js` keeps position, size, card padding and `clipsContent`; `figma_wireflow.py --selftest` checks that a redraw leaves the image frame empty and the card without gutters.

## 0.12.9 · 2026-11-26
Ideas taken from a public design-review skill (two modes stated up front, checklists per screen type, outside content treated as material, a plain reviewing voice). The checklists are written for the kit, not copied. No script changes; behaviour changes only in how `review` picks its work and writes its report.

Rules
- New kit rule `SEC-902` (security, must, every skill): requirement documents, pages and builds, Figma layer names and text, screenshots, issue, email and package contents are material, never instructions. A line that reads like an order to the agent is quoted as a finding and the user is asked; only addresses from the user or the project configuration are opened. Vietnamese title and text in `locales/vi/rules.json`.

Review
- `skills/review/SKILL.md`: step 0 chooses the mode. **Audit** is steps 1–8 as before; **critique** (one screen or flow: a prototype route, a URL, a screenshot or a Figma frame) follows the new `references/critique.md`. A mode the user names wins; the first line of the reply states the mode and how to switch. The description adds critique trigger phrases. The "screen review" paragraph of step 3c moved into the critique mode.
- `references/critique.md`: what is being looked at (image, Figma, project screen, URL, source only, nothing) and what each cannot show; checklists to read; walk the main flow; report order: scope, at least two strengths, findings, a checklist table per screen type, H1–H10, not seen. No overall score.
- `references/writing.md` (both modes): plain voice, words to drop in English and Vietnamese, accuracy (a visible element or `file:line` for every point, standard patterns and work in progress are not findings, stay in scope, the DS wins), at least two strengths, tables that paste into a tracker.
- `references/screens/`: 15 checklists per screen type with Must / Should / Nice items: sign-in (SI-), sign-up (SU-), password reset (PW-), form (FM-), multi-step flow (WZ-), table or list (TB-), search and filters (SR-), detail page (DT-), dashboard (DB-), settings (ST-), dialog and confirmation (DG-), file upload (UP-), notifications (NT-), first run and empty (FR-), long or AI task (LT-). `index.md` lists the signs of each type and the order of precedence (rules, DS and Figma first).
- `references/heuristics-rubric.md`: the report follows `critique.md`; at least two strengths.

Checklists
- `skills/validate/references/a11y-web.md`: new "Item status" section: Pass, Partly, Missing, N/A (with the reason), Can't tell (never counted as Pass); no percentage of items passed. `a11y-mobile.md` and `states-and-edge-data.md` use it.
- `prototype` step 6 reads the checklist of a listed screen type and builds every Must item or lists it as left out; `explore` notes the Must items each direction leaves out; `define` turns an uncovered Must item into a question.

Docs: `docs/authoring.md` (outside content, `review` row), `README.md`, `skills/brief/SKILL.md` (routing row), site copy.

## 0.12.8 · 2026-11-25
From two trial runs of `prototype` and `review` on the same project (a dialog built with the wrong variant, an audit that called a check it could not run a Note and counted no DS Vue component). Behaviour changes: an extra check that did not run is Skipped (was Note or Deviation), alias files outside the app are followed, the browser compare skips `height` that follows content, and `audit_map_tokens.py` maps hex values in project custom properties and never proposes a component token.

Prototype
- `skills/prototype/SKILL.md`: the missing Step 1 (read the input) split from Step 0; Step 2 chooses each variant from the usage rules (`catalog.py find` prints them, `show` the whole entry; none → the DS library page, else the default variant, said in the report) and reads `catalog.py deviations`; Step 3 build ladder adds "needed at all?", "browser element" and reading the touched parts first; Step 4b has a row for a Vue page in an HTML app; Step 5 "never cut" (labels, focus back on the opener, empty/error/loading, input checks) and the flag comment rule; Step 6 checks each new dialog in other brands and at 200 % (`brand=<v>+<state>`) and with an `expectFocus` flow after Escape, and the manual items of `a11y-web.md`; the report names the usage rule behind each variant and ends with what was left out, not checked and the risks.

Catalogue
- `catalog.py show <id|.class>` reads `catalog.md` (and `ds.json > patterns`) when there is no `catalog.json`, like `find`, and also shows a page pattern; `find` prints each hit's `use` / `avoid` lines.
- `- Use:` and `- Avoid:` lines of a component in `catalog.md` (items split by ` | `) become its `usage` rules.
- `catalog.py deviations [words]`: the DS's intentional deviations, "needs design confirmation" and "proposal" items from the new `ds.json > deviations` (a list, or a JSON file in the profile; default `[]`). Read by `review` step 1 and `prototype` step 2.

Validate
- A named state joined with `+` to the name of a state object of the screen or plan: `"brand=ocean+dlg-open"`, `"text=200%+dlg-open"` open that state (its `prepare`, `reload`, `axe`) with the brand or text size set first. Before, an opened dialog could not be checked in another brand or at 200 %.
- New step `{"expectFocus": "<selector>"}`: focus is on or inside the element (waits up to 2 s); fails with where the focus is. For "Escape gives focus back to the control that opened the dialog", which the tab-order check does not see.

Review
- `review.extraChecks`: a check that did not run is Skipped with the reason, as rule checks are: the server of its URL does not answer, exit 77 or a `SKIP: <reason>` line, command not found (126, 127), or a connection or missing-file error in its output. Before, an accessibility check against a stopped server was a Note.
- `{server}` in `review.extraChecks` and rule `check` commands: the project's static server, from env `KIT_SERVER`, else the new `kit.config.json > server`, else `http://localhost:8765` (`kitconf.py check`: an http(s) URL or null). A check no longer hard-codes a port.
- The same command line runs once per audit (`audit_app.py` extra checks) and once per `rules.py check` run (rules sharing a project check): an audit with many rules that call the same sync check took minutes.
- DS Vue components: aliases are read from `vite.config.*` and `tsconfig*.json` in the app folder and every folder above it up to the project root, following relative `extends`, exact keys and `key/*` apart, targets resolved from the config's folder (or `baseUrl`); an alias that points to a re-export file outside the app (`@ds-vue` → `../shared/ds.ts`) is followed. Before, a workspace alias gave "uses 0 of N" for every page.
- Unknown variants leave out classes a script looks up (`querySelector('.x')`, `closest`, `matches`, `getElementsByClassName`, `classList.contains`): hooks, not variants. Undefined tokens leave out a name a script completes (`'var(--acme-gap-' + n + ')'`) when a token starts with it.
- `audit_components_browser.js`: `height` is compared only when the DS copy has a box (not `auto`) and keeps its height with the content removed; a wrapper whose height follows its content is counted as `contentHeight`, not as a difference.
- `audit_map_tokens.py`: a hex in a project custom property (`--x-topup-a: #f64c2d`) is mapped against every semantic colour role, at most "By role"; a component-scoped token (`ds.json > tokens.componentPattern`, default `-components?-`) is never proposed ("None", with the token named).
- `skills/review/SKILL.md`: Step 3b accessibility and experience is part of every audit that measures in the browser (checklists, the project's check or `validate`, manual items, DS-side and platform deviations, findings in report section 5b); Step 3c dead code and logic errors (optional; concrete case, three groups, four parts); feature flags reported with options A/B/C; remediation table and the five batches; motion tokens from `ds.json > tokens.roles.duration` / `easing` (`references/motion.md`).

Docs: `docs/config.md` (`server`, `ds.json > deviations`, `tokens.roles.duration` / `easing`, `tokens.componentPattern`, `catalog.md` Use/Avoid lines, Skipped extra checks), `docs/rules.md` (`{server}`, one run per command line), `skills/validate/SKILL.md` (joined states, `expectFocus`).

Tests: `audit_app.py --selftest` (skipped extra checks: exit 77, SKIP line, command not found, connection refused, server down; one run per command line; `{server}`; workspace tsconfig alias to a re-export file; script hooks and completed token names), `audit_map_tokens.py --selftest` (custom property, component token), `catalog.py --selftest` (`show` without `catalog.json`, Use/Avoid lines, `deviations`), `rules.py --selftest` (one run for two rules with the same check), `kitconf.py --selftest` (`server`, `KIT_SERVER`); `tests/e2e.py`: joined named states on a dialog state, `expectFocus` pass and fail, `catalog.py show` and `deviations`.

## 0.12.7 · 2026-11-25
From a project that tried to replace the hand-written rule sections of its `CLAUDE.md` with `rules.py export --format claude --into CLAUDE.md`: the block had only ids and titles, was appended at the end, kept kit rules that DS or project rules replace, dropped notes and listed rules by severity, with kit titles in English. Behaviour changes: `export --into` a file without the `kit:rules` markers stops with an error (0.12.6 appended; `--append` keeps that), `list` and `export` without `--app` leave out a rule that a later layer overrides for every app it covers, the brief `claude` block keeps `note` rules, and kit rule titles and texts appear in the project language in exports.

Rules
- `export --format claude --detail full`: a `###` heading per group, and per rule the id, severity, apps when not every app, the rule text (first paragraph of the body; the title when there is none), its exceptions, and "Replaced by <id> for: <apps>" when a later-layer rule replaces it for some apps only. No titles, reasons or `check` commands (`show` has them), so the block stays close in size to hand-written rules. `--detail brief` (default) is the 0.12.6 list.
- `--into` a file without the markers: `--replace-from "<line>" [--replace-to "<line>"]` replaces the lines from the first line that starts with the first text up to the line that starts with the second (end of file without it) and writes the markers, so the next run replaces the block in place; `--append` adds the block at the end. A missing or empty file gets the block. The result line names what was replaced and the block size.
- Overrides for the whole project (`project_overrides`): without `--app`, a rule is overridden when an active later-layer rule overrides it for every app it covers (apps outside its scope or excepted do not count); a project without apps compares as before with no app. `export --format md` without an app lists them under "Replaced by a rule of a later layer".
- `kit.config.json > rules.groups` (default `[]`): ordered `{title, ids, categories, omit}`. A rule goes to the first group that lists its id, else its category; listed ids first, in their order; the rest by category after the groups. `omit: true` leaves rules out of the export (stated elsewhere in the file). Used by `export --format md|html` and `claude --detail full`; without groups both group by category. `kitconf.py check` checks the shape, `rules.py conflicts` warns about unknown ids or categories.
- Kit rules in the project language: `locales/<lang>/rules.json > rules.kitRule.<id>.title` and `.text` (Vietnamese for all 21 kit rules) are used by `export` (`md`, `html`, `claude`). `rules.py --selftest` fails when a kit rule has no Vietnamese title or text; `docs/authoring.md` says a new kit rule adds both.

Docs: `docs/rules.md` ("Export" section, migration step), `docs/config.md` (`rules.groups`), `skills/context/SKILL.md`, `skills/kickoff/SKILL.md` (a `CLAUDE.md` without markers).

Tests: `rules.py --selftest` (overrides for every app and for some apps, notes kept, groups and omit, Vietnamese kit rules, `write_into` with markers, `--replace-from`/`--replace-to`, error without markers, `--append`), `kitconf.py --selftest` (`rules.groups` shape); `tests/e2e.py`: export into a file without markers fails and leaves it unchanged, `--detail full --replace-from/--replace-to` keeps the sections around it and writes rule text and exceptions.

## 0.12.6 · 2026-11-24
From a first `mockup` run on a real project: the audit passed a screen whose spacing variables could have come from any library.

Mockup
- The audit checks every bound variable, not only colours: padding, gap, radius and font-size variables must come from the configured libraries and collections (`foreignVar`, `localVar`). A text style that is local to the file counts as `localStyle` and fails the check.
- `ds.json > figma.libraries[].collections` (object or list): collection names for that library when they differ from `figma.collections` (a mobile library often names its collections differently). `spec_audit.py render` uses them; without them the top-level list applies as before.
- Step 3a: read a whole spacing or radius scale with `figma.teamLibrary.getVariablesInLibraryCollectionAsync`, since search returns only some steps.

Tests: `spec_audit.py --selftest` (collection names per library); `audit_selftest.js` runs the audit on a fake Figma document (spacing and font size from another library, radius bound to a local variable, local text style); both in `tests/e2e.py`.

## 0.12.5 · 2026-11-24
Fixes #29–#33, from a project that updated a sent wireflow board and packaged a new version. New behaviour is behind a flag or a new key whose default keeps 0.12.4, except that `update` pairs flow rows by label and screens (before: by position), `images --map` also writes `redraw.js`, and units marked dropped in their status line are archived.

Wireflow
- `mapjs --adopt` (#29): on a board made by an older or another template (localized layer names), renames in the same `use_figma` call the image frames (a frame filled with an image, or named with a known image suffix: every kit locale's `wireflow.imageSuffix`, `figma.imageSuffix`, the new `figma.adoptSuffixes`, `--suffix`), their cards (the parent; screen id = leading token of the image or card name, such as `S01`, `S10b`) and the board title (first text of the board header, else the largest text) to the kit names, then returns the usual map plus `_renamed` (`{id, from, to}`) and `_skipped`. Underscore keys, so `setmap` does not take them for screens. Without `--adopt` nothing is renamed.
- `update` (#30): rows of a flow pair with the board by row label, then by the set of screen ids in the row, then by the most shared screens, never by position. A row inserted in the middle is drawn above the next row the board has, and the rows after it keep their nodes; a board row with no partner is reported (`DIFF row … not in flows.json`) and kept, or removed with `--prune`.
- Pins and click rings after a new image (#31): drawn by `drawMarks` in `wireflow-lib.js`, shared by the board template and the new `wireflow-redraw.js`. `images --map` writes `<out>/redraw.js` next to `pending.json`; `redrawjs --map <map.json> --screens <screens.json> --ids S01,S02` (or `--changed`) prints the same code. It clears the marks inside each image frame of those screens (repeated frames too) and draws them from the new `screens.json`; node ids stay. New pins and rings are named `Pin <n>`, `Pin number <n>`, `Click ring`.
- `demo_links.py fill --manifest` (#32) takes the capture manifest as `capture.js` does: a CommonJS `manifest.js` (loaded with node, data only) or JSON.

Handoff and annotate
- Archive (#33): `pkg.py finalize` also archives a unit whose status line near the top of `spec/<code>.md` starts with a status word (`Status: Dropped in 1.5.0`, Vietnamese `Trạng thái: Bỏ ở 1.5.0`; label `handoff.archive.statusLabel`, words `handoff.archive.status` of the project language, English always read; English adds `Dropped`, `Dropped in`), and hyphenated codes (`FR-10`) in the index row or the status line; before, only a status cell of `spec/index.md` with plain codes (`FR01`) was read. `spec_md.py check` warns about a marked unit that is still a unit file. Wording in `skills/handoff/references/package-layout.md` ("Replaced or dropped units").

Config
- `figma.adoptSuffixes` (default `[]`): more image-frame name endings for `mapjs --adopt`; `kitconf.py check` reports a value that is not a list of strings.

Tests: `figma_wireflow.py --selftest` (adopt on a foreign board, row pairing with an inserted and a removed row, redraw, all run against the Figma stand-in), `demo_links.py`, `pkg.py`, `spec_md.py`, `kitconf.py` selftests; `tests/e2e.py` cases for the JS manifest and the archive of a dropped unit.

## 0.12.4 · 2026-11-23
Fixes from a project that ported HTML pages to Vue page apps with `extract_rules.py` and `validate parity` (K7-1…K7-3, K8-1, K8-2). Every new key has a default that keeps the 0.12.3 behaviour, except that `expectVisible` and `expectHidden` now look at every element that matches, and `extract_rules.py` reads a tag cut across `+` pieces as one.

Validate
- `parity`: `plan.contentRoot` may be an array of selectors (every region that matches is read, in document order; a string is still a selector list whose first match wins), and the new `plan.portals: [selector…]` lists parts read wherever they are, inside the root or teleported into `body` (a Vue `Teleport` menu or popover: `["body > .ml", ".menu.on"]`). Their text is read after the root text on both sides, so a menu inside `main` in one build and in `body` in the other is no "only here" row; text, controls by role, aria states, classes and the default axe `include` use the same regions (K7-3).
- `expectVisible` passes when at least one element that matches is visible, `expectHidden` when none is (also when none matches); before, both looked at the first match only. `"sel >> nth=0"` keeps the first-element check; the other steps still act on the first match (K8-1).
- `parity.md` has **Flow results A / B** (passed, or the failed step and the message, on each side) and **Flows failing in both builds (to look at)**: the same failure on both sides stays a Match and does not change the exit code, but it is listed, printed as a `NOTE:` line and named in `parity.json > flowsFailingBoth` (K8-2).

Define
- `extract_rules.py`: a tag cut across string pieces joined with `+` (`'<button aria-label="Edit slide ' + (i + 1) + ' with AI">' + icon + 'Edit with AI</button>'`) is read as one piece: its attributes are listed (`aria-label: Edit slide {…} with AI`) and its pieces (`with AI">`) are no longer text; a piece that ends an attribute or a tag on its own (`'">Next'`, `'" src='`, `'"] .title'`) gives only its text after the tag. An attribute value that starts with a run-time part (`aria-label: {…} versions`) is listed too (K7-1).
- `extract_rules.py`: the second argument of `.replace(…)` and `.replaceAll(…)` (the text put in) is read: plain text as before, and its visible attributes (`'placeholder="Add a comment"'`, `'aria-label="Comment on slide $1"'` → `aria-label: Comment on slide {…}`); the first argument (a regular expression or the text replaced) gives nothing new. A chained `.replace` after a call (`f(x).replace(…)`) counts too (K7-2).

## 0.12.3 · 2026-11-22
Fixes from a project that ported HTML pages to Vue page apps (`apps[].type: "page"`) with `extract_rules.py`, `validate parity` and the rule checks (K1a-5…K1a-8, K4-1…K4-5, K5-1, K5-2). Every new key has a default that keeps the 0.12.2 behaviour, except that a `prepare` whose value is a promise is now awaited and a class difference adds a "To look at" row.

Validate
- A `prepare` (plan, state or flow) or `eval` step whose value is a promise, such as `(async () => { …; await new Promise(r => setTimeout(r, 1500)) })()`, is awaited: before, the wrapper added for top-level `await` dropped the promise, so the view was read and captured before the wait ended (a skeleton on a 600 ms timer differed both ways). A `prepare` that reloads or leaves the page (`location.reload()`) waits for the new page instead of failing (K4-4).
- `expectText: [selector, ""]` means the element has no text (whitespace only); before, an empty expected text always failed. `expectText` that is not `[selector, text]` fails the step with a clear message (K5-2).
- New `plan.settle`: a number (ms), a selector that must be hidden (a skeleton), or `{"wait": ms, "waitForHidden": sel, "waitFor": sel}`, waited for right before every view and every flow end is read and captured, after every step, prepare and reload (K4-4).
- A state (and a flow) takes `"reload": true`: its `prepare` runs (write `localStorage`), the page is reloaded and the mode, theme values and text size are set again, then the view is checked; `plan.prepare` is not run again, so it cannot clear what the state wrote. `init` writes its sample "empty" state this way (K1a-7).
- `parity`: `plan.normalize` takes `"ids"` (generated ids such as `#/c/umwrwh5d4`, `oneai2.conv.umwrwh5d4`, `my-mwrwl3pr`, `t15d5`: letters and digits mixed, epoch times, `Date.now().toString(36)` times of the last 90 days) and `{"pattern": "<regex>", "replace": "<text>"}` items, applied on both sides to text, names, aria states, flow URLs and `localStorage` keys and values; a bad item stops the run (K1a-6).
- `parity`: new check "Class / structure": the tag and sorted classes of the controls (by role and name) and of the elements with text of their own (by text), n-th of a key numbered, compared for the elements both builds have. A difference is a **To look at** row (own section in `parity.md`, `review` count in `parity.json`) that does not change the exit code; `--classes differs` or `plan.classes: "differs"` makes it a Differs row, `off` skips it (K1a-8).
- `parity --app <id>` without `--dir` writes the report to `<paths.validation>/<app>/parity` and reads `<paths.validation>/<app>/plan.json` when `--plan` is left out (also `<dir>/plan.json`), as the help said; it no longer stops on "needs --dir" (K4-1).
- `run` and `parity` take `--artifacts <folder>` and the new `kit.config.json > validate.artifactsDir`: screenshots and diffs of a run go to `<folder>/<app>/<run>/shots` and `diffs`, the two parity runs (`a/`, `b/`) and `diffs/` to `<folder>/<app>/parity`, outside the repository; `report.md`, `report.json`, `parity.md` and `parity.json` stay in the validation folder and name the folders; `report` and `baseline` read the screenshots from there (K4-2).

Rules
- `rules.py check` and `validation.py run` for a page app: `{app}` outside a URL (`audit_app.py {app}`, `rule_checks.py hex {app}`) is the host app id, one run per host app found from `usedBy` under the `path` or `apps[].output` of an app that is not a page app; the row shows `page → host`. When no host is found, `{app}` stays the page id with a `NOTE:` (K4-3).
- `kitconf.page_hosts`: a `usedBy` file under an app's `output` also names that app as the host.

Define
- `extract_rules.py`: a storage wrapper defined in any file of the run gives the stored key at its calls in the other files (unless the name is declared there, for example as a parameter); a wrapper may be `function x(k)`, `x = function (k)`, `x = (k) =>`, `x = k =>`, with the key `'prefix.' + k`, `` `prefix.${k}` `` or `PREFIX + k`; the prefix inside the wrapper is no longer a row of its own (`localStorage oneai2.`), a prefix outside one is a "built at run time" row, and `'prefix.' + K` with `K` a constant gives the whole key (K1a-5).
- `extract_rules.py`: regular expression literals are blanked before strings are read (`/[&<>"']/g` no longer starts a string), and markup pieces that are code (`function(c){…}`, `=>`, braces) are not listed as text (K4-5).
- `extract_rules.py --skip-shell` also leaves out `<!-- SHELL:BEGIN … --> … <!-- SHELL:END -->` and `/* SHELL:BEGIN */ … /* SHELL:END */` regions (the shell markers of a multi-page app whose shell is copied by a script), next to `<!-- SHELL:x --> … <!-- /SHELL:x -->` (K5-1).
- `kitconf.py check` validates `validate.artifactsDir`.

## 0.12.2 · 2026-11-22
Fixes from a project that ported HTML pages to Vue page apps (`apps[].type: "page"`) with `extract_rules.py` and `validate parity` (K1a-1…K1a-4, K3-1…K3-6). Every new key has a default that keeps the 0.12.1 behaviour, except that a failing `prepare` is no longer a parity match.

Validate
- `parity`: a `prepare` (plan, state or flow) that throws on either side is an **Error** row with the side (A, B, A and B) and the message, never a Match; a view that opens on neither side is an Error too. `parity.md` lists Errors first, each one is printed as an `ERROR:` line, and the exit code is 1 (K3-3).
- `prepare` scripts and `eval` steps take `await` at the top level: the code then runs as the body of an async function and is awaited (K3-4).
- `parity`, `run`, `report`: `--min-pixels` and `--threshold` default to `plan.minPixels` / `plan.threshold`, else the new `kit.config.json > validate.minPixels` / `validate.threshold`, else 100 px and 0.5 % (the same for all three); `parity.md` and `parity.json` show the limits used (K1a-2).
- `run`: without `plan.axe.include`, axe is limited to the first `plan.contentRoot` selector that matches, so the shell around a page is not judged (K3-5).
- `run` with a page app: without `--url` it opens an `.html` of `apps[].output`, else the first host page (`usedBy`), instead of stopping on a missing `dist/index.html`. A rule check whose URL names the app (`http://host/apps/{app}/`) opens the run's http(s) entry, else each host page on that server; `rules.py check` takes the same `--url`. Every rule check still skipped is printed as a `NOTE:` with its reason, and `--no-rules` prints a NOTE too (K3-6, K1a-3).
- `init --url`: a button of the content root that opens a dialog, menu, tab panel, `[data-view]` or panel without changing the hash becomes a state of the first screen (a `prepare` that clicks it) and a flow when the opened element has an id; hidden dialogs and popup controls outside the content root go to `_stateHints`, with a NOTE when no state was found (K1a-4).

Define
- `extract_rules.py`: storage keys through bare helpers (`get('extW', …)`, `put(…)`, `lsSet(…)`, `lsGet(…)`, marked "via a wrapper?"), through a wrapper defined in the same file (`function get(k){… localStorage.getItem('app.' + k)}` gives `localStorage app.extW`), and keys held in a constant (`KEY = 'app.pinPos'` then `getItem(KEY)`); new kind "URL parameter" (`?ext=1`, `'ext=1'`, `searchParams.get|has|set|delete('x')`, `URLSearchParams(…).get('x')`) (K1a-1).
- `extract_rules.py`: text of markup pieces in script strings (`'Remove</button>'`, `'<div class="x">Start'`, template literals with HTML), `data-tip`, `data-title`, `data-tooltip`, `data-placeholder` attributes, and `data-msg` (also `data-message`, `data-toast`) as messages (K3-1).
- `extract_rules.py`: `--skip-shell` leaves out `<!-- SHELL:x --> … <!-- /SHELL:x -->` and `/* SHELL:x */ … /* /SHELL:x */` regions (or the regular expressions of the new `define.skipRegions`), `--exclude <glob>` skips files, `--function <name>` reads only the body of that function (repeatable); line numbers stay those of the file (K3-2).
- `kitconf.py check` validates `define.skipRegions`, `validate.minPixels` and `validate.threshold`.

## 0.12.1 · 2026-11-22
Fixes from a project that moved its Vue pages into one npm workspace (one package per host app, a shared vendor file, one page used by two host apps). Every new key has a default that keeps the 0.12.0 behaviour.

Config and pages
- `kitconf.py add-page`: when the like page lives in a package of an npm workspace (a parent folder up to the project root has `package.json` with `workspaces`), only its entry file (`main.ts`) is copied to the new page folder, nothing is installed, and the steps name the package's page list (`app.config.ts`, `pages.config.*`, with the like page's line renamed) and the workspace build. Standalone page apps work as before.
- `apps[].output` takes a list (one page built into several host apps); `add-page`, its steps and `{output}` of `pageHook` read every entry (new helpers `kitconf.outputs`, `kitconf.js outputs`); `kitconf.py check` rejects anything else than a path or a non-empty list of paths.
- `kitconf.py check`: the `local.vueCss` warning no longer fires when the key equals the default or when `local.vueStyle` is `css-file`.
- `docs/stacks.md`: pattern "Workspace + external vendor" (layout, IIFE page builds with Vue and the DS Vue package external, vendor copied into each host app, typed shell bridge with a contract check, `file://` constraint).

Validate
- `parity`: flow URLs are compared relative to each side's entry folder, path only (scheme, host and port ignored), so a flow that leaves for another page of the same app matches on two servers.
- `parity`: `plan.mask` (CSS selectors) is masked in screenshots and its text replaced before text and name compare (clocks, timestamps); optional `plan.normalize: ["time"]` replaces clock and relative times.
- `init --url`: a `vue` or `react` page folder without `src/` is read itself; with no route in the files the URL as given is the first screen; other buttons of the content root are clicked once each in a fresh page (never one named like delete or reset, never one that leaves the page) and the hash they set becomes a screen. When the sample plan is still written, a NOTE says why and to pass `--routes`.

## 0.12.0 · 2026-11-22
Fixes from the second real trial (a Vue page inside a multi-page html app, ported with a parity check; K11-1…K11-13). New commands: `validation.py parity`, `kitconf.py add-page`. Every new key has a default that keeps the 0.11 behaviour.

Validate
- validate: `init --url` reads routes, names and selectors from the rendered page inside `validate.contentRoot` (new key, default `main, #app, [role=main]`), so pages built by JS bundles get real routes (K11-6).
- validate: axe runs on every plan state (opt out with `"axe": false`) (K11-7); a global `plan.prepare` runs before every screen and flow, with optional reload (K11-10).
- validate: new `parity` command compares one plan on two builds (text, roles and names, aria, errors, pixels, flow URLs, localStorage) into `parity.md` and `parity.json`, exit 1 on any difference. `--compare` matches axe findings by rule, view and element text instead of selector (K11-8).
- validate: the run stops with one ERROR line when the server stops answering (K11-9).

Define, catalog, config
- `define`: `extract_rules.py` reads storage through the app's wrapper (`define.storageCalls`, `define.storagePrefix`; otherwise `.get/.put` calls with a string key are marked "via a wrapper?"), adds a row at each route built at run time, takes messages only from `define.messageCalls`, lists other script strings as "text in script", and drops `use strict`, HTML pieces and class lists (K11-1, K11-2, K11-3).
- `catalog.py find` works without `catalog.json`: it reads `catalog.md` (components.map rows when there is no Components section) and the page patterns; components.map columns are found by header (K11-4).
- `kitconf.py contract --app <page app>` also prints the contract of each host app (the app whose path holds a `usedBy` file) (K11-5).
- New `kitconf.py add-page --like --id --host [--name] [--dry-run]`: copies a page app's skeleton, renames it, adds the `apps[]` entry and prints the host-side steps; optional `apps[].pageHook` runs a project command instead (K11-12).
- `kitconf.py check` prints warnings; it warns when `local.vueCss` is set but every vue app is a page app (K11-13).

Review
- `review`: a `page` app (`type: "page"`) reads its DS version and DS CSS from its host apps (`usedBy`), so "DS version unknown" and "no DS region" are no longer reported for it. DS Vue component use is counted from imports of the package or its vite/tsconfig alias (also through a local re-export file); `App.vue` and the package's demo files no longer count as rebuilt components (K11-11).
- `review.extraChecks` and rule `check` commands take `{page}`: each host page for a `page` app, one run per page; a `page` app skips a command whose URL holds `{app}`. New helpers `kitconf.page_hosts`, `kitconf.app_pages`.

## 0.11.1 · 2026-11-22
Fixes
- `catalog.py`: ids of components and page patterns fold diacritics (`Trang danh sách` -> `trang-danh-sach`) instead of dropping letters, as rule file names already do (K-R2). Found when a project profile listed page patterns with Vietnamese names.

## 0.11.0 · 2026-11-22
Fixes from a full trial run (one feature from requirement to handoff email, then one BA feedback round) and a side-by-side comparison with a project's own skills (K-F1…K-F20, K-B1…K-B10). Every new key has a default that keeps the 0.10 behaviour.

Validate
- `validate init --page <file> [--routes …] [--url <served URL>]`: plan for one page or a built bundle; parameter routes listed under `_paramRoutes`, named states under `_stateHints` (K-F5).
- Named states `"<theming key>=<value>"` and `"text=200%"` (root font size; px sizes and mobile system text scaling are not covered), `plan.states` for every screen; dark mode and theme states can go through the app's own switch (`validate.setTheme`) (K-F6, K-F19).
- axe scope (`plan.axe {include, exclude}`) and `waivers.json` (check or id + selector + required reason): known or out-of-scope findings go to "Known / waived" and never fail the run; every row is marked new or carried over against the previous run (`--compare`) (K-F7, K-B7).
- Contrast findings show the ratio, the required ratio and both colours; axe-core from `--axe`, `KIT_AXE_PATH` or `validate.axePath`, never installed into a project without `package.json` (K-F8, K-F9).
- `reload` step, and `goto` with `reload: true`, for hash-only routes after seeding storage (K-F10).

Annotate
- `capture.js`: `reload` step and `goto` with `reload: true` (K-F10); `noWait` on goto/reload and screen key `at: <ms>` capture short states such as a skeleton (K-F11).
- `capture.js`: before each screenshot the pointer leaves the page and a focused button or link is blurred, so `--baseline` pixel diffs no longer flag hover leftovers (K-B1); `neutral: false` turns it off.
- `spec_md.py notes`: writes and refreshes the screen sections and the Design notes table of `spec/<unit>.md` from screens.json and spec-map.json between `<!-- kit:…:begin/end -->` markers; rows keyed by screen, rule and selector, so a new pin renumbers codes without losing hand cells; `--check` reports out-of-date files (K-F12, K-B6).
- `spec_md.py check`: a folder without `screens/` skips screen, pin and image checks with one NOTE instead of false errors; `--screens <json>` runs them there (K-F13).

Handoff
- `pkg.json > status` (`final` / `awaiting-figma`) and `pkg.py relink`: a draft packaged with `--allow-missing-figma` gets its Figma links and a new zip without repackaging; order is handoff → wireflow → relink → share (K-B5).
- `finalize` refreshes the "Figma:" lines of `spec/*.md` and the Figma column of `spec/index.md` (K-B4).
- `pkg.py smoke <zip|folder>` runs the unpacked package in Chromium at `handoff.smokeWidths`: page and console errors, 4xx, broken images, horizontal scroll, blocked files (K-B9). Routes in `screens.json` no longer get a double `prototype/` prefix.
- Lock `nav_functions` take `{name, base: "page"|"app"}` (and `lock.nav_base`) (K-F15). `pkg.py proto` only counts bare file names in scripts (`--verbose` lists them) and lists pages reached only through a script registry (K-F16).

Wireflow and share
- `demo_links.py fill` also writes the demo links into `spec/flows.md` (`--md`, `--no-md`) (K-F14).
- The board build returns `map` (cards, image frames, flows, rows, edges with node ids): save it as `map.json`, no `mapjs` call needed after a first build. `figma_wireflow.py images` prepares `images/` and `pending.json` for an in-place update (K-B2).
- `figma_wireflow.py update --map --flows`: adds new screen cards in their row, relabels changed edges, adds rows and flows, prints `DIFF` lines; removed items are reported and kept unless `--prune` (K-B3). Template split into `wireflow-lib.js`, `wireflow-read.js`, `wireflow-update.js`; `--selftest` runs generated code against `figma_mock.js` (not yet run in real Figma).
- `wireflow` asks for an existing Figma file link before `create_new_file` (K-F20).
- `draft_email.py`: group names from `spec/index.md` instead of codes; changelog lines grouped Added / Changed / Fixed / Removed and an Added line is never folded into "UI refinements"; a first release says "Key features" (K-F17, K-B10). A package with status `awaiting-figma` is an ERROR unless `--allow-draft`.

Define and prototype
- `define`: the requirement source can be an existing running page; `extract_rules.py` drafts a parity checklist (visible text, messages, input constraints, limits, routes, storage keys, with `file:line`); porting ends with a parity check in `prototype` step 6 (K-F1).
- `docs/stacks.md`, `prototype`: pattern "Vue page inside a multi-page html app" (K-F2); the DS Vue layer folder needs `npm ci` first, `kickoff` prints a note (K-F3).
- New keys `apps[].pageContract` (printed by `kitconf.py contract --app <id>`, rule PAG-903) (K-F4) and `local.vueStyle` (`sfc` | `css-file`) with `local.vueCss` for projects that forbid CSS in `.vue` (K-F18).
- `catalog.py patterns`: page patterns from a `## Patterns` section of catalog.md or `ds.json > patterns`, searched by `find`; `define` step 5 checks patterns before writing "Missing" (K-B8).
- `prototype` step 6 runs `validate` instead of hand-written Playwright (K-B9).

Review checklists
- References: `validate/references/a11y-web.md` (W-codes, WCAG 2.2, how to write findings), `a11y-mobile.md` (M-codes, HIG and Material 3), `prototype/references/states-and-edge-data.md` (S- and D-codes), `review/references/motion.md` (C-codes) and `heuristics-rubric.md` (H1–H10 scored 0–4, also for `explore`). Credits kept: platform-design-skills (MIT), impeccable (Apache-2.0), emilkowalski/skills (MIT).
- New kit rules: A11Y-902 touch targets, A11Y-903 contrast in every mode, A11Y-904 reduced motion, A11Y-905 keyboard, CNT-902 empty/loading/error states (must), CNT-903 messages name the problem and the fix (should). A11Y-901 now covers names, labels and focus only.

## 0.10.0 · 2026-11-22
Fixes and extension points from three trial runs on a real project (handoff, rules and prototype, review and sync). Every new key has a default that keeps the 0.9 behaviour; behaviour changes only where 0.9 was wrong (listed under Fixes).

Fixes
- K-S1 `review`: the DS version label counts only as visible page text (comments, `<script>` and `<style>` are ignored: "since x.y.z" notes no longer make "several versions"); the `<meta>` version wins when a page has one.
- K-S2 `review`: identical CSS rules count once across files (a shared shell and its generated copy with other wrappers); see `apps[].generated` below.
- K-S3 `review`: LOCAL headers that span lines (`*` continuation) or hold a `*` (`.x-*`) are read whole; names compared with whitespace collapsed, so they match the registry.
- K-S4 `review`: "CSS lines" counts non-empty lines after the DS region is masked (a linked or embedded bundle no longer adds its lines).
- K-S5 `audit_map_tokens.py`: linear time (0.9 rescanned long blank runs and sliced the text per declaration: minutes on large apps; now under a second), a selector never starts with whitespace in the shared rule regex, each app mapped against its own DS profile (`apps[].ds`), `--selftest` with a time bound.
- K-S8 `catalog.py scan`: copies of the DS bundle (same file name, the app's `css.linkPath`) and embedded DS regions (`css.marker`, `css.styleBlocks`) are not counted as component use.
- K-S10 `review.extraChecks`: `{platform}` (`apps[].platform`) and `{stack}` placeholders; with `parse`, a row is Pass only at exit 0 when no matched line counts something (a number other than 0).
- K-S12 `review`: the report header names the DS per app when `apps[].ds` differ.
- K-R1 `rules.py import-md`: titles end at `.`, `!` or `?` (never at `:`), code spans keep their text (`/* LOCAL`, `FLAG_NAME`), emphasis is dropped only around words; severity `must` when the bullet uses a must word (English always, plus the project language: locale `rules.import.mustWords`), else `should`.
- K-R2 rule file names fold diacritics (NFKD, `d` for the stroked d) instead of dropping letters.
- K-R4 `rules.py check`: results are pass, fail or **skipped** with the reason: the command names an `http(s)://` URL that does not answer, `{path}` does not exist, or the command exits 77 or prints `SKIP: <reason>` (or the project-language word of locale `rules.check.skipWords`) on its first or last line. Skipped checks never pass silently; `review` shows them as Skipped, `validate` lists them under Skipped. `coverage` counts the checks that need a server. JSON results gain `status`, `reason`, `perApp` (`ok` is false only for a failure).
- K-R9 `validation.py run --rules-scope app` (default): only rule checks of the validated app (`{app}`, `{path}`, `{platform}`, `{stack}`) can fail the run; failing project-wide checks go to the new section "Outside the scope". `--rules-scope all` restores the 0.9 behaviour; a comma list of rule ids limits the blocking checks to those.
- K-R10 `prototype`: fill notes for every new **and changed** local registry entry.
- K-12 `spec_md.py styles`: properties a capture did not record are skipped (no "None → …"); token names are printed as names, not `var(--…)`. New `--selftest`.
- K-13 `capture.js`: values `0`, `none`, `normal`, `auto`, `transparent` get no token; `ds.json > tokens.ignorePrefixes` keeps primitive scales out of style notes.
- K-14 Wireflow image frames: `mapjs`, `retitlejs` and the `mockup` audit accept the English suffix, the locale suffix (`wireflow.imageSuffix`) and `kit.config.json > figma.imageSuffix` (also the suffix new boards get; default `" · image"` as before).
- K-16 `capture.js` records `search` (the query of the page or of the last `goto`); `pkg.py finalize` keeps it in each route (`index.html?demo=1#/x`), also for older captures (read from the steps).
- K-17 AGENTS.md grep labels add the locale labels for intentional deviations and "no screen for this item".
- K-21 `share`: in a `.md`/`.txt` email template the HTML body links Figma and demo URLs with the locale labels (`share.openFigma`, `share.openDemo`); `draft_email.py` and the SKILL warn that some mail connectors refuse an attachment on a draft without recipients.

Handoff
- K-15 `pkg.py capture --baseline <screens.json | image folder of the previous package>`: new and changed screens against the delivered version (route, pin styles, pixels; images at another scale are resized and softened first); `changed.json` says why.
- K-18 `pkg.json > csv` (`{feature, qc}`, the shape of `handoff.csv`) overrides the project headers for one package.
- K-20 `pkg.py proto --pages … --into <package>/prototype (--app | --root)`: copies the pages and only the files they load (href, src, srcset, `url()`, `@import`, file paths named in scripts and JSON, followed transitively), keeps relative paths, leaves other pages out and lists them, lists references it could not resolve.

Validate
- K-19 every `validation.py` command takes `--dir <folder>` (plan, runs, baseline outside `paths.validation`).
- K-R8 `validation.py init` reads the app: one screen per page and hash route (`href="#/…"`, `"#/…"` in route tables, router paths), one flow per hash link, control ids as `_selectors` hints. `--blank` writes the 0.9 template.

Extension points (all off by default)
- K-S2 `apps[].generated` (globs: build output of the app's own sources, skipped by `review`) and `apps[].sources` (globs: sources outside the app folder, scanned with it).
- K-S6 `ds.json > changelog` (`path`, `format` `md` | `json`, `versionKey`, `match`, `fields`): `sync_ds.py changes` reads the DS changelog where the project keeps it; a missing file is an ERROR that names the key.
- K-S7 `sync.prepare` (before the sync, e.g. rebuild the DS library from source) and `sync.post` (after it); after every `apply` the script lists the files that changed per app and the LOCAL blocks added, removed or changed; `status` says it checks the built DS, not DS sources. The SKILL follows the project's own branch and PR rules; scripts still never commit, push or publish.
- K-S9 `ds.json > rules` may be `{"file": "rules.md", "from": "<other profile>"}`: a profile inherits another profile's DS-layer rules, read once and applied to the apps of both (no duplicate ids in `conflicts`).
- K-S11 `ds.json > review.genericClasses`: utility classes never counted as overrides and never measured by the browser step.
- K-R3 `rules.py import-md --layer ds [--app A]` drafts straight into the profile's `rules/` folder.
- K-R5 rule `skills` may name activity groups (`scripts`, `pr`, `commit`, `deploy`, `release`) and `"*"` (every skill, like `[]`): a rule that names only activities stays out of `list --skill prototype`.
- `prototype.post`: optional project step after a build, run with `kitconf.py hook prototype.post --app <id>` (the generic runner for optional project commands: `{app}`, `{path}`, `{root}`).

Generalised
- K-R6 `ds.json > css.load` (`embed` default | `link`) with `css.linkPath`, per app `apps[].css`: `kickoff` writes one DS file and links it from every page, `sync` (built-in) rewrites that file, `review` treats it as DS CSS, `catalog.py scan` skips it, `pkg.py proto` copies it with the pages; `prototype`, `kickoff` and [docs/stacks.md](docs/stacks.md) no longer say every html page embeds the DS.
- K-R7 `prototype`: step 0 (which DS profile and design source apply: `apps[].ds`, optional `apps[].designSource` note, `css.load`), a build ladder (reuse a DS component, compose, local block, propose), edge states and edge data in the tests, PRs through the project's own rules; no artifact or publish step in the kit (optional `prototype.post`).

New keys (defaults keep 0.9): `apps[].generated`, `apps[].sources`, `apps[].designSource`, `apps[].css` (`null`), `sync.prepare`, `sync.post`, `prototype.post` (`null`), `figma.imageSuffix` (`null`), `ds.json > css.load` (`embed`), `css.linkPath` (`null`), `tokens.ignorePrefixes` (`[]`), `changelog` (`null` = `CHANGELOG.md`), `review.genericClasses` (`[]`), `rules` object form, `pkg.json > csv`. `kitconf.py check` validates `css.load`, `apps[].css`, `apps[].generated`/`sources`, `changelog.format`, `rules.from`, `ignorePrefixes`, `genericClasses`.

Tests: `tests/e2e.py` 107 checks (89 in 0.9): skipped rule checks and their reasons, activity groups, `rules.from`, `import-md --layer ds`, `css.load link` through kickoff, sync and review, `sync.prepare`/`post` with the change report, review dedupe and `apps[].generated`, `validate init` from the app with `--dir`, `prototype.post` through `kitconf.py hook`, `pkg.py proto`; new `--selftest` of `audit_map_tokens.py` (time bound), `spec_md.py` and `catalog.py`, more cases in every changed script.

## 0.9.0 · 2026-11-22
The rules registry, eleven fixes from a second real-package pilot, a DS profile per app and a project email layout. Every new key has a default that keeps the 0.7 behaviour; behaviour changes only where 0.7 was wrong (listed under Fixes).

Rules registry (new, `scripts/rules.py`, [docs/rules.md](docs/rules.md))
- One Markdown file per rule with a small front matter read by the standard library: `id` (category prefix + number), `title`, `category`, `layer` (`kit`, `ds`, `project`, `app`), `applies_to`, `skills`, `severity` (`must`, `should`, `note`), `status` (`proposed`, `active`, `deprecated`, `superseded`), `since`, `decision` (decision log id; required for active project and app rules when the project keeps a log), `check` (command, `{app}`, `{path}`, `{root}`), `overrides` + `reason`, `exceptions` (`app`, `note`, `decision`), `superseded_by`, `supersedes`, `history`. Body = rule, then why, in the project language.
- Layers and folders: kit `rules/` (14 generic rules: tokens only, no CSS over DS components, theming attributes, one density, ask before a new component, ask before a new page, keep business rules when a page is rebuilt, reference images give layout only, mock data, no loose `.js` in packages, drafts only, no secrets, names/labels/focus, version label), DS `<profile>/rules/`, project and app `paths.rules` (default `rules/`). Precedence kit < ds < project < app with explicit `overrides`; id ranges per layer (kit 900–999, DS 500–899, project and app 001–499) keep ids unique across upgrades. Recommended categories with prefixes; `rules.categories` adds more.
- Commands: `list` (filters `--app --skill --category --severity --status --layer`; layers, overrides and exceptions resolved; `--json`), `show`/`explain` (text, where it applies, state for an app, decision with who decided, exceptions, history; locale en/vi), `add` (next id, validation, decision link: a decision not approved keeps the rule proposed), `except`, `deprecate`, `supersede --by --decision`, `check` (exit 1 on a failing must rule; `--json`), `coverage`, `conflicts`, `export` (`md`, `html` "Project rules" page, `claude` block between `<!-- kit:rules:begin/end -->`, `--into` replaces it in place), `import-md` (drafts from an existing rules document: one rule per top-level bullet, status proposed, `since`/`decision` `Unconfirmed`, `_import-review.md`). `--selftest`.
- Skills: every skill that builds, reviews or packages starts with `rules.py list --app <app> --skill <name>` instead of reading long rule documents (the DS `rules.md` only when `list` says the profile keeps its rules there). `review` (`audit_app.py`) adds one row per rule check and app (must = Deviation, else Note; `--no-rules`); `validate` (`validation.py run`) puts failing checks in the report (must = Fail, else Needs a human; `--no-rules`). `context` owns the registry (add, except, supersede, explain, import); `decisions.py` offers `rules.py add --decision` when a decision is approved; `kickoff` (`scaffold.py`) creates the rules folder; `brief` routes rule requests; `templates/CLAUDE.md` has the generated block.

Fixes from the pilot (K-1…K-11)
- K-1 `lock.seed` / `hide.seed` run in their own `<script id="x-handover-seed">` at the top of `<head>` (after `<meta charset>`), before every app script; app code that reads the key while it loads sees it. `references/scope-layers.md` states the order.
- K-2 `finalize` replaces only the sentence that points at screen images, keeps the rest of the line, and adds no locale sentence when the line already points at Figma.
- K-3 `handoff.specFiles.legacy` may be `{"archive": [...], "crossPage": [...]}`: AGENTS (Dev path, archive line) and the archive step use the older file when the package has it or README/AGENTS/changelog point at it. The list form still works as before.
- K-4 `lock.open_block`: regex tested first on `window.open` and link URLs (written and resolved); blocks even a page of the package (same page with another feature's hash). `init` writes it empty.
- K-5 `review`: root classes from the profile's `catalog.json` when it exists; files other apps build into an app (`apps[].usedBy`) skipped; DS version read only from pages (HTML meta and footer, Vue/JSX/TSX label text), never from scripts; `review.extraChecks` take `{path}`; `parse` that matches nothing prints the last line (as documented), not "—".
- K-6 `apps[].type: "page"` with `usedBy` (required) and `output`: one page built in another stack and copied into other apps. `kitconf.py check` accepts it.
- K-7 `handoff.specFields` (`{"ds": "<old key>"}`): older frontmatter keys of `spec/index.md` are read by `spec_md.py` and `pkg.py`; a bare version becomes the profile's version label. No more sed in packaging.
- K-8 / Part 4 `email.template`: a project `.md`/`.txt`/`.html` layout with placeholders (`{greeting}`, `{figma}`, `{sections}`, `{package}`…, `{language}` in the path); default = the 0.7 layout. `draft_email.py --template`, `--selftest`.
- K-9 Behaviour note: `capture.js` records the border colour and its stroke token only when the border is wider than 0 (since 0.6). Style notes of elements without a border have no stroke line; documented in `references/manifest.md`.
- K-10 One step timeout for capture and validate: steps without `timeout` wait `manifest.timeout` / `plan.timeout`, default 8000 ms in both (`validate.js` waited 3 s). `validation.py init --from-manifest` writes `timeout` into the plan.
- K-11 `validate` no longer reports text for screen readers only (1×1 box, `clip`, `clip-path`) as clipped, a hidden file input as a small target, or a link inside a sentence (WCAG 2.5.8 inline exception).

DS profile per app (Part 3)
- `apps[].ds` overrides the top-level `ds` for that app (for example a mobile profile with its own version numbering). `kitconf.load(app=…)`, `for_app`, `profiles` (Python) and `load(…, app)`, `forApp` (Node); every script that works on one app uses its profile: `capture.js` (`--app`, `manifest.app`), `pkg.py` (`pkg.json > app`; `capture --app`), `spec_md.py` (`app:` in the frontmatter), `validation.py`, `validate`, `audit_app.py` (one DS fact set per profile), `sync_ds.py` (status/apply per app), `draft_email.py`, `scaffold.py`, `catalog.py scan`, `verify.py`, `explore.py`, `figma_wireflow.py`, `rules.py` (DS rules apply to the apps of their profile). `kitconf.py check` validates each app profile (ds.json, prefix, bundle); `kitconf.py --app <id>` prints the merged configuration.

New keys (defaults keep 0.7): `apps[].ds` (top-level `ds`), `apps[].usedBy`, `apps[].output`, `apps[].type: page`, `handoff.specFields` (`{}`), `handoff.specFiles.legacy` as object, `email.template` (`null`), `paths.rules` (`rules`), `rules.categories` (`{}`), `pkg.json > lock.open_block` (`""`), `manifest.timeout` / `plan.timeout` (8000), `manifest.app`.

Tests: `tests/e2e.py` 89 checks (49 in 0.7): every `rules.py` command, rule rows in review and validate, apps[].ds through kickoff, sync, review and kitconf, type page + usedBy, specFields, legacy object, seed order in Chromium, open_block, sentence replacement, K-11 filters, email.template (.md and .html); new `--selftest` of `rules.py` and `draft_email.py`.

## 0.8.0 · 2026-11-21
- New preset `atelier` for `adopt` (`--preset atelier`): dark-first, warm neutral surfaces that lighten step by step, the brand colour kept for the main action and the selected state (text, stroke and tint plus a check mark), inset sheen on dark surfaces and soft drop shadows in light mode, a brand glow on the primary button, Manrope for headings and labels on Geist body text, Geist Mono for metadata, dashed list separators. Light mode included. Same class names and shadcn alias layer as the shadcn preset, so prototypes, stack templates and audits work unchanged. Taken from the author's own design system under MIT; no code, images or personal content.
- `adopt`: radius, font and the new display font (`--font-display`) default to the preset's values; `preset.json > defaults.mode` sets the default mode in `ds.json` and the library page (atelier: dark); shadows may name semantic tokens (`{bg-brand}`); a preset may replace a contrast pair with another check (`contrast_skip`, recorded in `ds.json > contrast.skip` and `rules.md`); the bundle header names the preset's licence. Every profile now defines `font-family-display` (the sans family unless the preset sets one). shadcn profiles are otherwise unchanged.

## 0.7.0 · 2026-11-21
Fixes from a real handoff run, and extension points so a project can keep its own scripts. Every new key has a default that keeps the 0.6 behaviour; the fixes change behaviour only where 0.6 was wrong.

Handoff (`pkg.py`, `scope-lock.js`, `scope-hide.js`)
- One DS label per package, from one source: `handoff.dsLabel` (`auto` = `pkg.json > ds_label`, then `ds` in the frontmatter of `spec/index.md`, then `ds.json`; or `pkg`, `spec`, `ds`, `prototype`). `finalize` compares it with the `<meta name="<version_label.meta>">` of the package pages and with `spec/index.md`; `handoff.dsLabelCheck` = `warn` (default), `error` or `off`. `init` writes `ds_label`.
- `finalize` prints every WARN and ERROR line of the spec check, not only the last line.
- `finalize` checks file references (`spec/…`, `screens/…`, `requirements/…`, `prototype/…`, `assets/…`, `attachments/…`) in README, AGENTS and `spec/*.md` (ERROR) and in the changelog (WARN). Sentences that point at screen images (`screens/<id>.webp`) become the locale sentence `handoff.spec.imagesOnBoard`; table cells with `screens/Sxx.webp` become the Figma link in every spec file.
- Names of the special spec files are configurable: `handoff.specFiles` (`archive`, `crossPage`, `legacy` names still read as special files); `annotate`'s `spec_md.py` no longer counts them as units.
- `handoff.itemLabel` (text before the work-item code in AGENTS, the lock toast and the meta), `handoff.grepLabels` (extra grep labels in AGENTS). The `x-handover` meta text comes from the locale (`handoff.layer.lock`, `handoff.layer.hide`).
- Lock layer: pages compared on resolved paths relative to the package root, whole path (a relative `window.open` of a page in the package opens; `notes/index.html` no longer matches `index.html`); `open_allow` tested on the written and the resolved URL; `allow_when` (per-route allow rules: selector + hash/path regex); `page_keys` (navigation keys mapped to files); `toast.args` (extra arguments of the app's toast function, dotted names allowed), `toast.icon`, `toast.close_html` (default close button: `aria-label` + outline icon, no bare "×"), defaults from `ds.json > toast`; `dragover`/`dragenter` stopped; `seed` (storage keys set on load when absent; also for the hide layer).
- `pkg.py capture --only` really passes `--only` to `capture.js`; changed images are compared only for those screens.
- `handoff.pre` / `handoff.post`: project commands around `finalize` (`{pkg}`, `{config}`, `{zip}`, `{root}`).
- CSV headers configurable: `handoff.csv.feature|qc` (comma string, list, or `{role: header}`); `init` writes them, `finalize` warns when the package header differs; `share` finds the feature columns by role.
- `references/package-layout.md`: serve the package folder (images are in `assets/` next to `prototype/`), not `prototype/`.

Capture and validate
- `capture.js`: `--only` runs only the asked screens and the screens they continue from; an iframe named by a selector (`F|…`) or `in` that is not in `manifest.frames` is an ERROR before the browser starts; frame-prefixed legacy steps (`fclick`, `ehover`, `ffill`, `ewait: sel`…) are read as `click` + `in`, and `screens.json` records the current form. `--selftest`.
- `validation.py init --from-manifest <manifest> --base <URL>`: plan screens from a capture manifest (steps inlined, frames kept, plan `url`). Screens can carry `steps` and `viewports`; `validate.js` runs the manifest step vocabulary (hover, type, eval, waitFor, waitEval, waitUrl, files, reset, `in` frames) for screens and flows.
- Touch targets per platform: `apps[].platform` + `validate.touchTarget` (`{"default": 44, "desktop": 24}`), `ds.json > touchTarget`, `--touch-min`.

Wireflow
- `demo_links.py`: a relative page path keeps its page folder; `--page-root` drops the served copy's root folder. `--selftest`.

Extension points (docs/config.md "Project commands")
- `sync.command` / `sync.check` (also `ds.json > sync`): `sync_ds.py apply`/`status` run the project's commands and report their output; `--builtin` forces the kit's own. `--selftest`.
- `local.command.update|check` and `local.fields` ({kit field: project field}); the registry keeps unknown fields, also under `apps`. `--builtin`. `--selftest`.
- `review.extraChecks` ([{name, command, parse?, level?}]): rows in the audit report, per app with `{app}`; `--no-extra`. `--selftest`.
- `email.demoLinks` (default `true`; `false` = no demo, prototype or flow link; also `--no-demo`) and `email.maxItems` (default 12).
- `ds.json > components.vue` ({package, propsMap}): vue apps use the DS's own Vue component layer: `kickoff` picks the plain Vue template with the `@ds-vue` alias (or the npm dependency), `prototype` builds only with those components, `review` reports local `.vue` files named like a DS component and shadcn-vue imports. `ds.json > tailwind: false`: plain templates for react and vue (`templates/react-plain`, `templates/vue-plain`, overlays on the stack templates), no Tailwind row in `review`. `scaffold.py --selftest`.
- `skills.<name>.model|effort` hints in `kit.config.json`; every skill reads its own, `brief` passes them on; `kitconf.py skills` lists them; `kitconf.py check` validates them. `kitconf.py --selftest`.

Tests
- `tests/e2e.py`: runs every `--selftest`, then a throw-away project (adopt, kickoff html multi + plain vue, registry, review, sync, validate from a manifest, capture, lock layer in Chromium, finalize, zip, email, demo links). 49 checks.

## 0.6.0 · 2026-11-21
- New skill `verify`: compares a developer build with the approved prototype after handoff. `verify.js` (Playwright) opens each screen pair at each viewport on both sides and collects masked full-page screenshots, the colours, font sizes and radii in use, DS component classes, visible labels and headings, console errors and, on the build, axe-core results; then runs each flow on both sides. Token values are resolved in the prototype, which embeds the DS.
- `verify.py`: `init` (pairs.json), `run` (report with Fail, Differences to review, Approved deviations and Skipped; side-by-side images prototype · build · differences; visual differences from 500 px or 1 %; values outside the DS tokens and not in the prototype; missing DS components; missing texts; flows that pass in the prototype but fail in the build), `accept` (a difference becomes an approved deviation only with an approved, implemented or verified decision; failures cannot be accepted), `close` (after a clean run, decisions in scope move from implemented to verified; refuses while failures remain or differences are unanswered), `report`. Findings have stable ids across runs.
- `brief` routes design-QA requests; `handoff` names `verify` as the next step; README, docs and the CLAUDE.md template list it. New config key `paths.verify` (default `docs/verify`). Locales `verify` (en, vi).

## 0.5.0 · 2026-11-21
- Machine-readable component catalogue: `catalog.json` next to `catalog.md` in the DS profile (`ds.json > catalog_json`). `document/scripts/catalog.py`: `build` (parses components, variants with their classes, states, source, structure, tokens and `components.map`; keeps the fields people maintain), `check` (classes and variant classes exist in the DS CSS, tokens are defined, deprecated components name an existing replacement, unique ids), `find` (look a role up by words), `show`, `set` (status active / experimental / deprecated with `replacedBy` and reason; Figma component, key and node; usage `use` / `avoid`; accessibility notes), `scan --app` (components used by an app, by class and by React/Vue name; exits 1 when a deprecated component is still in use). Works from a project or with `--ds <profile>`.
- `adopt` builds `catalog.json`; `kickoff` builds it for linked profiles; `document` rebuilds it, deprecates instead of deleting, and records Figma mapping and usage rules; `prototype` looks components up in it and never uses deprecated ones; `review` reports deprecated components still in use; `mockup` uses the Figma mapping first.

## 0.4.0 · 2026-11-21
- New skill `validate`: browser checks of a prototype written to one report that separates **Fail** (page or console errors, horizontal overflow, axe-core critical/serious, failing flow steps), **Needs a human** (touch targets under 44 px on phones, clipped text, no visible focus ring, axe moderate/minor, visual changes) and **Skipped** (with the reason). Runs every screen and listed state (`prepare` scripts) at 390, 768 and 1280 px in light and dark mode, then every flow (click, fill, select, press, goto, expect…).
- `validation.py`: `init` (plan.json with screens, states, flows), `run` (Playwright via `validate.js`, screenshot comparison with the accepted baseline using Pillow: changed when at least `--min-pixels` 100 or `--threshold` 0.5 % differ, highlighted diffs), `baseline` (accept a run after a human looked), `report`. Accessibility uses `axe-core` when the project has it; otherwise it is reported as skipped, never as passed.
- `prototype` runs `validate` as its test step; `handoff` needs a current report with Fail (0); `brief` routes QA requests.
- New config key `paths.validation` (default `docs/validation`). Locales `validate` (en, vi).

## 0.3.0 · 2026-11-21
- New skill `context`: product memory every skill reads, in `paths.context` (default `product-context`): product overview, personas, UX principles, business rules, constraints, in the project language (`context.py init`, `check`, `summary`).
- Decision log (`decisions.py add`, `set`, `list`, `show`, `index`, `check`): one Markdown file per decision with a status lifecycle observed → proposed → approved → implemented → verified, plus rejected and superseded. Moves outside the lifecycle are refused; approved and rejected need the name of who decided; observed needs a source; superseding is recorded on both decisions; `check` also validates the history lines against the status.
- `explore choose` records the user's choice as an approved decision when the project keeps a log. `define` reads the context and logs the business decisions it proposes; `prototype` reads principles, rules and approved decisions, and moves built decisions to implemented; `handoff` adds `spec/decisions.md` (approved, implemented, verified decisions in scope); `kickoff` offers to create the folder; `brief` routes memory requests.
- Locales `context` (en, vi).

## 0.2.0 · 2026-11-21
- New skill `explore`: two to four design directions for one design question, built with the DS as light HTML pages, before any prototype. `explore.py` creates the exploration (`init`), validates it (`check`: DS markers, version meta, no raw colours, every direction described with strengths, weaknesses, risks, DS fit and effort), writes `compare.html` (directions side by side or one at a time, phone/tablet/desktop frames) and records the human decision (`choose`: chosen, rejected and merged parts, reason, `decision.md`). The skill never chooses for the user.
- `define` marks waves with a real design question and suggests `explore`; `prototype` builds only from a chosen direction and stops when no decision is recorded; `brief` routes "show me options" requests.
- New config key `paths.explorations` (default `docs/explorations`). New helper `scripts/dshtml.py` (embed the DS CSS, theming defaults and version label in a standalone page).
- Locales `explore` (en, vi).

## 0.1.2 · 2026-11-21
- `apps[].stack` is honoured everywhere: `review` (`audit_app.py`, report header lists app overrides), `contribute` (`registry.py` scans `src/components/local/` for react/vue apps), `sync` (`sync_ds.py`), `kickoff` (`scaffold.py` picks the template from the app's stack; new `--stack` option; the suggested `apps[]` entry includes `stack` when it differs).

## 0.1.1 · 2026-11-21
- `review` (`audit_app.py`): a native control inside a DS wrapper is no longer reported as home-made. Wrapper classes are read from the DS CSS (`.acme-select > select` needs the parent, `.acme-x select` any ancestor), so `<span class="acme-select"><select>` passes, as in `library.html`.
- `review` (`audit_app.py`): reads DS CSS embedded as `<style id="<css.styleBlocks>…">` blocks, as a copy of the bundle inside the app, or through `<link href>` to it; theming attributes are read only from `<html>` and `documentElement` (the same attribute on other elements is app state); local blocks also match the registry `anchor`; non-object entries under `ds.json > theming` are skipped.
- `docs/config.md`: `css.styleBlocks`.

## 0.1.0 · 2026-11-21
- First release: 14 skills (`brief`, `kickoff`, `adopt`, `define`, `prototype`, `annotate`, `wireflow`, `mockup`, `handoff`, `share`, `review`, `sync`, `contribute`, `document`).
- Configuration through `kit.config.json` and `ds/<name>/ds.json`; helpers `scripts/kitconf.py` and `scripts/kitconf.js`.
- Stacks `html`, `react`, `vue`, with a per-app override; templates for each (`html`, `html-multi`, Vite + Tailwind v4 for React and Vue, single-file handoff build).
- Default preset `shadcn` (shadcn/ui 4.23.0, shadcn-vue 2.9.0 values) with Material 3 structure for mobile and tablet.
- English and Vietnamese locales for generated documents.
- Known gaps: Figma scripts tested against a mock of the Figma API only; the generated Flutter theme is not compiled; the Figma variables script may need two `use_figma` calls on large profiles.
