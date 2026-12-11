# Next-step router: wave status file, `kitconf.py next`, `brief.routes` and `brief.skip`

Status: draft, waiting for the owner's approval.

## Intent and why
`brief` routes a request to a skill by reading what the user says. It does not read the project, so it cannot say "wave 1 is built and validated, the next job is `annotate`". The designer has to remember the chain. The plan that `define` writes is Markdown for people: no tool can tell which wave is done.

Repositories that use the kit are different. One of them (`mds-prototype`) keeps skills of its own (`mds-library`, `mds-local-review`, `pd-worklog`) and forbids some kit skills (`kit:adopt`, `kit:contribute`). Today that knowledge lives in a hand-written block of its `CLAUDE.md`. A router in the kit that does not know it would suggest wrong steps there.

The kit is installed as a plugin (vendored into `tools/kit/` in `mds-prototype`). Anything that lives in the kit (skills, `scripts/`, kit rules) reaches a project when the project updates the kit. Anything in `kit.config.json` or the project `CLAUDE.md` does not. So the logic goes into the kit, and each project only declares what is its own, in `kit.config.json`.

## Goals
- A wave status file per plan, written only by a script, that records for each wave which skill tasks are done and whether the stakeholder demo is approved.
- `kitconf.py next` prints the next step in at most three lines, from signals that exist: config, DS, wave status, evidence. It only suggests; it never runs a skill.
- `brief` runs `next` first, then routes, and knows the project's own skills (`brief.routes`) and the skills it must not offer (`brief.skip`).
- A project with no waves file, no `brief` keys and no plan behaves as today.
- All of it reaches existing projects through a kit update, with no edit to their `CLAUDE.md`.

## Non-goals
- Running skills for the user, or a chain that goes on by itself. The approval gates (new component, new page, the two gates of `contribute`, the stakeholder demo) stay where they are.
- Choosing a model or effort by difficulty, and default model hints (a separate piece of work).
- Status per unit, screen or question. The traceability matrix stays in the plan.
- Status of `verify`, which runs after development and is not a wave task.
- Changing `mds-prototype` or any other project. A note in `docs/config.md` shows how a project moves its `CLAUDE.md` routing block into `brief.routes` and `brief.skip`.

## Anti-goals (failure even if it works)
- The status file becomes a second source of truth that disagrees with the evidence. `next` checks it against evidence where evidence exists (see Evidence).
- A skill marks a stakeholder demo approved, or the router suggests a skill that the project skips.
- A skill fails, blocks or asks something new because there is no waves file. Standalone use writes nothing.
- `next` is slow or has side effects: it reads files and prints, with no browser, no network and no writes.

## Constraints
- `docs/authoring.md` applies: standard-library Python, English messages, `--help`, `--selftest`, three lines or fewer by default, new config keys with defaults in both `scripts/kitconf.py` and `scripts/kitconf.js`, a row in `docs/config.md`, a check in `kitconf.py check`, a case in `tests/e2e.py`.
- Only a person approves; the script cannot tell who is typing, so it asks for a name (as `design.py confirm --by` does).
- Skill text stays short: one line per skill, no copied rule text.

## Approaches considered
**Status file**
- **A. Separate JSON file next to the plan, written only by a script (chosen by the owner).** Clean data, easy for `next`. Risk: it can drift from the plan or be forgotten; reduced by the drift check and the evidence check below.
- **B. A JSON block inside the plan Markdown.** One file, but the script edits in place in a file people also edit; fragile.
- **C. No file, infer status from evidence.** Not possible for the demo approval, and not what the owner asked for.

**Router behaviour.** Print a suggestion (chosen) versus start the next skill. Starting it would pass the approval gates; rejected.

## Design

### 1. `scripts/waves.py`
Next to `rules.py`, because many skills and `kitconf.py` use it. File: `<plan folder>/<plan stem>.waves.json` for a plan at `<paths.plans>/<stem>.md`.

