#!/usr/bin/env python3
"""Wave status file: which skill tasks of each plan wave are done, and whether the stakeholder demo is approved.

One file per plan, next to it: <paths.plans>/<plan stem>.waves.json. This script is the only writer.

  waves.py init --plan <plan.md> --app <id> --waves '<json list>' [--from <older waves file>]
        waves: [{"id": "1", "name": "...", "tasks": ["prototype", "validate"], "blocked_by": ["Q3"]}]
        An existing file is merged: known waves and tasks keep their status, new ones are added, missing waves
        are marked dropped. Wave "0" (preparation) gets demo not_needed, the others pending.
  waves.py mark <wave> <skill> done|skipped|blocked|todo [--note <text>] [--plan <file>]
  waves.py done <wave> <skill> [--plan <file>]
  waves.py unblock <wave> <question id> [--plan <file>]
  waves.py demo <wave> approved|not_needed --by "<name>" [--plan <file>]
        Only a person approves: the name is required ("team", "agent" and "claude" are refused).
  waves.py show [--plan <file>] [--json]
  waves.py which <skill> [--app <id>] [--plan <file>]     the wave this skill's task belongs to
  waves.py check [--plan <file>]                           drift from the plan, unknown skills
  waves.py --selftest

--plan may be left out when exactly one waves file in <paths.plans> has an open wave.
Never commits, pushes or sends anything.
"""
import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

TASK_STATUSES = ("todo", "done", "blocked", "skipped")
DEMO_STATUSES = ("pending", "approved", "not_needed")
REFUSED_NAMES = ("team", "agent", "claude")


def waves_path(plan):
    """<plan folder>/<plan stem>.waves.json for a plan file path."""
    p = Path(plan)
    return p.with_name(p.stem + ".waves.json")


def _bad(path, msg):
    return ValueError("%s: %s" % (path, msg))


def load_file(path):
    """The waves file as a dict. ValueError for bad JSON, a wrong version or an unknown status."""
    path = Path(path)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except OSError as e:
        raise _bad(path, "cannot read (%s)" % e.strerror)
    except ValueError as e:
        raise _bad(path, "not valid JSON (%s)" % e)
    if not isinstance(data, dict) or data.get("version") != 1 or not isinstance(data.get("waves"), list):
        raise _bad(path, 'expected {"version": 1, "waves": [...]}')
    if not isinstance(data.get("plan"), str) or not data["plan"]:
        raise _bad(path, "plan must be the path of the plan file (a string)")
    if data.get("app") is not None and not isinstance(data["app"], str):
        raise _bad(path, "app must be a string")
    for w in data["waves"]:
        if not isinstance(w, dict) or not isinstance(w.get("id"), str) or not isinstance(w.get("tasks"), list):
            raise _bad(path, "every wave needs a string id and a tasks list")
        w.setdefault("name", "")
        w.setdefault("blocked_by", [])
        if not isinstance(w["name"], str):
            raise _bad(path, "wave %s: name must be a string" % w["id"])
        if not isinstance(w["blocked_by"], list) or not all(isinstance(q, str) for q in w["blocked_by"]):
            raise _bad(path, "wave %s: blocked_by must be a list of question ids" % w["id"])
        if not isinstance(w.get("demo"), dict) or w["demo"].get("status") not in DEMO_STATUSES:
            raise _bad(path, "wave %s: demo must be an object with a status of %s" % (w["id"], ", ".join(DEMO_STATUSES)))
        for t in w["tasks"]:
            if not isinstance(t, dict) or not isinstance(t.get("skill"), str) or not t["skill"] or t.get("status") not in TASK_STATUSES:
                raise _bad(path, "wave %s: every task needs a skill (a string) and a status of %s" % (w["id"], ", ".join(TASK_STATUSES)))
    return data


def save_file(path, data):
    Path(path).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _new_wave(w):
    wid = w.get("id") if isinstance(w, dict) else None
    if not isinstance(wid, (str, int)) or isinstance(wid, bool) or str(wid) == "":
        raise ValueError("every wave needs an id")
    wid = str(wid)
    tasks, blocked = w.get("tasks") or [], w.get("blocked_by") or []
    if not isinstance(tasks, list) or not all(isinstance(x, str) and x for x in tasks):
        raise ValueError("wave %s: tasks must be a list of skill names (strings)" % wid)
    if len(set(tasks)) != len(tasks):
        raise ValueError("wave %s lists the same skill twice" % wid)
    if not isinstance(blocked, list) or not all(isinstance(x, str) and x for x in blocked):
        raise ValueError("wave %s: blocked_by must be a list of question ids (strings)" % wid)
    return {"id": wid, "name": str(w.get("name", "")), "blocked_by": list(blocked),
            "tasks": [{"skill": x, "status": "todo"} for x in tasks],
            "demo": {"status": "not_needed" if wid == "0" else "pending"}}


