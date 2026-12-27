---
name: context
description: "Set up and maintain the product context the other skills read before they plan, explore or build: product overview, personas, UX principles, business rules, constraints, a decision log (each decision has a status from observed to verified, or rejected or superseded, and names who decided), the rules registry (one file per rule across kit, DS, project and app layers) and DESIGN.md (how the product should look and feel, for the agents). Use when the user says 'set up product context', 'set up DESIGN.md', 'remember this decision', 'why did we decide X', 'what did we agree', 'record that the team approved…', 'add a rule', 'why is this a rule', 'which rules apply', 'split our rules document', when a project has no product-context folder yet, or when another skill needs product facts it cannot find. Do not use to analyse a PRD into waves (`define`), to compare design directions (`explore`) or to document the DS (`document`). Also use for the same request in any language."
---

# Context: product memory and decisions

Reply in the project language (`kit.config.json > language`). Generated documents use the same language.
Model and effort: `kit.config.json > skills.context` (`model`, `effort`) when set. Work handed to a sub-agent starts with them; when this session runs another model, say so once.

`<kit>` below means the kit root: two folders above this skill's base directory (`${CLAUDE_PLUGIN_ROOT}` when the kit is installed as a plugin).

Scripts: `C=<kit>/skills/context/scripts/context.py`, `D=<kit>/skills/context/scripts/decisions.py` (`--help` lists every command). Folder: `<paths.context>/` (default `product-context`).

Goal: the kit knows the product across sessions, and every decision says who made it and why.
Reason: without memory every session relearns the product; without a status, a suggestion slowly turns into "what we agreed".

## The folder

| File | Holds |
|---|---|
| `product-overview.md` | What the product is, for whom, main jobs, what success looks like, sources |
| `personas.md` | People the team has evidence for |
| `ux-principles.md` | Agreed principles: short, testable, with a reason |
| `business-rules.md` | Rules the design must not break, quoted from their source |
| `constraints.md` | Technical, legal, brand and out-of-scope limits |
| `decisions/D-001-<slug>.md` | One decision each; `decisions/index.md` lists them |
| `modules/<app>/<slug>.md` | Layer 1: one functional area as it is today (screens, flows, standing rules, terms), each line citing its source. See "Two layers" |
| `pbi/<id>/` | Layer 2: one work item (`pbi.md`, `yeu-cau.md`, `hoi-dap.md`, `delta.md`); `pbi/index.md` lists them. See "Two layers" |
| `DESIGN.md` (project root, `paths.design`) | How the product should look and feel: feel, thesis, composition, patterns, beyond the DS, dos and don'ts, reference screens. See "DESIGN.md" below |

## Decision status

| Status | Means | Who sets it |
|---|---|---|
| `observed` | Seen in the product or an existing app; nobody decided it here | Agent, with `--source` |
| `proposed` | Suggested, waiting for a human | Agent or designer |
| `approved` | A named person said yes | Human (`--by` required) |
| `implemented` | Built in a prototype | Agent, after `prototype` |
| `verified` | Checked in the developer build | Agent, after `verify` |
| `rejected` | A named person said no | Human (`--by` required) |
| `superseded` | Replaced by a newer decision | `add --supersedes <id>` |

The script refuses moves the lifecycle does not allow (for example proposed → implemented).

## Set up

1. Load `kit.config.json`. Missing → `kickoff`.
2. `python3 $C init`. It never overwrites existing files.
3. Fill the files from, in this order: what the user tells you; documents they give (PRD, research, analytics summaries); the existing apps and plans in the project. Ask at most 4 questions in one AskUserQuestion round, for the gaps that matter most (users, main jobs, business rules).
4. Anything you inferred and nobody confirmed: write it as inferred, with its source (`(observed: apps/acme-web, Settings)`), and record product or design choices you found as `observed` decisions. Never present an inference as agreed.
5. Remove each `<!-- fill: … -->` prompt once its part is written. `python3 $C check`: no missing file, no invalid decision; remaining prompts are warnings.

## Record and update decisions

- New decision: `python3 $D add --title "..." --status proposed --scope <S-ids, R-ids, app> --context "..." --decision "..." --alternatives "..." [--source "..."]`.
- The user approves or rejects: `python3 $D set <id> approved|rejected --by "<name>" --note "<their reason>"`. Use the person's name as they gave it; never put "team" or your own name.
- A decision changes: add the new one with `--supersedes <old id>`. Never edit an approved decision's meaning in place.
- `python3 $D list --status approved`, `python3 $D show <id>`, `python3 $D check`.

Branches that run in parallel can give one id to two decisions. Before the pull request: `git fetch origin <default branch>`, then `python3 $D renumber --base origin/<default branch>` (`--dry-run` shows the pairs). It gives this branch's decisions the next free ids and updates the lines this branch added; never renumber by hand.

