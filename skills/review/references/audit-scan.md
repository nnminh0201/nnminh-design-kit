# Audit static scan: what it checks and how to read it

Moved out of `review/SKILL.md` step 2 unchanged (audit mode only). Read it before you write the audit.

Rules registry: `audit_app.py` also runs the `check` command of every active rule for `review` (`rules.py check`): one row per rule and app, a failing `must` rule is a Deviation, a failing `should` or `note` rule a Note, and a check that did not run (its server is down, it does not apply to the app, it scanned nothing) is Skipped with the reason: report it as not checked, never as passed. Report the rules without an automated check that matter for the audit (`rules.py coverage`) as checked by reading. `--no-rules` skips them.

Project checks: `kit.config.json > review.extraChecks` (the project's own scripts, for example a feature-flag ledger or an accessibility script) run after the scan; each adds a row (exit code and summary lines; `{app}` = app id, `{path}` = app folder, `{platform}` = `apps[].platform`, `{stack}` = the app's stack) to the app's table, or to "Project checks" when it is not per app. With `parse`, a row is Pass only when the exit code is 0 **and** no matched line counts something (a number other than 0). A check that did not run is **Skipped** with the reason, like a rule check: the server of its URL does not answer, it exited 77 or printed `SKIP: <reason>`, the command was not found, or it failed with a connection or missing-file error; report it as not checked, never as a Note. The same command line runs once per audit (a project-wide check named by several rules or apps). Treat a failing one like any other Deviation: read its output before concluding. `--no-extra` skips them.

Feature flags (when the project lists a flag ledger in `extraChecks`, or its rules name one): report the number of flags, how many are off, and every flag the ledger tags (off without a condition to turn it back on, no comment, different values across files). Options for a flag that has been off a long time: (A) add the comment the project rule asks for; (B) remove the feature and its code once the user confirms it never comes back; (C) turn it back on. Never delete code in the audit.

Counted once: an app whose sources are built into generated files inside it (`multi` shells) declares `apps[].generated` (globs from the project root: skipped) and, when sources live outside the app folder, `apps[].sources` (globs: scanned); identical CSS rules in several files count once either way. Utility classes the DS uses everywhere (icons, scroll fades) go in `ds.json > review.genericClasses`: they are not counted as overrides and not measured in the browser step. A DS file the pages link (`css.load: "link"`) is DS CSS. Each app is measured against its own DS profile (`apps[].ds`); the report header names the DS per app when they differ.

DS with its own Vue component layer (`ds.json > components.vue`): vue apps get a "DS Vue components" row: local `.vue` files named like a DS component (rebuilt instead of used) and shadcn-vue imports are hard-rule violations. With `ds.json > tailwind: false` there is no Tailwind row and Tailwind is never asked for.

When the profile has `catalog.json`: `python3 <kit>/skills/document/scripts/catalog.py scan --app <id>` for each app. Components it lists as deprecated and still in use are findings (level: hard-rule violation), with the replacement it names as the remediation.

DS region = text between `/* <css.marker.begin> */` and `/* <css.marker.end> */`. App region = every other CSS, `style=""`, and per stack:

| Stack | Also scanned |
|---|---|
| `html` | `<style>` blocks, `.css`, `style=""`, `.js` for markup and `var()` use |
| `react` | `.tsx` / `.jsx` / `.ts` / `.css`; `style={{…}}` objects; Tailwind arbitrary values (`bg-[#fff]`, `p-[13px]`, `rounded-[6px]`, `text-[13px]`); default-palette classes (`bg-blue-500`) |
| `vue` | `.vue` templates and `<style>` blocks, `:style` bindings, Tailwind as for React |

For `react` / `vue` the DS CSS is normally imported, not embedded: the script reports the import instead of comparing embedded tokens.

| Item | Meaning | "Deviation" when |
|---|---|---|
| DS version | version the app declares (`<meta name="<version_label.meta>">`, footer label) vs `ds.json > version` | older, unknown, or several versions declared (Note) |
| Embedded tokens | DS tokens the app lacks or holds with another value | missing or changed |
| Redefined tokens | `<prefix>*` defined again outside the DS region (a verbatim copy of a DS definition is allowed) | any |
| Hard-coded colours | hex, rgb/hsl, colour names outside token definitions | any |
| Font size, radius, shadow | raw px or literal values | any |
| Tailwind arbitrary values | arbitrary values that bypass tokens; `bg-[var(<prefix>…)]` is a token use and is not counted | any (palette classes = Note: depends on the Tailwind theme) |
| Component use | DS root classes used; variants (`btn.xxx`) found neither in the DS nor in the app; native `<button>`, `<input>`, `<select>`, `<textarea>`, `<table>` with no DS or local class (a control inside a DS wrapper that the DS CSS styles, such as `.acme-select > select`, counts as DS) | unknown variant or home-made control |
| CSS over DS classes | app rules that touch visual properties (colour, background, border, text, height, padding) of DS classes; selectors equal to DS selectors with other content; verbatim DS rules outside the region are excluded | any |
| Undefined tokens | `var(<prefix>…)` used but defined nowhere | any |
| Theming | values of the attributes in `ds.json > theming` | a value the DS does not declare |
| Local components | registry entries by status, `/* <local.marker>: … */` blocks without an entry | undecided = Note |

Spacing in px (`margin`, `padding`, `gap`) is counted for scale only and does **not** set the level: many places have a token, many are valid. Check clusters before concluding.

Limits of the static scan (state them in the report): native controls are judged by classes in the source (their own, or a DS wrapper class on the parent or an ancestor as the DS selector requires), so controls built by plain JS without a class count as home-made; styles set by JS at run time, colours inside JS strings, inline SVG and CSS-in-JS libraries are not seen; numbers count declarations, not visible places; a class name shared by the DS and the app can be counted as an override. Identical style blocks copied into several files (`multi` apps) count once.