def init_waves(plan, app, waves, existing=None, older=None):
    """A waves dict for a plan. existing (the file now) or older (the file of an earlier plan) is merged:
    a wave and a task already known keep their status, a wave missing from `waves` is marked dropped."""
    prev = {w["id"]: w for w in ((existing or older or {}).get("waves") or [])}
    out, seen = [], set()
    for spec in waves:
        w = _new_wave(spec)
        old = prev.get(w["id"])
        if old:
            by_skill = {t["skill"]: t for t in old["tasks"]}
            w["tasks"] = [dict(by_skill.get(t["skill"], t)) for t in w["tasks"]]
            keep = [dict(t) for t in old["tasks"] if t["status"] == "done" and t["skill"] not in [x["skill"] for x in w["tasks"]]]
            w["tasks"] += keep
            kept = list(old.get("blocked_by") or [])
            w["demo"], w["blocked_by"] = dict(old["demo"]), kept + [q for q in w["blocked_by"] if q not in kept]
        out.append(w)
        seen.add(w["id"])
    for wid, old in prev.items():
        if wid not in seen:
            out.append(dict(old, dropped=True))
    return {"version": 1, "plan": plan, "app": app, "waves": out}


def is_closed(wave, skip=frozenset()):
    """The demo is approved or not needed and every task is done or skipped. A todo task of a skill in `skip`
    (brief.skip) counts as passed; a blocked task never does."""
    return wave["demo"]["status"] in ("approved", "not_needed") and all(
        t["status"] in ("done", "skipped") or (t["status"] == "todo" and t["skill"] in skip) for t in wave["tasks"])


def open_wave(data, skip=frozenset()):
    """The first wave that is not dropped and not closed, or None."""
    for w in data["waves"]:
        if not w.get("dropped") and not is_closed(w, skip):
            return w
    return None


def _wave(data, wave_id):
    for w in data["waves"]:
        if w["id"] == str(wave_id):
            return w
    raise ValueError("no wave %s in %s" % (wave_id, data.get("plan")))


def mark(data, wave_id, skill, status, note=None, today=None):
    if status not in TASK_STATUSES:
        raise ValueError("status must be one of %s (got %s)" % (", ".join(TASK_STATUSES), status))
    w = _wave(data, wave_id)
    for t in w["tasks"]:
        if t["skill"] == skill:
            t["status"] = status
            t["date"] = today or date.today().isoformat()
            if note:
                t["note"] = note
            return
    raise ValueError("wave %s has no task %s" % (wave_id, skill))


def set_demo(data, wave_id, status, by, today=None):
    """Record the stakeholder demo. Only a person decides: the name is required."""
    if status not in ("approved", "not_needed"):
        raise ValueError("demo status must be approved or not_needed (got %s)" % status)
    name = (by or "").strip()
    if not name or name.lower() in REFUSED_NAMES:
        raise ValueError('--by needs the name of the person who decided, not "%s"' % (name or ""))
    _wave(data, wave_id)["demo"] = {"status": status, "by": name, "date": today or date.today().isoformat()}


def unblock(data, wave_id, qid):
    w = _wave(data, wave_id)
    if qid not in w["blocked_by"]:
        raise ValueError("wave %s is not blocked by %s" % (wave_id, qid))
    w["blocked_by"].remove(qid)


def which(data, skill, app=None):
    """Ids of the waves a task of `skill` may belong to: not dropped, not closed, not blocked, of `app` (the wave's, else
    the file's) and holding a todo task of the skill. The first open wave wins when it is one of them."""
    cands = []
    for w in data["waves"]:
        if w.get("dropped") or is_closed(w) or w.get("blocked_by"):
            continue
        if app and (w.get("app") or data.get("app")) != app:
            continue
        if any(t["skill"] == skill and t["status"] == "todo" for t in w["tasks"]):
            cands.append(w["id"])
    first = open_wave(data)
    return [first["id"]] if first and first["id"] in cands else cands


PLAN_WAVE = re.compile(r"^### Wave (\S+?):", re.M)


