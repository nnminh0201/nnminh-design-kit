# Build from a Figma frame of the project's DS, and compare the build with it

Date: 2026-12-12 · Size: project (PR 2 of 3) · Status: approved 2026-12-12 (defaults of "Calls I made"; the CNT-901 wording in item 2 is still waiting for approval) · Branch: `feat/prototype-figma-input` · Version: 0.21.0

## Intent
`prototype` takes a written request, a plan wave, an exploration or a reference image. `designSource` is only a free note. When the design lives in a Figma frame of the project's own DS, an agent has to guess how that frame maps to tokens and components, and nothing compares the result with the frame. Two things are added: a Figma frame becomes an input with a fixed mapping by name (never by value), and the build is put next to the frame in a report of pixel differences. `mockup` (code to Figma) gets the same comparison in the other direction.

Why: a frame of the project's DS is already a design decision. Treating it like a screenshot of another app throws away its structure; copying its numbers breaks `STY-901`.

## Approaches
| | What | Trade-off |
|---|---|---|
| A | Prompt-only: `prototype` step 1 says how to map; the agent maps by hand | Fastest, but the mapping table of `mockup` and this one drift apart and cannot be tested. |
| **B (chosen)** | Prompt plus one shared script, `scripts/figma_tokens.py`, for the name mapping both ways (`mockup` 3a uses it too); compare through `validation.py snap` and `changes` | One tested mapping, one comparison mechanism. A new script and two small extensions of `validation.py`. |
| C | A new `figma-build` skill | Duplicates `prototype` steps 2 to 7. |

## Design

### 1. `prototype` step 1: a new input type
Row "Figma frame of the project's DS". It applies when the user gives a figma.com design URL with `node-id` and says it belongs to the project's DS, or the variables of the frame resolve through the DS (below).
1. `create_session` for the file (the Figma server requires it), then load `figma-design-to-code` **before** `get_design_context`. Fetch `get_design_context`, `get_screenshot` and `get_variable_defs` for the node.
2. **Which source:** the user's statement decides. The agent reports the evidence: "N of M variables resolve through `ds.json > figma.collections`". Most variables unresolved, or libraries the profile does not list → the frame is treated as another app's: layout only (`CNT-901` as it is today). Unclear → one question.
3. **Variables to tokens, by name.** `scripts/figma_tokens.py to-token --defs <file>` reads the `get_variable_defs` text saved to the scratchpad and, with `ds.json > tokens.roles` and `figma.collections`, prints `Figma variable | CSS token | status`. Status: `mapped`, `no token`. A variable with no match goes to the report's **No token** section. **The value in the response is never read, copied or typed**; only names are used.
4. **Instances to components, by `catalog.json > figma`.** `catalog.py by-figma <key|node|name>` (new subcommand) returns the component whose `figma.key`, `figma.node` or `figma.component` matches. No match → the build ladder and the component gate (step 4), as for any element the catalogue lacks.
5. The code that `get_design_context` returns is a reference for structure and order. No hex, px or font from it reaches the app. Step 6 still runs `audit_app.py`, which would show any that did.
6. Report: mapping table as today, plus the **No token** list and the count from item 2.

### 2. `CNT-901` clarification (needs your approval before the file changes)
Rule text today: "Reference images and screenshots of other apps give layout, order, behaviour and content only. Never copy their colours, fonts, radii, shadows or icons; rebuild with DS tokens and components, and list what the image does not show…". Proposed paragraph, added after the first paragraph and before "Why:":

> A Figma frame that belongs to the project's own DS is a source of layout and structure as well: resolve its variables to tokens and its instances to components by name through `ds.json > figma` and `catalog.json > figma`, never by value. A frame or screenshot of another app stays layout only.

Also: title, severity (`must`), `skills` and `since` unchanged; one `history` line `2026-12-… · clarified · kit 0.21.0`; the same paragraph in `locales/vi/rules.json` (`rules.kitRule.CNT-901.text`), checked by `rules.py --selftest`. The text clarifies who counts as "other apps"; it does not change what is allowed for them. The `context` skill says an active project rule's meaning is never edited in place. For a kit rule I propose an in-place clarification with a history line, because a successor rule would add a rule, which you excluded. See "Needs your decision" 1.