## Two layers: modules and PBIs

Script: `P=<kit>/skills/context/scripts/pbi.py`. Optional: a project without `modules/` and `pbi/` works as before.

Layer 1 says what the product does today; layer 2 says what one PBI changes. A PBI folder is a snapshot of a change and goes stale once delivered, so it is never the place to look up current behaviour: its delta is merged into the modules at handoff (the practice of living documentation and of spec tools such as OpenSpec: work in progress per story, current state per functional area).

| Layer | Where | Holds |
|---|---|---|
| Product | `product-overview.md`, `personas.md`, `ux-principles.md`, `constraints.md`, `business-rules.md` (standing rules only) | The same for every PBI |
| Module | `modules/<app>/<slug>.md` | Purpose, main screens, standard flows, standing rules, terms, and a generated list of the PBIs that touched it. Every line ends with its source: "(PBI 1234, D-012)" |
| PBI | `pbi/<id>/pbi.md` | Header (app, modules, status, version, handoff folder, Figma, source), goal, scope, where it stands (rewritten each round), generated trace (decisions in scope, plans, package, Figma) |
| | `pbi/<id>/yeu-cau.md` | Source requirements quoted word for word |
| | `pbi/<id>/hoi-dap.md` | Questions to PO/BA, verbatim answers, the decision each answer led to |
| | `pbi/<id>/delta.md` | One `## <app>/<module>` section each, lines starting ADDED:, MODIFIED:, REMOVED: (THÊM:, SỬA:, BỎ:) with their source |

Decisions stay in the one log: a decision belongs to a PBI through its scope (`--scope PBI-1234,...`) or because the PBI's handoff package lists it (`spec/decisions.md`), never a copy in the PBI folder. The full spec stays in the handoff package; the PBI folder links to it.

PBI status: `active` → `handed-off` → `merged`; `handed-off` → `active` (rework); `merged` → `active` (a new version); any → `dropped`.

| Request | Do |
|---|---|
| New functional area | `python3 $P module <app>/<slug> --title "..."`, fill it from the prototype and the packages already sent; mark inferences `(observed: …)` |
| New PBI (usually from `define`) | `python3 $P init <id> --title "..." --app <app> --modules <app>/<slug>[,...] [--version] [--handoff <dir>] [--figma <url>] [--source "..."]` |
| Handoff of a PBI (`handoff` step 7) | Merge each delta line into its module, citing "(PBI <id>, …)"; `set <id> handed-off --version <v>`; `merge <id> --by "<name>"`; `check --id <id> --strict` |
| "Where does this rule come from", "what did PBI X change" | `python3 $P trace <id>`; in a module, the citation at the end of the line |
| After any change | `python3 $P index` (index, traces, module PBI lists); `python3 $C check` includes the two layers |

Many sessions on one PBI share one open pull request (rule `PRC-903`): `python3 <kit>/scripts/work.py start <id>` before the first edit, `work.py list` for "which PBIs wait for approval". At the end of a round, rewrite "Where it stands" in `pbi.md` (agreed, open, next; at most 10 lines; add the section to an older file): the next session reads that, not the old conversation.

Moving an existing project: one module at a time, starting with the PBIs in progress; never move all PBIs in one go. A rule in `business-rules.md` that only one PBI needs moves to that PBI's module with its citation; quoted text stays verbatim.

## Rules registry

Rules the team must keep (tokens only, ask before a new page, chips use the DS tag…) are one file each, in layers: kit (`<kit>/rules/`, read-only), DS (`<profile>/rules/`), project and app (`<paths.rules>/`, default `rules/`). Format, fields and use cases: [docs/rules.md](../../docs/rules.md). Script: `R=<kit>/scripts/rules.py`.

