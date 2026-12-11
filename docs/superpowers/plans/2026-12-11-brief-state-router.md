# Next-step router Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a per-plan wave status file (`waves.py`), a `kitconf.py next` command that prints the next step from project state, and `brief.routes` / `brief.skip` config, so `brief` routes by state and knows each project's own skills.

**Architecture:** `scripts/waves.py` owns the status file and is the only writer. `scripts/nextstep.py` reads config, wave status and a few evidence probes (read-only) and prints at most three lines; `kitconf.py next` delegates to it. Skills record their task with one short section; `brief` runs `next` first.

**Tech Stack:** Python 3.9+ standard library; the repo's own `--selftest` convention and `tests/e2e.py`; Markdown skills.

**Spec:** `docs/superpowers/specs/2026-12-11-brief-state-router-design.md`

## Global Constraints
- Python 3.9+ standard library only. No `X | None` in runtime annotations, no `match`.
- Every message, error and help text is English. Exit code 1 with a line that starts with `ERROR:` on failure. `--help` lists every command.
- `next` prints three lines or fewer by default. It reads files only: no browser, no network, no writes, no commit.
- New config keys: defaults in both `scripts/kitconf.py` and `scripts/kitconf.js` that keep the earlier behaviour, a row in `docs/config.md`, a check in `kitconf.py check`.
- Examples use the placeholder DS `acme` and app `acme-web`. No company or person names.
- Skill text: one short section per skill, no copied rule text, no model names.
- Wave ids are strings (`"0"`, `"1"`). Task status: `todo`, `done`, `blocked`, `skipped`. Demo status: `pending`, `approved`, `not_needed`. Names refused for `--by`: `team`, `agent`, `claude` (case-insensitive).
- Commit messages end with the two attribution lines required by this session's instructions. Work on branch `feat/brief-next-step-router`.

## Review Focus
- A hand-edited or corrupt `*.waves.json` (bad JSON, unknown status, wrong version): `waves.py` prints `ERROR:` and exits 1; `next` prints a warning and falls through to its other signals. Pinned in Tasks 1 and 4.
- A waves file whose plan file was renamed or deleted: `waves.py check` warns; `next` still works. Tasks 2 and 4.
- `brief.skip` hides every remaining task of the open wave: `next` moves on to the demo or the next wave and notes the skip; it never prints nothing. Task 4.
- Several apps in `kit.config.json`, none named: `next` prints "pass --app" and does not guess. Task 4.
- `brief` keys of the wrong shape (`routes` not a list, `skip` a list): `kitconf.py check` reports ERROR; nothing crashes. Task 3.

---

### Task 1: `waves.py` storage and write commands

**Files:**
- Create: `scripts/waves.py`
- Test: the `--selftest` of `scripts/waves.py`

**Interfaces:**
- Produces (later tasks import these):
  - `waves_path(plan: str) -> Path`: `<plan folder>/<plan stem>.waves.json`.
  - `load_file(path: Path) -> dict`; raises `ValueError` on bad JSON, `version != 1` or an unknown status.
  - `save_file(path: Path, data: dict) -> None`.
  - `init_waves(plan: str, app: str, waves: list, existing: dict = None, older: dict = None) -> dict`. `waves` items are `{"id", "name", "tasks": [skill, ...], "blocked_by": [qid, ...]}`.
  - `is_closed(wave: dict) -> bool` (demo `approved` or `not_needed`, and every task `done` or `skipped`); `open_wave(data: dict) -> dict` or `None` (first wave that is not dropped and not closed).
  - `mark(data, wave_id: str, skill: str, status: str, note: str = None, today: str = None) -> None`.
  - `set_demo(data, wave_id: str, status: str, by: str, today: str = None) -> None`; raises `ValueError` for a refused or empty name.
  - `unblock(data, wave_id: str, qid: str) -> None`.