def check_file(data, plan_text, known_skills):
    """WARN strings: the plan file is missing, a wave in the plan and not in the file (or the other way round), a task
    named with a skill that is neither a kit skill nor a brief.routes id. plan_text is None when the plan file is missing."""
    out = []
    ids = {w["id"] for w in data["waves"] if not w.get("dropped")}
    if plan_text is None:
        out.append("plan file %s is missing" % data.get("plan"))
    else:
        in_plan = set(PLAN_WAVE.findall(plan_text))
        out += ["wave %s is in the plan but not in the waves file (run waves.py init)" % i for i in sorted(in_plan - ids)]
        out += ["wave %s is in the waves file but not in the plan" % i for i in sorted(ids - in_plan)]
    for w in data["waves"]:
        for t in w["tasks"]:
            if t["skill"] not in known_skills:
                out.append("wave %s: task %s is neither a kit skill nor a brief.routes id" % (w["id"], t["skill"]))
    return out


def selftest():
    import tempfile
    from pathlib import Path

    def raises(fn, *a, **k):
        try:
            fn(*a, **k)
        except ValueError:
            return True
        return False

    plan = "docs/plans/acme-web-tasks-2026-12-11.md"
    spec = [{"id": "0", "name": "Prep", "tasks": ["sync"]},
            {"id": "1", "name": "Create", "tasks": ["prototype", "validate"], "blocked_by": ["Q3"]}]
    d = init_waves(plan, "acme-web", spec)
    w0, w1 = d["waves"]
    assert w0["demo"]["status"] == "not_needed" and w1["demo"]["status"] == "pending", "demo defaults"
    assert all(t["status"] == "todo" for w in d["waves"] for t in w["tasks"]), "tasks start todo"
    assert w1["blocked_by"] == ["Q3"] and w0["blocked_by"] == [], "blocked_by"
    assert d["app"] == "acme-web" and d["plan"] == plan and d["version"] == 1, "header"
    assert waves_path("docs/plans/a-b-2026-12-11.md") == Path("docs/plans/a-b-2026-12-11.waves.json"), "waves_path"

    mark(d, "1", "prototype", "done", today="2026-12-11")
    spec2 = [spec[0], spec[1], {"id": "2", "name": "Edit", "tasks": ["prototype"]}]
    m = init_waves(plan, "acme-web", spec2, existing=d)
    assert [w["id"] for w in m["waves"]] == ["0", "1", "2"], "merge adds a wave"
    assert m["waves"][1]["tasks"][0]["status"] == "done", "merge keeps done"
    m = init_waves(plan, "acme-web", [spec[0]], existing=m)
    assert m["waves"][1].get("dropped") is True, "merge drops a missing wave"
    assert m["waves"][1]["tasks"][0]["status"] == "done", "a dropped wave keeps its history"
    o = init_waves(plan, "acme-web", spec, older=d)
    assert o["waves"][1]["tasks"][0]["status"] == "done", "older carries statuses"

    d = init_waves(plan, "acme-web", spec)
    set_demo(d, "1", "approved", "Lan Pham", today="2026-12-11")
    assert d["waves"][1]["demo"] == {"status": "approved", "by": "Lan Pham", "date": "2026-12-11"}, "demo stores by and date"
    for bad in ("team", "Agent", "CLAUDE", "", "  "):
        assert raises(set_demo, d, "1", "approved", bad), "refused name %r" % bad
    assert raises(set_demo, d, "1", "pending", "Lan Pham"), "demo takes approved or not_needed"
    assert raises(mark, d, "1", "prototype", "doing"), "unknown status"
    assert raises(mark, d, "9", "prototype", "done"), "unknown wave"
    assert raises(mark, d, "1", "share", "done"), "unknown task"

    d = init_waves(plan, "acme-web", spec)
    assert open_wave(d)["id"] == "0", "open wave is wave 0 first"
    mark(d, "0", "sync", "done")
    assert open_wave(d)["id"] == "1", "wave 0 closes when its tasks are done"
    unblock(d, "1", "Q3")
    assert d["waves"][1]["blocked_by"] == [], "unblock"
    assert raises(unblock, d, "1", "Q9"), "unblock of an unknown question"
    mark(d, "1", "prototype", "done")
    mark(d, "1", "validate", "skipped")
    assert open_wave(d)["id"] == "1" and not is_closed(d["waves"][1]), "demo pending keeps the wave open"
    set_demo(d, "1", "approved", "Lan Pham")
    assert open_wave(d) is None and is_closed(d["waves"][1]), "every wave closed"

    tmp = Path(tempfile.mkdtemp(prefix="waves-selftest-"))
    f = tmp / "x.waves.json"
    save_file(f, d)
    assert load_file(f) == d, "save and load round trip"
    f.write_text("{not json", encoding="utf-8")
    assert raises(load_file, f), "invalid JSON"
    f.write_text('{"version": 2, "waves": []}', encoding="utf-8")
    assert raises(load_file, f), "wrong version"
    bad = init_waves(plan, "acme-web", spec)
    bad["waves"][0]["tasks"][0]["status"] = "doing"
    save_file(f, bad)
    assert raises(load_file, f), "unknown status in a file"
    # which: the wave a skill's task belongs to
    two = lambda a, b: init_waves(plan, "acme-web", [{"id": "1", "name": "A", "tasks": a}, {"id": "2", "name": "B", "tasks": b}])
    d = two(["prototype", "validate"], ["prototype", "validate"])
    mark(d, "1", "prototype", "done")
    assert which(d, "validate") == ["1"], "which: the first open wave wins"
    assert which(d, "prototype") == ["2"], "which: a done task is no candidate"
    d["waves"][0]["blocked_by"] = ["Q3"]
    assert which(d, "validate") == ["2"], "which: a blocked wave is no candidate"
    assert which(d, "share") == [], "which: none"
    d = two(["prototype"], ["annotate"])
    d["waves"][0]["demo"] = {"status": "approved", "by": "Lan Pham", "date": "2026-12-11"}
    mark(d, "1", "prototype", "done")
    assert which(d, "annotate") == ["2"], "which: a closed wave is skipped"
    d = init_waves(plan, "acme-web", [{"id": str(i), "name": "W", "tasks": ["prototype"] if i == 1 else ["annotate"]} for i in (1, 2, 3)])
    assert which(d, "annotate") == ["2", "3"], "which: several candidates are all returned"
    d = two(["validate"], ["validate"])
    d["waves"][0]["app"] = "other-app"
    assert which(d, "validate", app="acme-web") == ["2"], "which: filters by app"

    # check_file: drift and unknown skills
    d = init_waves(plan, "acme-web", [{"id": i, "name": "W", "tasks": ["prototype"]} for i in ("0", "1", "2")])
    text = "### Wave 0: Prep\n### Wave 1: A\n### Wave 4: Z\n"
    warns = check_file(d, text, {"prototype", "validate"})
    assert any("wave 4" in w and "plan" in w for w in warns), warns
    assert any("wave 2" in w and "waves file" in w for w in warns), warns
    assert not any("wave 0" in w or "wave 1" in w for w in warns), warns
    d["waves"][0]["tasks"].append({"skill": "nope", "status": "todo"})
    assert any("nope" in w for w in check_file(d, text, {"prototype"})), "unknown skill"
    gone = check_file(d, None, {"prototype"})
    assert any("missing" in w for w in gone) and not any("wave 4" in w for w in gone), "plan file missing"
    # review fixes: skipped tasks, blocked tasks, strict input, merge, duplicates, --app
    import os
    fails = []

    def case(name, fn):
        try:
            fn()
        except BaseException as e:   # a crash is a failed case, not the end of the selftest
            fails.append("%s (%s: %s)" % (name, type(e).__name__, e))

    def c_skip():
        d = init_waves(plan, "acme-web", [{"id": "0", "name": "P", "tasks": ["sync"]}, {"id": "1", "name": "A", "tasks": ["prototype"]}])
        assert is_closed(d["waves"][0], {"sync"}) and not is_closed(d["waves"][0]), "skip closes a wave"
        assert open_wave(d, {"sync"})["id"] == "1", "open_wave honours skip"
        d["waves"][1]["demo"] = {"status": "approved", "by": "Lan Pham", "date": "2026-12-11"}
        d["waves"][1]["tasks"][0]["status"] = "blocked"
        assert not is_closed(d["waves"][1], {"prototype"}), "a blocked task keeps the wave open"

    def c_load():
        base = lambda **k: dict({"version": 1, "plan": plan, "app": "acme-web", "waves": [{"id": "1", "name": "A", "blocked_by": [],
                                  "tasks": [{"skill": "prototype", "status": "todo"}], "demo": {"status": "pending"}}]}, **k)
        for what, data in (("no plan", {k: v for k, v in base().items() if k != "plan"}), ("plan 5", base(plan=5)),
                           ("demo x", base(waves=[dict(base()["waves"][0], demo="x")])),
                           ("blocked_by str", base(waves=[dict(base()["waves"][0], blocked_by="Q3")])),
                           ("skill dict", base(waves=[dict(base()["waves"][0], tasks=[{"skill": {"a": 1}, "status": "todo"}])]))):
            f = tmp / "bad.waves.json"
            f.write_text(json.dumps(data), encoding="utf-8")
            assert raises(load_file, f), what
        f.write_text(json.dumps({k: v for k, v in dict(base(), waves=[{k: v for k, v in base()["waves"][0].items() if k != "name"}]).items()}), encoding="utf-8")
        assert load_file(f)["waves"][0]["id"] == "1", "a missing name is allowed"

    def c_init_input():
        for what, spec_ in (("tasks str", {"id": "1", "tasks": "prototype"}), ("blocked str", {"id": "1", "tasks": [], "blocked_by": "Q3"}),
                            ("task dict", {"id": "1", "tasks": [{"skill": "prototype"}]}),
                            ("duplicate", {"id": "1", "tasks": ["prototype", "prototype"]}), ("no id", {"tasks": []})):
            assert raises(init_waves, plan, "acme-web", [spec_]), what

    def c_blocked_merge():
        d = init_waves(plan, "acme-web", [{"id": "1", "name": "A", "tasks": ["prototype"], "blocked_by": ["Q3"]}])
        m = init_waves(plan, "acme-web", [{"id": "1", "name": "A", "tasks": ["prototype"], "blocked_by": ["Q7"]}], existing=d)
        assert m["waves"][0]["blocked_by"] == ["Q3", "Q7"], m["waves"][0]["blocked_by"]
        unblock(d, "1", "Q3")
        m = init_waves(plan, "acme-web", [{"id": "1", "name": "A", "tasks": ["prototype"], "blocked_by": ["Q7"]}], existing=d)
        assert m["waves"][0]["blocked_by"] == ["Q7"], "a new blocker survives a merge"

    def c_find_app():
        proj = Path(tempfile.mkdtemp(prefix="waves-find-"))
        (proj / "docs/plans").mkdir(parents=True)
        (proj / "kit.config.json").write_text("{}", encoding="utf-8")
        for app in ("acme-web", "acme-mob"):
            save_file(proj / ("docs/plans/%s-x-2026-12-11.waves.json" % app),
                      init_waves("docs/plans/%s-x-2026-12-11.md" % app, app, [{"id": "1", "name": "A", "tasks": ["prototype"]}]))
        here = os.getcwd()
        os.chdir(proj)
        try:
            assert find_waves(None, "acme-mob").name.startswith("acme-mob"), "find_waves picks the file of the app"
            try:
                find_waves(None, None)
                raise AssertionError("two open files and no app must stop")
            except SystemExit:
                pass
        finally:
            os.chdir(here)

    for n, f in (("skip", c_skip), ("strict load_file", c_load), ("init input", c_init_input), ("blocked merge", c_blocked_merge),
                 ("find_waves --app", c_find_app)):
        case(n, f)
    assert not fails, "review cases failed: " + "; ".join(fails)
    print("waves.py selftest OK")