```json
{
  "version": 1,
  "plan": "docs/plans/acme-web-tasks-2026-12-11.md",
  "app": "acme-web",
  "waves": [
    {"id": "1", "name": "Create a task",
     "blocked_by": ["Q3"],
     "tasks": [{"skill": "prototype", "status": "done", "date": "2026-12-11"},
               {"skill": "validate", "status": "todo"}],
     "demo": {"status": "pending"}}
  ]
}
```
- Wave ids are the ids of the plan headings (`### Wave 0:`, `### Wave 1:`), kept as strings: `"0"`, `"1"`.
- `app` is the app of the plan (`define` writes one target app per plan; it is also the first part of the plan file name). A wave may carry its own `app` when a plan spans apps; `next` uses the wave's `app`, else the file's.
- Task status: `todo`, `done`, `blocked`, `skipped`. No `doing`. Demo status: `pending`, `approved` (with `by` and `date`), `not_needed` (with `by` and `date`).
- A task `skill` is a kit skill or an id in `brief.routes`. The order of tasks is the order to run them.
- Commands: `init --plan <file> --app <id> --waves '<json list of {id, name, tasks, blocked_by}>' [--from <older waves file>]` (when the file exists it **merges**: keeps statuses of known wave ids and tasks, adds new ones, marks removed ones `dropped`, never loses a `done`; `--from` carries statuses over from the waves file of an earlier plan file); `mark <wave> <skill> done|skipped|blocked|todo [--note <text>]` and `done <wave> <skill>` (shortcut); `which <skill> [--app <id>]` (prints the wave this skill's task belongs to: the first `todo` task of that skill in the first open wave; exit 1 when none or when two waves tie); `unblock <wave> <question id>`; `demo <wave> approved|not_needed --by "<name>"` (the name is required; "team", "agent" and "claude" are refused); `show [--plan <file>] [--json]`; `check`; `--selftest`.
- `init` writes demo `not_needed` for wave `0` (preparation) and `pending` for the others.
- `--plan` may be left out when exactly one waves file in `paths.plans` has an open wave.
- `check` compares wave ids with the plan's `### Wave <id>:` headings and reports a wave that is in one and not in the other (drift), and any task named with an unknown skill. It prints WARN lines, exit 0, and ERROR with exit 1 only for an unreadable or invalid file.
- Who writes what: `define` writes `init` and, when the user records answers to BLOCKING questions, `unblock`; each skill writes `done` for its own task; the user decides `skipped` (through `define`, with `mark`) and the demo (`demo … approved` after the user says the stakeholder approved; `not_needed` when the user says to run straight on). The script cannot see answers or approvals itself.

### 2. `kitconf.py next [--app <id>] [--json]`
Handles a missing `kit.config.json` (prints `kickoff`). Otherwise loads the configuration for the app and goes down this list; the first match is line 1, the next one or two matches are lines 2 and 3 with their reason:
1. `kitconf.py check` has an ERROR → fix the config first.
2. No DS → `adopt` (or the DS link in `kickoff`), unless `adopt` is in `brief.skip`.
3. The app is on an older DS version than the profile (the same comparison `sync_ds.py status` makes) → `sync`.
4. A waves file with an open wave: in plan order, the first wave that is not fully done. Blocked by a question → name the question ids and say what to ask. Else the first `todo` task whose skill is not in `brief.skip` → "`<skill>` for wave `<id>` (`<app>`)". All tasks done and demo `pending` → "ask the stakeholder for the demo; record it with `waves.py demo <id> approved --by "<name>"`". Demo `approved` → the next wave.
5. A plan in `paths.plans` and no waves file → "`waves.py init` is missing for `<plan>`".
6. A decision with status `proposed` for this app (`decisions.py list --status proposed`) → `context`: it needs a person to approve or reject it.
7. Nothing known → "no next step from the project state: describe the job to `brief`".

A skill in `brief.skip` is never printed as a step. When a task of a wave is a skipped skill, `next` moves to the following task and notes "skipped: <reason>" on a line.

**App.** Line 3 and the evidence check use the app of the open wave (`waves.json` `app`), else `--app`, else the only app in `kit.config.json`. Several apps and none named → `next` prints "pass --app" instead of guessing.

**Evidence.** A task marked `done` is not trusted blindly where the kit can check it:
- The check applies only to the **first open wave**. A wave whose demo is `approved` or `not_needed` is closed: a later change to the app never reopens it.
- In the open wave, `validate` is `done` but `validation.py status` says stale or none → the line "`validate`: report is stale, run it again" goes **first**, before the next task. The task stays `done` in the file; `next` only says it must run again.
- `validate` marks its task `done` only when the report has Fail 0. "Needs a human" items do not block `done`; the skill lists them to the user as it does today. With Fail above 0 the task stays `todo`.
- Drift from `waves.py check` is printed as one line when present.
- This is the only evidence check in this version (it reads files only).

Output is plain text; `--json` prints `{"next": [{"skill", "why", "wave", "app"}], "warnings": []}` for scripts and tests.

### 3. `brief.routes` and `brief.skip` in `kit.config.json`
```json
"brief": {
  "routes": [{"skill": "mds-library", "job": "Manage the DS library", "phrases": ["update the library", "sync Figma tokens"]}],
  "skip": {"adopt": "builds a DS profile in a format this repository does not use",
           "contribute": "overwrites the repository's own registry format"}
}
```
- Default `{"routes": [], "skip": {}}`: earlier behaviour. Defaults in `kitconf.py` and `kitconf.js`.
- `routes[].skill` is the id the user or a wave task calls (a skill name of the project's plugin or `.claude/skills`); `job` and `phrases` are shown in the routing table that `brief` uses. A route cannot reuse a kit skill name.
- `skip` maps a kit skill name to the reason. Unknown names are an ERROR in `kitconf.py check`; a route without `skill` or `job` is an ERROR.
- A skipped skill is hidden from `next` and from the `brief` table. If the user's request matches it, `brief` says why it is skipped and offers the nearest route or asks.

### 4. Skills
- `brief` (`skills/brief/SKILL.md`): step 1 also runs `python3 <kit>/scripts/kitconf.py next`; the routing table is extended with `brief.routes` and filtered by `brief.skip`; an explicit request from the user wins over `next`; `next` is a hint, not a plan. State the one-line plan as today.
- `define`: after the plan is approved run `waves.py init` with the waves and tasks it holds from step 6 (passed as JSON; the plan template does not change and is not parsed, and wave ids are the heading ids "0", "1"…); on "Update a plan" the plan stays one file with a bumped version, so run `init` again (merge); if a new plan file was made, `init --from <old waves file>`. Wave tasks may name skills from `brief.routes`. When the user answers a BLOCKING question, run `unblock`. A task the user drops → `mark … skipped`.
- `sync`, `document`, `explore`, `prototype`, `validate`, `annotate`, `wireflow`, `mockup`, `handoff`, `share`: one line each, with this behaviour: **which wave?** When `brief` or `define` handed the skill a wave id, use it. Otherwise run `waves.py which <skill>`: one answer → use it and say so in one line ("recording this as wave 1"); no waves file or no answer → write nothing and never create a waves file; two answers → ask the user once which wave. At the end run `waves.py done <wave> <skill>` (after the user accepted the result for skills with a gate). `brief` passes a wave id whenever `next` named one.
- Only the user can approve the demo: `define` says to run `waves.py demo` after the user says the stakeholder approved (or says to run straight on, then `not_needed`), using the name the user gives.
- `README.md` skill table row of `brief`, `docs/authoring.md` (new script row, the one-line wave step for skills), `docs/config.md` (`brief.routes`, `brief.skip`, how to move a hand-written `CLAUDE.md` routing block, how a kit update reaches a project).

### 5. Update reaches projects
Scripts, skills and docs ship in the kit. `brief.*` is in `kit.config.json`, unset in existing projects, so nothing changes until a project adds it. A project that never ran `define` since the update has plans and no waves file; `next` line 5 tells the designer once. `CHANGELOG.md` entry and version `0.17.0` in `.claude-plugin/plugin.json` and `marketplace.json`.

### 6. Tests
- `waves.py --selftest`: init, merge keeps `done`, `demo` refuses "team" and "agent", unknown skill, drift.
- `kitconf.py --selftest`: `brief` defaults and checks; `next` for each of the seven cases in a temp folder, skipped skill, blocked wave, stale validate evidence.
- `tests/e2e.py`: a temp project through define → waves init → `next` → `done` → `next` → demo → `next`.

## What is left to the builder
Exact wording and ordering of the three output lines; how `next` finds the plan when several exist; the regular expression for plan headings (`### Wave <id>:`, ids such as `0`, `1`, `W1`); the exact English text of each `next` line and error; which of the ten skills need the line in a specific step; the release steps as in earlier versions.

## Calls made by the author (not decided by the owner)
- The file lives next to the plan and is named after it; `waves.py` lives in `scripts/`.
- `demo` requires a person's name; no new kit rule file (the script and the `define` text carry it).
- `skip` is an object with a reason, not a list, so the reason shows to the user.
- The only evidence check in this version is `validate`, and only for the open wave; a closed wave is never reopened.
- A skill run by hand, without a wave id, finds its wave with `waves.py which` and says which wave it records; it asks only when two waves match. (Worth the owner's check: it is the part the designer sees.)
- Wave ids are the plan's heading ids as strings; the plan template does not change; `define` passes JSON to `init`.
- One `app` per waves file (the plan's target app), with an optional `app` per wave.
- `doing` is not a status; wave `0` has no demo; `skipped` and demo `not_needed` are the user's decisions recorded through `define`.
- Version number `0.17.0`.