- CLI: `waves.py init|mark|done|unblock|demo|show`, as in the spec section 1 (`which` and `check` come in Task 2).

- [ ] **Step 1: Write the failing selftest** in `selftest()` of `scripts/waves.py` (create the file with only `selftest()` and `main()` stubs). Assertions, with the spec's values:
  - `init_waves("docs/plans/acme-web-tasks-2026-12-11.md", "acme-web", [{"id":"0","name":"Prep","tasks":["sync"]},{"id":"1","name":"Create","tasks":["prototype","validate"],"blocked_by":["Q3"]}])` gives wave `"0"` demo `not_needed` and wave `"1"` demo `pending`, all tasks `todo`, wave 1 `blocked_by == ["Q3"]`.
  - `waves_path("docs/plans/a-b-2026-12-11.md") == Path("docs/plans/a-b-2026-12-11.waves.json")`.
  - Merge: after `mark(d,"1","prototype","done")`, `init_waves(..., existing=d)` with an extra wave `"2"` keeps that `done`, adds wave 2, and a wave missing from the new list gets `"dropped": True`.
  - `older=` carries statuses of ids and skills present in both.
  - `set_demo(d,"1","approved","Lan Pham")` stores `by` and `date`; `set_demo(d,"1","approved","team")`, `"Agent"`, `"CLAUDE"` and `""` each raise `ValueError`.
  - `open_wave` returns wave `"0"` first, then `"1"` after wave 0 tasks are `done`; returns `None` when every wave is closed.
  - `unblock(d,"1","Q3")` empties `blocked_by`; an unknown id raises `ValueError`.
  - `load_file` raises `ValueError` for `{"version": 2}`, for invalid JSON, and for a task with status `"doing"`.
- [ ] **Step 2: Run** `python3 scripts/waves.py --selftest`. Expected: FAIL (`init_waves` not defined).
- [ ] **Step 3: Implement the Interfaces above** plus the argparse CLI. `init` reads `--waves` as a JSON string, writes with `save_file`, and takes `--from <waves file>` for `older`. `mark`, `done`, `unblock`, `demo` resolve the file from `--plan <file>`; without it, use `find_waves(cfg, None)`: the only `*.waves.json` in `paths.plans` that has an open wave, else exit 1 with `ERROR: pass --plan (found N open waves files)`. `show` prints one line per wave (`<id> <name>: <done>/<total> tasks, demo <status>[, blocked by Q3]`) and `--json` prints the file. Wrap `ValueError` from `load_file` and the setters in `ERROR:` plus exit 1. Never print a traceback for bad input.
- [ ] **Step 4: Run** `python3 scripts/waves.py --selftest`. Expected: `waves.py selftest OK`. Also run `python3 scripts/waves.py --help` and check it lists the six commands.
- [ ] **Step 5: Commit** `git add scripts/waves.py && git commit -m "Add waves.py: wave status file and write commands"` (plus the attribution lines).

### Task 2: `waves.py which` and `check`

**Files:**
- Modify: `scripts/waves.py`
- Test: `--selftest` of `scripts/waves.py`

**Interfaces:**
- Consumes: Task 1 (`load_file`, `open_wave`, `is_closed`, `waves_path`).
- Produces:
  - `which(data: dict, skill: str, app: str = None) -> list`: ids of candidate waves. Candidates are waves that are not dropped, not closed, have empty `blocked_by`, belong to `app` (the wave's `app`, else the file's; no filter when `app` is `None`) and hold a `todo` task of `skill`. If the first open wave is a candidate, return `[its id]`. Otherwise return all candidates in plan order.
  - `check_file(data: dict, plan_text, known_skills: set) -> list`: WARN strings. `plan_text` is `None` when the plan file is missing. Reports: plan file missing; wave ids in the plan headings (`^### Wave (\S+?):` per line) and not in the file; wave ids in the file (not dropped) and not in the plan; each task skill not in `known_skills`.
