# Export `catalog.json > figma` as Code Connect files

Date: 2026-12-12 · Size: small to medium (PR 3 of 3) · Status: approved 2026-12-12 (defaults of "Needs your decision" and "Calls I made") · Branch: `feat/document-code-connect-export` · Version: 0.22.0

## Intent
`catalog.json` already stores, per component, a `figma` entry (`component`, `key`, `node`) that `mockup` reads to find the library component. Nothing turns it into Code Connect, so a developer who opens the DS in Figma Dev Mode sees no code for a DS component, even though the kit knows which code component it is. `catalog.py export-code-connect` writes the Code Connect files from facts the catalogue already holds, and lists the components that have no mapping.

Why: the mapping is maintained once, in the catalogue, by `document` (`catalog.py set --figma-…`). The export makes it reach Figma and developers without a second place to type it.

## Approaches
| | What | Trade-off |
|---|---|---|
| A | A script writes one `.figma.ts` per mapped component, from the catalogue only | Small, testable, no Figma call. Property mapping (which Figma property is which code prop) is not in the catalogue, so files are the skeleton plus the variants the catalogue knows. |
| B | A also asks Figma for each component's properties (`get_context_for_code_connect`) and writes the full mapping | Better files, but the script would need the connector; scripts in the kit never call one, and the property step is what the `figma-code-connect` skill already does. |
| C | Call `add_code_connect_map` from the script | Publishes to Figma; scripts never publish (`docs/authoring.md`). |

Chosen: **A**. The files are a starting point; the agent or developer completes the property mapping with the `figma-code-connect` skill (it reads the real property list) and publishes. The export says so in its summary.

## Design

### Command
`python3 <kit>/skills/document/scripts/catalog.py export-code-connect --out <dir> [--stack react|vue|html|all] [--app <id>] [--import-from <specifier>] [--force]`
- `--stack` defaults to the stack of `--app`, else of the project (`kit.config.json > stack`); `all` writes the three folders.
- Reads `catalog.json` (`components[].figma`, `code.react`, `code.vue`, `code.html`, `variants`) and `ds.json > figma.libraries[].fileKey` for the file key. Never calls Figma and never publishes.
- `--out` is created; an existing file is not overwritten without `--force`. Output is three lines at most: written, skipped (already there), listed without mapping; the full list goes to `<out>/UNMAPPED.md`.

### Which components are exported
A component is **mapped** when `figma.node` is filled and a file key is known for its platform (`figma.libraries[].fileKey`, the library whose `platform` matches the app; `null` → the component is listed as "no file key" and the summary names `ds.json > figma.libraries`). `figma.component` and `figma.key` are copied into the header comment. A component with no `figma` entry, a deprecated one (it is listed with its `replacedBy`) and one without code for the chosen stack go to `UNMAPPED.md` with the reason, one line each.

### Files
- **React and Vue:** `<out>/<stack>/<Component>.figma.ts`, a **parserless template**, the format the `figma-code-connect` skill writes (never `.figma.tsx`, never `figma.connect()`):
  - header comments `// url=https://www.figma.com/design/<fileKey>/<ds name>?node-id=<node with : as ->`, `// source=…`, `// component=<code.react or code.vue>`;
  - `import figma from 'figma'`, `const instance = figma.selectedInstance`;
  - `export default { example: figma.code\`<Component />\`, imports: ['import { Component } from "<specifier>"'], id: '<catalog id>', metadata: { nestable: true } }`.
  - It contains **no property mapping**: the catalogue does not know the Figma property names, and an invented prop is worse than none. The DS variants from the catalogue are printed in a comment above the export so the person completing it sees what to map. `<specifier>` is `--import-from`; for Vue it defaults to `ds.json > components.vue.package` when that is an npm name; otherwise the flag is required and the command stops with an `ERROR:` line before writing anything.
- **HTML:** `<out>/html/<id>.html`, a snippet with the DS class and its default variant (`<button class="acme-btn">…</button>`), and `<out>/html/INDEX.md`, a table `Figma component | node | snippet`. No Code Connect file for HTML.

### Where it sits in the skill
`document` step 5 (rebuild) and the "Figma mapping and usage rules" line gain one sentence: after `catalog.py set --figma-…`, `export-code-connect` produces the files. `document` "Sync from Figma" mentions it as the last step. Publishing (`figma connect publish`) and the property mapping are the user's or the `figma-code-connect` skill's work.

## Goals / non-goals / anti-goals
- Goals: Code Connect files from the mappings the catalogue holds; a plain list of what has no mapping.
- Non-goals: property mapping; calling the Figma connector; publishing; a new rule; changing `catalog.json` or `ds.json` structure.
- Anti-goals: an invented component name, URL, import path or prop; overwriting a hand-edited `.figma.ts` without `--force`.

## Constraints kept
`SEC-902`: Figma component names and the catalogue text are material; they are written into comments and strings only after the script escapes quotes and line breaks (selftest case). No file key or URL in the kit repository: they are read from the project's `ds.json` at run time. Examples in docs use `acme`.

## Needs your decision
1. **File type.** You wrote `.figma.ts` for react and vue. The `figma-code-connect` skill confirms parserless `.figma.ts` templates and says `.figma.tsx` with `figma.connect()` is the other, parser-based format. I follow the skill. Say if you want the parser-based format instead.
2. **HTML.** I read "for html, export an HTML snippet" as plain `.html` snippets plus an index, not a Code Connect file. Say if html should also get a `.figma.ts` whose example is that HTML.
3. **Import specifier.** The DS profile has no React import path (only the Vue package). I propose `--import-from` rather than a new `ds.json` key. A key such as `components.react.importFrom` would remove the flag; it adds config surface, so it is your call.
4. **File key.** `figma.libraries[].fileKey` is `null` in the sample profile. Components are listed as "no file key" until it is filled. Alternative: `--file-key` on the command.

## Calls I made (change any)
- The summary counts mapped, skipped and listed components; the list is a file, not stdout.
- A component whose `figma.node` is filled and `figma.key` is empty is still exported (the URL needs only the node); a missing `figma.component` is not an error.
- Stack `html` needs no import specifier and no file key (the snippet has no URL).
- `export-code-connect` is a subcommand of `catalog.py`, next to `scan` and `set`, not a new script.

## Left to the builder
- Function split (pure functions for the URL, the file text and the listing) and `catalog.py --selftest` cases: URL from a node id, `:` to `-`, a deprecated component, a missing file key, escaping of quotes, no overwrite without `--force`.
- A case in `tests/e2e.py` that runs the command on the fixture profile with filled `figma` entries and reads the files and `UNMAPPED.md`.
- Docs: `docs/config.md` (command and the `fileKey` note), README skill table only if a row changes, CHANGELOG 0.22.0 with "Not done on purpose" and "Upgrade", `plugin.json` version. `locales/en/document.json` and `locales/vi/document.json` are added only if the generated `UNMAPPED.md` and `INDEX.md` use project-language text (proposed: yes, with `t(cfg, "document.*")`).