| Request | Do |
|---|---|
| "Add a rule", or a decision you just recorded as `approved` states a rule (`decisions.py` prints the offer) | Offer it; on yes: `python3 $R add --title "..." --category <category> --severity must\|should\|note --decision <D-id> [--applies-to <apps>] [--skills <skills>] [--check "<command with {app}>"] [--exception "<app>=<note>=<D-id>"] --body "<rule>\n\nWhy: <reason>"` in the project language. No approved decision yet → the rule stays `proposed`. |
| An app cannot follow a rule | Project or DS rule: `python3 $R except <id> --app <app> --note "..." --decision <D-id>`. Kit rule: an app rule with `--layer app --applies-to <app> --overrides <id> --reason "..."`. |
| A rule changes | New rule, then `python3 $R supersede <old> --by <new> --decision <D-id>`; a rule that is simply dropped: `deprecate <id> --reason`. Never edit an active rule's meaning in place. |
| "Why is this a rule", "explain it to the BA" | `python3 $R show <id> [--app <app>]` |
| "Which rules apply to X" | `python3 $R list --app <app> [--skill <skill>]`; a page to share: `export --format html --out <file>` |
| The project has a long rules document | `python3 $R import-md <file> [--map "heading words=category"] [--layer ds [--app <app>]]`: drafts only (`proposed`, `Unconfirmed` date and decision; `must` when the text uses a must word, else `should`) and `_import-review.md`; `--layer ds` writes into the DS profile's `rules/` folder. Confirm each draft with the user before it becomes `active`. Rules for work that is not a skill (scripts, pull requests, deploys) get `skills: [scripts]`, `[pr]`, `[deploy]`, so they stay out of `list --skill prototype`. |
| Two DS profiles share their DS rules (web and mobile) | `ds.json > rules: {"from": "../<other profile>"}` in the profile that inherits; never copy the rule files (duplicate ids). |
| After any change | `python3 $R conflicts` passes; refresh the summary in `CLAUDE.md` with `export --format claude --into CLAUDE.md` when the project keeps one (`--detail full` when the block replaces the rule sections; groups in `rules.groups`). A file without the `kit:rules` markers: `--replace-from "<first line>" [--replace-to "<line after>"]` or `--append`; never edit the block by hand. |

Never invent the severity, the decision or the date of a rule: ask, or leave it `Unconfirmed` in a proposed rule.

## DESIGN.md

The file at the project root (`paths.design`, default `DESIGN.md`) tells the agents how this product should look and feel. It decides how something looks, never whether it exists (that is the plan and the decisions). Sections, in order: `feel`, `thesis`, `composition`, `patterns`, `beyond`, `dos`, `references`. It never holds token values: names and prefixes only; the DS profile and bundle win on names and values, and rules win over it. Script: `G=<kit>/skills/context/scripts/design.py` (`--help` lists every command).

Set up:

1. `python3 $G init`. It never overwrites an existing file. `init` seeds five default `dos` marked `(observed: kit default)`; delete or confirm them.
2. `python3 $G draft` prints the material: context files, approved and implemented decisions, the chosen direction of each exploration, the validated screens per app, the sections now in the file. It writes nothing.
3. Draft sections 1–7 from that material. Mark every inference `(observed: <source>)`. Pick 3–6 reference screens that passed `validate` or were chosen in `explore`.
4. The designer reviews each section. When they say yes to one: `python3 $G confirm <key> --by "<name>"` with the name as they gave it; never "team" or your own name. Only a human confirms.
5. `python3 $G check` (ERROR exits 1; WARN and NOTE are for the report). `python3 $G update` refreshes the generated index.

| Request | Do |
|---|---|
| Change a confirmed section | A decision approved by a named person first (`decisions.py add`, then `set <id> approved --by "<name>"`). Then edit the section, cite the decision id in it, run `confirm <key> --by "<name>"` again. Never edit a confirmed section silently. |
| Change an unconfirmed section | Edit it; keep `(observed: <source>)` on anything nobody confirmed. |
| The DS, catalogue or rules changed | `python3 $G update`. |

## How other skills use it

| Skill | Reads | Writes |
|---|---|---|
| `define` | All files before analysis, and the modules in scope; business rules win over guesses | Business decisions it proposes, as `proposed`; the PBI folder (`yeu-cau.md`, `hoi-dap.md`, draft `delta.md`) |
| `explore` | Overview, personas, principles, constraints; DESIGN.md | The user's choice, as `approved` (automatic in `choose`); a DESIGN.md change as `proposed` |
| `prototype` | Principles, rules, constraints, DESIGN.md; `approved` decisions in scope | After building: approved decisions in scope → `implemented` |
| `handoff` | Decisions in scope; the PBI `delta.md` | Lists the decisions in the package so developers see the why; merges the delta into the modules (`pbi.py merge`) |
| `verify` | Decisions in scope | Checked decisions → `verified`; approved deviations are not errors |
| `mockup`, `review` (critique) | DESIGN.md: references, dos | — |
| `document`, `sync` | — | `design.py update` after a DS change, when the project has DESIGN.md |
| every skill that builds, reviews or packages | `rules.py list --app <app> --skill <name>` | — (`review`, `validate` run the rule checks) |

Start of any of these skills: `python3 $C summary` gives the short digest. No folder → the skill works without it and suggests `context` once. The same for a missing DESIGN.md.

## Rules

- Never invent users, quotes, numbers, rules or decisions. Unknown → a question or an `observed` note with its source.
- Never mark a decision `approved` or `rejected` without a named person who said so in this conversation or in a document you can cite.
- Never delete a decision; supersede or reject it.
- Keep business rules verbatim; your reading of a rule goes into a decision's context, not into the rule.
- No personal data about real users in these files; personas describe roles, not people.
- A module describes the current state, never history; a line without a source is an inference and says `(observed: …)`. Never mark a PBI merged by editing its header: only `pbi.py merge`.