- CLI: `which <skill> [--app <id>] [--plan <file>]`: one id per line, exit 0 when exactly one id; exit 1 with the ids on one comma-separated line when several; exit 1 and no output when none. `check [--plan <file>]`: WARN lines, exit 0; `ERROR:` and exit 1 only for an unreadable or invalid file. `known_skills` = `kitconf.SKILLS` plus the `skill` of each `brief.routes` entry.

- [ ] **Step 1: Write the failing selftest cases:**
  - File with waves `"1"` (prototype `done`, validate `todo`) and `"2"` (prototype `todo`, validate `todo`): `which(d,"validate") == ["1"]`; `which(d,"prototype") == ["2"]` (only one candidate); with wave 1 blocked by `Q3`, `which(d,"validate") == ["2"]`.
  - Waves `"1"` and `"2"` both with a `todo` `annotate` and wave 1 closed: `which(d,"annotate") == ["2"]`; with wave 1 open and its annotate `done`, `which(d,"annotate") == ["2"]`; with two later waves `"2"`, `"3"` and none in the first open wave, returns `["2","3"]`.
  - `which(d,"share") == []` when no wave has it.
  - `check_file` with plan text `"### Wave 0: Prep\n### Wave 1: A\n### Wave 4: Z\n"` and a file with ids `0`, `1`, `2` returns warnings naming `4` (in plan, not in file) and `2` (in file, not in plan); a task skill `"nope"` is named; `plan_text=None` returns the "plan file missing" warning only plus skill checks.
- [ ] **Step 2: Run** `python3 scripts/waves.py --selftest`. Expected: FAIL (`which` not defined).
- [ ] **Step 3: Implement `which`, `check_file` and the two CLI commands** as specified above. Read the plan path from the file's `plan` field, relative to the project root (`kitconf.find_root`).
- [ ] **Step 4: Run** `python3 scripts/waves.py --selftest`. Expected: `waves.py selftest OK`.
- [ ] **Step 5: Commit** `git commit -am "waves.py: which and check"` (plus attribution).

### Task 3: `brief.routes` and `brief.skip` in config

**Files:**
- Modify: `scripts/kitconf.py` (DEFAULTS near line 61, `check` near line 825, `selftest`, header docstring), `scripts/kitconf.js` (defaults near line 25), `docs/config.md` (rows next to the `skills.<skill>` row)
- Test: `kitconf.py --selftest`

**Interfaces:**
- Produces: `DEFAULTS["brief"] = {"routes": [], "skip": {}}` in both languages; `brief_routes(cfg: dict) -> list` and `brief_skip(cfg: dict) -> dict` in `kitconf.py` (return the merged values).
- `check(cfg)` ERROR messages: `brief.routes must be a list`; `brief.routes[<i>] needs skill and job (strings)`; `brief.routes[<i>].skill "<x>" is a kit skill name: use a different id`; `brief.routes[<i>].phrases must be a list of strings`; `brief.skip must be an object {skill: reason}`; `brief.skip.<name>: unknown skill (skills: …)`; `brief.skip.<name> needs a reason (non-empty string)`.