def die(msg):
    sys.exit("ERROR: " + msg)


def _root_cfg():
    import kitconf
    return kitconf.load(require=False)


def rel_plan(plan):
    """The plan path as stored: relative to the project root when it lies inside it."""
    cfg = _root_cfg()
    p = Path(plan)
    if cfg:
        try:
            return p.resolve().relative_to(Path(cfg["_root"]).resolve()).as_posix()
        except ValueError:
            pass
    return p.as_posix()


def find_waves(plan_arg, app=None):
    """Path of the waves file: --plan (a plan .md or a .waves.json), else the only file in paths.plans with an open wave
    (of `app` when given: the file's app or the app of one of its waves)."""
    if plan_arg:
        p = Path(plan_arg)
        return p if p.name.endswith(".waves.json") else waves_path(p)
    cfg = _root_cfg()
    if not cfg:
        die("kit.config.json not found: pass --plan")
    found = []
    for f in sorted((Path(cfg["_root"]) / cfg["paths"]["plans"]).glob("*.waves.json")):
        try:
            data = load_file(f)
        except ValueError:
            continue
        if open_wave(data) and (not app or data.get("app") == app or any(w.get("app") == app for w in data["waves"])):
            found.append(f)
    if len(found) != 1:
        die("pass --plan or --app (found %d waves files with an open wave%s)" % (len(found), " for " + app if app else ""))
    return found[0]


