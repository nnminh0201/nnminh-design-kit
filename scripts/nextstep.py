#!/usr/bin/env python3
"""Next step of the project, from signals that exist: config, DS version, wave status, evidence, proposed decisions.

  python3 scripts/kitconf.py next [--app <id>] [--json]

Prints at most three lines, "<skill>: <why>". It only suggests: it never runs a skill, writes a file, opens a browser or
uses the network. Entries that are not skills use these names: `config` (fix kit.config.json), `demo` (ask the stakeholder),
`waves` (a plan has no waves file). A kit skill in brief.skip is never printed; the skipped task is noted on the next line.
Order: config errors, no DS (adopt), app behind the DS (sync), open wave (blocked, stale validate, next task, demo),
plan without a waves file, proposed decisions, nothing known (brief).
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parent
sys.path.insert(0, str(HERE))
import kitconf  # noqa: E402
import waves  # noqa: E402

MAX_LINES = 3


def _validation(cfg, app_id):
    """"fresh", "stale" or "none": the first word of `validation.py status` (read-only)."""
    try:
        r = subprocess.run([sys.executable, str(KIT / "skills/validate/scripts/validation.py"), "status", "--app", app_id],
                           capture_output=True, text=True, timeout=60, cwd=cfg["_root"])
    except (OSError, subprocess.SubprocessError):
        return "none"
    word = (r.stdout.split() or [""])[0]
    return word if word in ("fresh", "stale", "none") else "none"


def _ds_behind(cfg, app_id):
    """True when the app's DS version label is older than the profile's version (False when it cannot be found)."""
    try:
        sys.path.insert(0, str(KIT / "skills/sync/scripts"))
        import sync_ds
        app = next(a for a in cfg["apps"] if a["id"] == app_id)
        c = kitconf.for_app(cfg, app_id)
        v = sync_ds.found_version(c, app)
        return bool(v) and sync_ds.vtuple(v) < sync_ds.vtuple(c["_ds"]["version"])
    except (Exception, SystemExit):
        return False


def _proposed(cfg, app_id):
    """Ids of decisions with status proposed whose scope is empty or lists the app."""
    try:
        sys.path.insert(0, str(KIT / "skills/context/scripts"))
        import decisions
        recs, _ = decisions.load_all(cfg)
    except (Exception, SystemExit):
        return []
    out = []
    for r in recs:
        scope = [x.strip() for x in (r.get("scope") or "").split(",") if x.strip()]
        if r.get("status") == "proposed" and (not scope or not app_id or app_id in scope):
            out.append(r["id"])
    return out


def default_probes():
    return {"validation": _validation, "ds_behind": _ds_behind, "proposed": _proposed}


def _wave_files(cfg):
    return sorted((Path(cfg["_root"]) / cfg["paths"]["plans"]).glob("*.waves.json"))


def next_steps(cfg, app_id=None, probes=None):
    """{"next": [{"skill", "why", "wave", "app"}], "warnings": [str]}: the signals that apply, in order, at most three entries."""
    if cfg is None:
        return {"next": [{"skill": "kickoff", "why": "no kit.config.json here", "wave": None, "app": None}], "warnings": []}
    pr = dict(default_probes(), **(probes or {}))
    skip = kitconf.brief_skip(cfg)
    out, warns = [], []

    def add(skill, why, wave=None, app=None):
        if skill in skip:
            return False
        out.append({"skill": skill, "why": why, "wave": wave, "app": app})
        return True

    errs = [e for e in kitconf.check(cfg) if not e.startswith(("ds is missing", "ds.json not found"))]
    if errs:
        add("config", "kit.config.json has %d error(s): run kitconf.py check" % len(errs))
    if not cfg.get("ds") or cfg.get("_ds") is None:
        add("adopt", "no DS profile yet: build one from a preset")
    for a in ([app_id] if app_id else [x["id"] for x in cfg["apps"]]):
        if cfg.get("_ds") is not None and pr["ds_behind"](cfg, a):
            add("sync", "app %s is behind the DS version of the profile" % a, app=a)
            break
    known = set(kitconf.SKILLS) | {r.get("skill") for r in kitconf.brief_routes(cfg)}
    has_waves = False
    for f in _wave_files(cfg):
        try:
            data = waves.load_file(f)
        except ValueError as e:
            warns.append(str(e))
            continue
        has_waves = True
        w = waves.open_wave(data)
        if not w:
            continue
        plan = Path(cfg["_root"]) / data["plan"]
        drift = waves.check_file(data, plan.read_text(encoding="utf-8") if plan.is_file() else None, known)
        if drift:
            warns.append("%s: %s" % (f.name, "; ".join(drift)))
        apps = [x["id"] for x in cfg["apps"]]
        wapp = w.get("app") or data.get("app") or app_id or (apps[0] if len(apps) == 1 else None)
        if app_id and wapp != app_id:
            continue
        if not wapp:
            add("waves", "pass --app <id>: several apps and the waves file names none")
            break
        if w.get("blocked_by"):
            add("define", "wave %s is blocked by %s: get the answer from PM/BA, then waves.py unblock" % (w["id"], ", ".join(w["blocked_by"])), w["id"], wapp)
            break
        if any(t["skill"] == "validate" and t["status"] == "done" for t in w["tasks"]) and pr["validation"](cfg, wapp) in ("stale", "none"):
            add("validate", "the validation report is stale or missing: run it again (wave %s)" % w["id"], w["id"], wapp)
        notes, emitted = [], False
        for t in w["tasks"]:
            if t["status"] != "todo":
                continue
            if t["skill"] in skip:
                notes.append("%s: %s" % (t["skill"], skip[t["skill"]]))
                continue
            emitted = add(t["skill"], "next task of wave %s (%s)" % (w["id"], wapp) + ("; skipped: " + "; ".join(notes) if notes else ""), w["id"], wapp)
            break
        if not emitted and w["demo"]["status"] == "pending" and all(t["status"] != "todo" or t["skill"] in skip for t in w["tasks"]):
            add("demo", "wave %s: ask the stakeholder for the demo, then waves.py demo %s approved --by \"<name>\"" % (w["id"], w["id"])
                + ("; skipped: " + "; ".join(notes) if notes else ""), w["id"], wapp)
        break
    if not has_waves:
        for md in sorted((Path(cfg["_root"]) / cfg["paths"]["plans"]).glob("*.md")):
            if "### Wave " in md.read_text(encoding="utf-8", errors="replace") and not waves.waves_path(md).is_file():
                add("waves", "plan %s has no waves file: run waves.py init (define creates it)" % md.name)
                break
    ids = pr["proposed"](cfg, app_id)
    if ids:
        add("context", "%d decision(s) proposed, waiting for a person: %s" % (len(ids), ", ".join(ids[:3])))
    if not out:
        add("brief", "no next step from the project state: describe the job to brief")
    return {"next": out[:MAX_LINES], "warnings": warns}


def format_text(result):
    """At most three lines: the entries, then one WARN line when there are warnings and room."""
    room = MAX_LINES - (1 if result["warnings"] else 0)
    lines = ["%s: %s" % (e["skill"], e["why"]) for e in result["next"][:room]]
    if result["warnings"]:
        lines.append("WARN: " + "; ".join(result["warnings"]))
    return lines[:MAX_LINES]


def selftest():
    def put(p, text):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")

    def project(extra=None, ds=True, apps=None):
        d = Path(tempfile.mkdtemp(prefix="nextstep-selftest-"))
        cfg = {"language": "en", "ds": "ds/acme", "apps": apps or [{"id": "acme-web", "path": "apps/acme-web"}]}
        if ds:
            put(d / "ds/acme/ds.json", json.dumps({"name": "acme", "version": "1.0.0"}))
        else:
            cfg.pop("ds")
        cfg.update(extra or {})
        put(d / "kit.config.json", json.dumps(cfg))
        return d

    PLAN = "docs/plans/acme-web-tasks-2026-12-11.md"
    quiet = {"validation": lambda c, a: "fresh", "ds_behind": lambda c, a: False, "proposed": lambda c, a: []}

    def waves_for(d, specs, app="acme-web"):
        put(d / PLAN, "### Wave 0: Prep\n### Wave 1: Create\n### Wave 2: Edit\n")
        data = waves.init_waves(PLAN, app, specs)
        waves.save_file(waves.waves_path(d / PLAN), data)
        return data

    def run(d, **probes):
        cfg = kitconf.load(d)
        return next_steps(cfg, probes=dict(quiet, **probes))

    def first(r):
        return r["next"][0]

    two = [{"id": "1", "name": "Create", "tasks": ["prototype", "validate"]}, {"id": "2", "name": "Edit", "tasks": ["prototype"]}]

    assert first(next_steps(None))["skill"] == "kickoff", "no config: kickoff"
    d = project({"stack": "bogus"})
    assert first(run(d))["skill"] == "config", "config errors first"
    d = project(ds=False)
    assert first(run(d))["skill"] == "adopt", "no DS: adopt"
    d = project({"brief": {"skip": {"adopt": "own DS format"}}}, ds=False)
    assert all(e["skill"] != "adopt" for e in run(d)["next"]), "a skipped skill is never printed"
    d = project()
    assert first(run(d, ds_behind=lambda c, a: True))["skill"] == "sync", "app behind the DS: sync"

    d = project()
    waves_for(d, two)
    e = first(run(d))
    assert e["skill"] == "prototype" and e["wave"] == "1" and e["app"] == "acme-web", e
    data = waves_for(d, two)
    waves.mark(data, "1", "prototype", "done")
    waves.save_file(waves.waves_path(d / PLAN), data)
    assert first(run(d))["skill"] == "validate", "the next todo task"

    waves.mark(data, "1", "validate", "done")
    waves.save_file(waves.waves_path(d / PLAN), data)
    e = first(run(d, validation=lambda c, a: "stale"))
    assert e["skill"] == "validate" and "stale" in e["why"], "done validate with a stale report goes first"
    e = first(run(d))
    assert e["skill"] == "demo" and "demo" in e["why"], "all tasks done: ask for the demo"
    waves.set_demo(data, "1", "approved", "Lan Pham")
    waves.save_file(waves.waves_path(d / PLAN), data)
    e = first(run(d, validation=lambda c, a: "stale"))
    assert e["skill"] == "prototype" and e["wave"] == "2", "approved demo: the next wave; a closed wave is not reopened"

    data = waves_for(d, two)
    data["waves"][0]["blocked_by"] = ["Q3"]
    waves.save_file(waves.waves_path(d / PLAN), data)
    e = first(run(d))
    assert "Q3" in e["why"] and e["skill"] not in ("prototype", "validate"), "a blocked wave names the question"

    d2 = project({"brief": {"skip": {"prototype": "r1", "validate": "r2"}}})
    waves_for(d2, two)
    e = first(run(d2))
    assert e["skill"] == "demo" and "skipped" in e["why"], "every remaining task skipped: the demo, with a note"

    d = project()
    put(d / PLAN, "### Wave 1: Create\n")
    assert "waves.py init" in first(run(d))["why"], "a plan without a waves file"
    d = project()
    assert first(run(d, proposed=lambda c, a: ["D-004"]))["skill"] == "context", "proposed decisions: context"
    assert "describe the job to brief" in first(run(d))["why"], "nothing known"

    d = project(apps=[{"id": "acme-web", "path": "apps/acme-web"}, {"id": "acme-mob", "path": "apps/acme-mob"}])
    waves_for(d, two, app=None)
    assert "pass --app" in first(run(d))["why"], "several apps and none named"

    d = project()
    put(waves.waves_path(d / PLAN), "{bad")
    r = run(d, proposed=lambda c, a: ["D-004"])
    assert first(r)["skill"] == "context" and len(r["warnings"]) == 1 and "waves.json" in r["warnings"][0], r

    many = {"next": [{"skill": "s%d" % i, "why": "w", "wave": None, "app": None} for i in range(4)], "warnings": ["x"]}
    assert len(format_text(many)) <= 3, "three lines or fewer"
    print("nextstep.py selftest OK")


def main(argv):
    if "--selftest" in argv:
        selftest()
        return 0
    app_id = argv[argv.index("--app") + 1] if "--app" in argv[:-1] else None
    cfg = kitconf.load(require=False)
    r = next_steps(cfg, app_id)
    print(json.dumps(r, ensure_ascii=False, indent=2) if "--json" in argv else "\n".join(format_text(r)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