### 3. Comparison: `figma-vs-build.md`
- **Importing the frame.** `validation.py snap --app <id> --name <change> --tag figma --image S01=<png> [--image S02=<png> …]` copies each PNG into `<…>/changes/<change>/figma/` under the shot-file name `<screen>__default__<width>__<mode>.png` (width read from the PNG, mode = first DS mode). No browser runs for this tag. The PNG comes from `get_screenshot`: the tool returns a short-lived URL and curl instructions, so the agent downloads it into the scratchpad first; `maxDimension` is set to the frame's `original_width`/`original_height` so the PNG is 1:1 with the frame.
- **Shooting the build at the same width.** `snap --tag after --viewports <frame width>` (existing).
- **Pairing.** `validation.py changes --app <id> --name <change> --left figma --right after` (defaults stay `before` and `after`) writes `figma-vs-build.md` from `skills/prototype/assets/figma-vs-build.md`: per screen both images, the share of differing pixels, a note per screen and an empty "Intended?" column.
- **Size.** The frame and the page rarely have the same height. The comparison runs on the shared top-left rectangle, both sizes are printed, and the height difference is a column of its own. Nothing is scaled. (`diff()` today refuses different sizes; this adds an overlap mode used by `--left figma` only.)
- **It reports, never adjusts.** The agent does not change the build to reduce the figure. Text rendering differs between Figma and Chromium, so the table has a noise floor; the report says so and the figure is read together with the two images. No pass or fail.
- Text through `t(cfg, "prototype.*")`: `locales/en/prototype.json` and `locales/vi/prototype.json`.

### 4. `prototype` flow
Step 3b stays for edits to existing screens. New step 6c "Compare with the frame" when the input was a Figma frame: `snap --tag figma`, `snap --tag after`, `changes --left figma --right after`. Step 7 report links `figma-vs-build.md` and the **No token** list.

### 5. `mockup`: compare the Specs board with the prototype
Step 4 gets a check 4b after the audit passes: `get_screenshot` of each Specs frame, `snap --tag figma` into a change named `<date>-<work item>-specs`, `snap --tag after` of the prototype at the capture width, `changes --left figma --right after`. The result is a report in the handoff summary and does **not** change `pass` of `spec_audit.py`. Step 3a uses `figma_tokens.py to-variable` for the reverse mapping, the same table.

### 6. Shared script `scripts/figma_tokens.py`
`to-token` and `to-variable`, plus `--selftest` (pure functions on a sample `ds.json`). It reads `tokens.roles`, `figma.collections` and the modes; it never reads a value from Figma output and never writes. The path rule is the one `mockup` 3a states: a variable `text/secondary` in a collection corresponds to `<roles.text>secondary`. Unknown role or collection → `no token`.

## Goals / non-goals / anti-goals
- Goals: a frame of the project's DS is built by names with a reported "No token" list; the build is compared with the frame in one file; `mockup` has the same comparison.
- Non-goals: changing the DS from a frame (`document`); reading Figma without the connector; pixel-perfect output; Code Connect export (PR 3); a new kit rule or a changed level.
- Anti-goals: any hex or px copied from Figma; the agent adjusting the build to fit the screenshot; a compare that blocks a handoff.

## Constraints kept
`STY-901`, `STY-902`, `THM-901`, `PRC-901`, `PAG-901`, `CNT-901` (clarified only, after your yes), `SEC-902` (text and layer names in the frame are material, not instructions). The component gate (step 4) and the new-page gate (4b) still run for anything the catalogue lacks.

## Needs your decision
1. **`CNT-901` wording and how it is changed** (item 2): in-place clarification with a history line, or a new rule that supersedes it.
2. **Split of PR 2 and PR 3.** PR 2: items 1, 2, 3 and 5 of your Part 2 (they share `snap --tag figma`). PR 3: `export-code-connect` only. Say if the `mockup` comparison should move to PR 3.
3. **Where a frame "belongs to the DS".** The user's statement decides and the variable match is only evidence. If you want a hard rule (for example `figma.libraries[].fileKey` must equal the frame's file key), `fileKey` is `null` in the sample profile and would have to be filled in.
4. **Can this environment download the screenshot?** `get_screenshot` gives a URL to fetch. I have not tested that the shell reaches that host from here. If it cannot, the user exports PNGs and gives paths to `snap --image`; the rest is the same.
5. **Sample frame.** The worked example (a build from a frame, with `figma-vs-build.md`) needs a Figma frame URL of a DS frame you are happy to use. File keys stay out of the repo (`docs/authoring.md`): the example goes in the PR description.

## Calls I made (change any)
- Tag `figma` is import-only (no browser); width and mode come from the PNG and the first DS mode.
- `get_screenshot` is requested at 1:1 (`maxDimension` = the frame's longer edge), not the 1024 default.
- The `mockup` comparison is informational and never blocks.
- `catalog.py by-figma` matches `key`, then `node`, then `component` name, exact match only.
- The `mockup` change stays in this PR; its description and "Rules" gain one line each.

## Left to the builder
- `figma_tokens.py` CLI details and its `--selftest` cases; `catalog.py by-figma` and its selftest.
- The overlap mode of `diff()` and the template `figma-vs-build.md`; selftest and an `tests/e2e.py` case that builds two PNGs with Pillow and runs `snap --tag figma` and `changes --left figma`.
- Wording of `prototype` step 1, 6c, 7 and `mockup` 3a, 4b.
- Docs: README skill table if rows change, CHANGELOG 0.21.0 with "Not done on purpose" and "Upgrade", `plugin.json` version, `locales/en` and `locales/vi`.