- [ ] **Step 1: Write the failing selftest cases** in `kitconf.py selftest()` beside the existing `skills` checks (near line 925): a config with `brief: {"routes": [{"skill":"acme-lib","job":"Manage the library","phrases":["update the library"]}], "skip": {"adopt":"no preset DS here"}}` gives no brief errors; each of these gives an ERROR containing the quoted text: `routes` as a string (`must be a list`), a route without `job` (`needs skill and job`), a route with `skill: "define"` (`is a kit skill name`), `skip` as a list (`must be an object`), `skip: {"nope":"x"}` (`unknown skill`), `skip: {"adopt":""}` (`needs a reason`). With no `brief` key, `brief_routes(cfg) == []` and `brief_skip(cfg) == {}`.
- [ ] **Step 2: Run** `python3 scripts/kitconf.py --selftest`. Expected: FAIL.
- [ ] **Step 3: Implement** the defaults (py and js), the two helpers and the `check` branch with the messages above. Add two rows to `docs/config.md` (`brief.routes`, `brief.skip`: shape, default, read by `brief` and `kitconf.py next`) and one paragraph under them: how to move a hand-written routing block of a project `CLAUDE.md` into these keys, and that a kit update reaches skills and scripts but never edits `kit.config.json` or `CLAUDE.md`.
- [ ] **Step 4: Run** `python3 scripts/kitconf.py --selftest` and `node -e "require('./scripts/kitconf.js')"`. Expected: selftest OK; node loads without error.
- [ ] **Step 5: Commit** `git commit -am "kitconf: brief.routes and brief.skip"` (plus attribution).

### Task 4: `nextstep.py` and `kitconf.py next`

**Files:**
- Create: `scripts/nextstep.py`
- Modify: `scripts/kitconf.py` (main dispatch before the `load()` call near line 1142; header docstring)
- Test: the `--selftest` of `scripts/nextstep.py`

**Interfaces:**
- Consumes: Tasks 1 to 3 (`waves.load_file`, `waves.open_wave`, `waves.check_file`, `kitconf.check`, `kitconf.brief_skip`, `kitconf.brief_routes`).
- Produces:
  - `default_probes() -> dict` with callables `validation(cfg, app_id) -> str` (`"fresh"`, `"stale"`, `"none"`; runs `skills/validate/scripts/validation.py status --app <id>` as a subprocess and returns the first word of its output, `"none"` on any failure), `ds_behind(cfg, app_id) -> bool` (uses `sync_ds.found_version` and `sync_ds.vtuple`; `False` when the version is not found), `proposed(cfg, app_id) -> list` (ids from `decisions.load_all` with status `proposed` whose `scope` is empty or lists `app_id`).
  - `next_steps(cfg: dict, app_id: str = None, probes: dict = None) -> dict` returning `{"next": [{"skill", "why", "wave", "app"}], "warnings": [str]}`; `next` holds at most three entries.
  - `format_text(result: dict) -> list` (at most three strings, `"<skill>: <why>"`); `main(argv: list) -> int` (`--app <id>`, `--json`; loads config with `load(require=False)`; no config prints `kickoff: no kit.config.json here` and returns 0).
- Decision order is the spec's section 2, steps 1 to 7. Wave step details: use the open wave's `app`, else the file's, else `app_id`, else the only app of the config, else the single entry `{"skill": "", "why": "pass --app <id>: several apps and none named"}`. Entries for skills in `brief.skip` are never emitted; the skipped task is noted as a `why` suffix `(skipped: <reason>)` on the next entry. A task skill that is a `brief.routes` id is emitted as is.

- [ ] **Step 1: Write the failing selftest** (temp project folder with `kit.config.json`, a DS profile `ds/acme/ds.json`, `docs/plans/acme-web-tasks-2026-12-11.md` and a waves file built with `waves.init_waves`; pass fake `probes`). One case per line:
  - no `kit.config.json` → first entry skill `kickoff`.
  - config with `ds` missing → `adopt`; same config with `brief.skip = {"adopt": "r"}` → no `adopt` entry.
  - `probes["ds_behind"]` true → `sync`.
  - waves file, wave 1 tasks `prototype` `done`, `validate` `todo` → first entry `validate` with `wave == "1"`.
  - wave 1 `validate` `done` and `probes["validation"]` returns `"stale"` → first entry `validate` with `why` containing `stale`; same with a closed wave 1 (demo `approved`, tasks done) and an open wave 2 → no stale entry.
  - wave 1 tasks all done, demo `pending` → first entry `why` contains `demo`; after `set_demo(...,"approved","Lan Pham")` → the first task of wave 2.
  - wave 1 `blocked_by == ["Q3"]` → entry `why` contains `Q3` and no task skill.
  - `brief.skip` covering every remaining task of wave 1 → entry about the demo, `why` contains `skipped`.
  - plan file, no waves file → `why` contains `waves.py init`.
  - `probes["proposed"]` returns `["D-004"]` and no waves → first entry `context`.
  - nothing applicable → one entry whose `why` contains `describe the job to brief`.
  - two apps, no `--app`, with a waves file that has no `app` → `why` contains `pass --app`.
  - corrupt waves file (invalid JSON) → `warnings` has one line naming the file, and the result still has the other signals (for example `proposed`).
  - `format_text` returns at most three strings even when four signals apply.