def _load(plan_arg, app=None):
    f = find_waves(plan_arg, app)
    try:
        return f, load_file(f)
    except ValueError as e:
        die(str(e))


def _line(w):
    done = sum(1 for t in w["tasks"] if t["status"] == "done")
    s = "%s %s: %d/%d tasks, demo %s" % (w["id"], w["name"], done, len(w["tasks"]), w["demo"]["status"])
    if w.get("blocked_by"):
        s += ", blocked by " + ", ".join(w["blocked_by"])
    return s + (" (dropped)" if w.get("dropped") else "")


def main(argv):
    if "--selftest" in argv:
        selftest()
        return 0
    ap = argparse.ArgumentParser(description="Wave status file of a plan (see the module docstring).",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    def pl(p):
        p.add_argument("--plan", help="the plan .md or its .waves.json (default: the only open one in paths.plans)")
        p.add_argument("--app", help="pick the open waves file of this app when several plans are open")
    p = sub.add_parser("init", help="create or merge the waves file of a plan")
    p.add_argument("--plan", required=True); p.add_argument("--app", required=True)
    p.add_argument("--waves", required=True, help="JSON list of {id, name, tasks, blocked_by}")
    p.add_argument("--from", dest="older", help="waves file of an earlier plan: carry its statuses over")
    p = sub.add_parser("mark", help="set the status of a task"); pl(p)
    p.add_argument("wave"); p.add_argument("skill"); p.add_argument("status", choices=TASK_STATUSES); p.add_argument("--note")
    p = sub.add_parser("done", help="mark a task done"); pl(p); p.add_argument("wave"); p.add_argument("skill")
    p = sub.add_parser("unblock", help="a question that blocked a wave was answered"); pl(p)
    p.add_argument("wave"); p.add_argument("question")
    p = sub.add_parser("demo", help="record the stakeholder demo"); pl(p)
    p.add_argument("wave"); p.add_argument("status", choices=("approved", "not_needed")); p.add_argument("--by", required=True)
    p = sub.add_parser("show", help="print the waves"); pl(p); p.add_argument("--json", action="store_true")
    p = sub.add_parser("which", help="the wave a skill's task belongs to"); pl(p)
    p.add_argument("skill")
    p = sub.add_parser("check", help="drift from the plan and unknown skills"); pl(p)
    a = ap.parse_args(argv)
    if a.cmd == "init":
        try:
            specs = json.loads(a.waves)
            if not isinstance(specs, list) or not all(isinstance(x, dict) and "id" in x for x in specs):
                raise ValueError("--waves must be a JSON list of objects with an id")
            f = waves_path(a.plan)
            existing = load_file(f) if f.is_file() else None
            older = load_file(a.older) if a.older else None
            save_file(f, init_waves(rel_plan(a.plan), a.app, specs, existing, older))
        except (ValueError, OSError) as e:
            die(str(e))
        print("%s: %d wave(s)" % (f, len(specs)))
        return 0
    f, data = _load(a.plan, a.app)
    if a.cmd == "show":
        print(json.dumps(data, indent=2, ensure_ascii=False) if a.json else "\n".join(_line(w) for w in data["waves"]))
        return 0
    if a.cmd == "which":
        ids = which(data, a.skill, a.app)
        if ids:
            print(",".join(ids))
        return 0 if len(ids) == 1 else 1
    if a.cmd == "check":
        import kitconf
        cfg = _root_cfg()
        root = Path(cfg["_root"]) if cfg else Path(".")
        pf = root / data["plan"]
        known = set(kitconf.SKILLS) | {r["skill"] for r in kitconf.brief_routes(cfg)}
        for w in check_file(data, pf.read_text(encoding="utf-8") if pf.is_file() else None, known):
            print("WARN: " + w)
        return 0
    try:
        if a.cmd == "mark":
            mark(data, a.wave, a.skill, a.status, a.note)
        elif a.cmd == "done":
            mark(data, a.wave, a.skill, "done")
        elif a.cmd == "unblock":
            unblock(data, a.wave, a.question)
        elif a.cmd == "demo":
            set_demo(data, a.wave, a.status, a.by)
    except ValueError as e:
        die(str(e))
    save_file(f, data)
    print("%s: wave %s updated" % (f, a.wave))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