- [ ] **Step 2: Run** `python3 scripts/nextstep.py --selftest`. Expected: FAIL (file does not define the functions).
- [ ] **Step 3: Implement `nextstep.py`** as specified. Import `waves`, `kitconf` from `scripts/` and `sync_ds` and `decisions` by inserting their folders into `sys.path`. Add the `next` branch to `kitconf.py main` before `c = load(...)`: `if len(sys.argv) > 1 and sys.argv[1] == "next": import nextstep; sys.exit(nextstep.main(sys.argv[2:]))`; add the command to the docstring.
- [ ] **Step 4: Run** `python3 scripts/nextstep.py --selftest`. Expected: `nextstep.py selftest OK`. Then in a scratch folder with no config run `python3 scripts/kitconf.py next`. Expected: a `kickoff:` line, exit 0.
- [ ] **Step 5: Commit** `git add scripts && git commit -m "Add kitconf.py next: next step from project state"` (plus attribution).

### Task 5: Skills, `brief` and docs

**Files:**
- Modify: `skills/brief/SKILL.md`, `skills/define/SKILL.md`, and these ten: `skills/{sync,document,explore,prototype,validate,annotate,wireflow,mockup,handoff,share}/SKILL.md`; `docs/authoring.md`; `README.md` (the `brief` row)
- Test: a grep check added to `tests/e2e.py` in Task 6

**Interfaces:**
- Consumes: the CLI of Tasks 1 to 4.
- Produces: the exact section appended at the end of each of the ten skills (replace `<skill>` with the folder name):

```
## Record the wave
Handed a wave id (by `brief` or `define`), or when `python3 <kit>/scripts/waves.py which <skill>` prints one wave id: say in one line which wave you record, and when the work is done and the user accepted it run `python3 <kit>/scripts/waves.py done <wave> <skill>`. Several ids printed: ask the user once which wave. No waves file or no answer: write nothing and never create a waves file.
```
For `validate` add the sentence: `Mark done only when the report has Fail 0; "Needs a human" items are listed to the user and do not block it.`

- [ ] **Step 1: Append the section** to the ten skills.
- [ ] **Step 2: Edit `brief`:** step 1 also runs `python3 <kit>/scripts/kitconf.py next` (add: "its lines are a hint; the user's request wins"); the routing table is extended with `brief.routes` (`kitconf.brief_routes`) and filtered by `brief.skip`; a request that matches a skipped skill gets the reason and the nearest route; when `next` named a wave, pass its id to the skill. Keep the file under 75 lines.
- [ ] **Step 3: Edit `define`:** after the plan is approved (end of step 6) run `waves.py init --plan <plan> --app <app> --waves '<json>'` with its waves; on "Update a plan" run `init` again (merge; `--from <old waves file>` when the plan file is new); on a user answer to a BLOCKING question run `unblock`; a task the user drops: `mark … skipped`; "Only the user can approve a demo: run `waves.py demo <wave> approved --by "<name>"` after the user says the stakeholder approved, with the name the user gives; `not_needed` when the user says to run straight on".
- [ ] **Step 4: Edit `docs/authoring.md`:** a "Wave status" paragraph (file, writer, who may write which status, the section every wave-aware skill carries) and a mention in the skills table row of `brief`. `README.md`: one sentence in the `brief` row ("reads the project state and the project's own skills").
- [ ] **Step 5: Verify:** `grep -L "waves.py done" skills/{sync,document,explore,prototype,validate,annotate,wireflow,mockup,handoff,share}/SKILL.md` prints nothing; `grep -c "waves.py init" skills/define/SKILL.md` is at least 1; `grep -c "kitconf.py next" skills/brief/SKILL.md` is at least 1.
- [ ] **Step 6: Commit** `git commit -am "Skills: brief reads project state, wave-aware skills record their task"` (plus attribution).

### Task 6: Tests, changelog, version

**Files:**
- Modify: `tests/e2e.py` (SELFTESTS and `--help` lists near lines 33 and 112; a new stage after the skills-hint stage near line 148), `CHANGELOG.md`, `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`
- Test: `python3 tests/e2e.py --no-browser`

**Interfaces:** Consumes everything above. Produces the release entry `0.17.0`.

- [ ] **Step 1: Add** `[PY, KIT / "scripts/waves.py", "--selftest"]` and `[PY, KIT / "scripts/nextstep.py", "--selftest"]` to `SELFTESTS`, and `[PY, KIT / "scripts/waves.py", "--help"]` to the `--help` list.
- [ ] **Step 2: Add the e2e stage** in the fixture project `d` (after `kitconf.py skills`): write a plan file `docs/plans/acme-web-tasks-2026-12-11.md` with `### Wave 0: Prep` and `### Wave 1: Create`; `waves.py init` with wave 0 (`sync`) and wave 1 (`prototype`, `validate`); `kitconf.py next --json` first entry is `sync`; `waves.py done 0 sync` then `next` is `prototype` for wave 1; `waves.py which prototype` prints `1`; `waves.py done 1 prototype`, `done 1 validate`, then `next` mentions `demo`; `waves.py demo 1 approved --by team` exits 1; `--by "Lan Pham"` exits 0; `next` no longer mentions wave 1; `waves.py check` prints no WARN; add `"brief": {"skip": {"sync": "test"}}` to the config and check `next` skips `sync` with `skipped`. Add the grep checks of Task 5 step 5 as `check(...)` calls.
- [ ] **Step 3: Run** `python3 tests/e2e.py --no-browser`. Expected: ends with the stage table and exit 0 (browser stages may be skipped by the flag).
- [ ] **Step 4: Write `CHANGELOG.md` entry `0.17.0 · 2026-12-11`** in the format of earlier entries: a short opening paragraph on the problem, then Added (`waves.py`, `kitconf.py next`, `brief.routes`, `brief.skip`), Skills, Not done on purpose (no auto-run, no default model hints, no other evidence checks), Upgrade (existing projects: no change until they add `brief.*`; `define` creates the waves file; `next` tells once when a plan has none), Tests. Set the version to `0.17.0` in `plugin.json` and both places in `marketplace.json`.
- [ ] **Step 5: Run** `python3 scripts/rules.py conflicts` and `python3 tests/e2e.py --no-browser` again. Expected: no conflicts; exit 0.
- [ ] **Step 6: Commit** `git commit -am "0.17.0: next-step router"` (plus attribution). Do not push or open a PR without the user's word.

---

## Self-review notes
- **Spec coverage:** section 1 → Tasks 1, 2; section 2 → Task 4; section 3 → Task 3; section 4 → Task 5; sections 5 and 6 → Tasks 3, 5, 6. Non-goals untouched (no skill runs another; `mds-prototype` not edited).
- **Refinement of the spec:** `which` returns the first open wave when it is a candidate, else all candidates; the spec said "first todo task in the first open wave, tie asks", which this makes exact.
- **Type consistency:** wave ids are strings throughout; `which` returns `list`; `next_steps` entries use the keys `skill`, `why`, `wave`, `app`.
