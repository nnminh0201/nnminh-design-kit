#!/usr/bin/env python3
"""Persona walkthrough of a prototype (the persona mode of `review`): a fixed report template, its check, and its status.

  persona.py list     [--app <id>] [--json]
      The personas in force: built-in ones (filtered by review.personaSet) plus the project's own (review.personas),
      with the widths to walk them at.
  persona.py init     --app <id> --scope "<feature>" [--personas <id,id|set>]
      Write the fixed report template <paths.validation>/<app>/persona/<run>/report.md and persona.json (personas,
      scope, the app fingerprint). The template is the same every time: only the placeholders get filled.
  persona.py check    --app <id> [--run <name>]
      Is the report complete and still in the template? Prints "complete" or the problems. Exit 0 / 1.
  persona.py status   --app <id>
      fresh / stale / incomplete / none for the latest report, with the findings counts. Exit 0 only when fresh and
      complete. Stale = app files, the DS or the persona list changed since init.
  persona.py findings --app <id> [--run <name>] [--json]
      The rows of "Findings for define", for `define`.
  persona.py prompt   --app <id> [--run <name>]
      Print the two ready-to-copy prompts of section 5 (ask another agent to verify the findings; hand them to define).
  persona.py --selftest
"""
import argparse
import hashlib
import json
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[2]
sys.path.insert(0, str(KIT / "scripts"))
sys.path.insert(0, str(KIT / "skills" / "validate" / "scripts"))
from kitconf import load, t, app as app_cfg  # noqa: E402
import validation as V  # noqa: E402  (app fingerprint helpers)

FILL = "<!-- fill -->"
MARK = "<!-- persona-report v1 -->"
BUILTIN = {
    "vn-biz-staff": {"set": "vn-enterprise", "widths": [1366, 390]},
    "vn-biz-manager": {"set": "vn-enterprise", "widths": [1366, 390]},
    "vn-biz-leader": {"set": "vn-enterprise", "widths": [390, 1024]},
    "vn-gov-officer": {"set": "vn-public", "widths": [1366]},
    "vn-gov-leader": {"set": "vn-public", "widths": [390, 1024]},
}
VERDICTS = ("yes", "effort", "no")
KINDS = ("missing", "friction", "regulation", "data", "wording", "access", "device")
SEVERITIES = ("high", "medium", "low")
FOR_DEFINE = ("question", "change", "new")
SECTIONS = ("context", "tasks", "impressions", "difficulties", "wishes")
COLS = ("id", "personas", "where", "kind", "finding", "suggestion", "severity", "define")


def die(msg):
    print("ERROR: " + msg)
    sys.exit(1)


def personas(cfg):
    """[{id, name, widths, builtin}] in force, in order."""
    rv = cfg.get("review") or {}
    own = [p for p in (rv.get("personas") or []) if isinstance(p, dict) and p.get("id")]
    allp = [{"id": k, "name": t(cfg, "review.persona.%s" % k), "widths": v["widths"], "set": v["set"], "builtin": True}
            for k, v in BUILTIN.items()]
    allp += [{"id": p["id"], "name": p.get("name") or p["id"], "widths": p.get("widths") or [1280], "set": p.get("set"),
              "builtin": False} for p in own]
    pick = [x for x in (rv.get("personaSet") or []) if x]
    if not pick:
        return allp
    return [p for p in allp if p["id"] in pick or (p.get("set") and p["set"] in pick)]


def pdir(cfg, app_id):
    return Path(cfg["_root"]) / cfg["paths"]["validation"] / app_id / "persona"


def runs(cfg, app_id):
    d = pdir(cfg, app_id)
    return sorted(p for p in d.glob("2*") if (p / "persona.json").is_file()) if d.is_dir() else []


def fingerprint(cfg, app, plist):
    files = V.app_files(cfg, app)
    return {"v": 1, "appHash": V.sha("\n".join("%s %s" % kv for kv in sorted(files.items())).encode()),
            "files": files if len(files) <= V.FP_MAX_LISTED else None, "fileCount": len(files), "ds": V.ds_part(cfg),
            "personas": hashlib.sha1(json.dumps(plist, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]}


def stale_reasons(cur, old):
    r = []
    if cur["appHash"] != old.get("appHash"):
        of, cf = old.get("files"), cur.get("files")
        if of is not None and cf is not None:
            ch = sorted(k for k in set(of) | set(cf) if of.get(k) != cf.get(k))
            r.append("app files changed: " + V._names(ch))
        else:
            r.append("app files changed")
    od, cd = old.get("ds") or {}, cur["ds"]
    if (od.get("version"), od.get("label"), od.get("bundle")) != (cd.get("version"), cd.get("label"), cd.get("bundle")):
        r.append("DS changed")
    if cur["personas"] != old.get("personas"):
        r.append("persona list changed (review.personas / review.personaSet)")
    return r


# ---------- the fixed template ----------
def section_titles(cfg):
    return [t(cfg, "review.persona.sec.%s" % s) for s in SECTIONS]


def render(cfg, app, scope, plist, run, report):
    app_id = app.get("id")
    L = lambda k, **kw: t(cfg, "review.persona.%s" % k, **kw)  # noqa: E731
    out = ["# " + L("title", app=app_id, scope=scope), MARK, "", "> " + L("simulated"), "",
           L("meta", run=run, date="%s-%s-%s" % (run[:4], run[4:6], run[6:8]), count=len(plist)), "",
           "## 1. " + L("h.summary"), "",
           "| %s | %s | %s |" % (L("col.persona"), L("col.verdict"), L("col.note")), "|---|---|---|"]
    out += ["| `%s` · %s | %s | %s |" % (p["id"], p["name"], FILL, FILL) for p in plist]
    out += ["", L("verdictLegend"), "", "**" + L("top") + "**", "", FILL, "", "## 2. " + L("h.personas"), ""]
    for p in plist:
        out += ["### `%s` · %s" % (p["id"], p["name"]), "", L("widths", widths=", ".join("%d px" % w for w in p["widths"])), ""]
        for s in section_titles(cfg):
            out += ["#### " + s, "", FILL, ""]
    out += ["## 3. " + L("h.findings"), "", L("findingsNote"), "",
            "| " + " | ".join(L("col.%s" % c) for c in COLS) + " |", "|" + "---|" * len(COLS), "",
            L("codes", kinds=", ".join(KINDS), sev=", ".join(SEVERITIES), define=", ".join(FOR_DEFINE)), "",
            "## 4. " + L("h.notSeen"), "", FILL, "", "## 5. " + L("h.prompts"), "", L("promptsNote"), ""]
    for title, body in prompts(cfg, app, scope, plist, report):
        out += ["**" + title + "**", "", "```text", body, "```", ""]
    return "\n".join(out)


def split_row(line):
    s = line.strip()
    if not (s.startswith("|") and s.endswith("|")):
        return None
    return [c.strip() for c in s[1:-1].split("|")]


def sections(text):
    """{'## n' title: body} for the level-2 headings."""
    parts, cur = {}, None
    for line in text.splitlines():
        m = re.match(r"^## (\d)\. ", line)
        if m:
            cur = m.group(1)
            parts[cur] = []
        elif cur:
            parts[cur].append(line)
    return {k: "\n".join(v) for k, v in parts.items()}


def parse_findings(text):
    """Rows of the findings table (section 3): every table line after the header and its separator."""
    rows, lines = [], [l for l in sections(text).get("3", "").splitlines() if split_row(l) is not None]
    for line in lines[2:]:
        cells = split_row(line)
        if any(cells):
            rows.append(dict(zip(COLS, cells + [""] * (len(COLS) - len(cells)))))
    return rows


def prompts(cfg, app, scope, plist, report):
    """The two ready-to-copy prompts of section 5: (title, text) pairs."""
    kw = {"app": app.get("id"), "path": app.get("path") or "", "scope": scope, "report": report,
          "personas": "; ".join("%s · %s" % (p["id"], p["name"]) for p in plist)}
    return [(t(cfg, "review.persona.prompt.%s.title" % k), t(cfg, "review.persona.prompt.%s" % k, **kw)) for k in ("verify", "define")]


def check_text(cfg, text, pids):
    errs = []
    if MARK not in text:
        errs.append("the template marker is missing (%s): start from persona.py init" % MARK)
    sec = sections(text)
    for n in "12345":
        if n not in sec:
            errs.append("section %s is missing" % n)
    if "```text" not in sec.get("5", ""):
        errs.append("section 5: the prompts for another agent are missing (do not delete them)")
    if FILL in text:
        errs.append("%d placeholder(s) %s still to fill" % (text.count(FILL), FILL))
    # summary: one row per persona, verdict code
    seen = {}
    for line in sec.get("1", "").splitlines():
        c = split_row(line)
        m = c and re.match(r"^`([^`]+)`", c[0])
        if m:
            seen[m.group(1)] = c[1].strip("` ").lower() if len(c) > 1 else ""
    for pid in pids:
        if pid not in seen:
            errs.append("summary: no row for persona %s" % pid)
        elif seen[pid] not in VERDICTS and FILL not in seen[pid]:
            errs.append("summary: persona %s verdict '%s' is not one of %s" % (pid, seen[pid], ", ".join(VERDICTS)))
    # one section per persona, the five sub-headings in order, each with text
    body2, titles = sec.get("2", ""), section_titles(cfg)
    for pid in pids:
        m = re.search(r"^### `%s`.*?(?=^### `|\Z)" % re.escape(pid), body2, re.M | re.S)
        if not m:
            errs.append("persona %s has no section" % pid)
            continue
        heads = re.findall(r"^#### (.+)$", m.group(0), re.M)
        if [h.strip() for h in heads] != titles:
            errs.append("persona %s: sub-headings must be exactly: %s" % (pid, " / ".join(titles)))
            continue
        chunks = re.split(r"^#### .+$", m.group(0), flags=re.M)[1:]
        for h, ch in zip(titles, chunks):
            if not ch.strip():
                errs.append("persona %s: '%s' is empty" % (pid, h))
    # findings table
    ids = []
    for r in parse_findings(text):
        rid = r["id"]
        if not re.fullmatch(r"P\d{2,}", rid):
            errs.append("findings: id '%s' must be P01, P02…" % rid)
        ids.append(rid)
        for pp in [x.strip(" `") for x in r["personas"].split(",") if x.strip()] or ["(none)"]:
            if pp not in pids:
                errs.append("findings %s: unknown persona '%s'" % (rid, pp))
        for key, allowed in (("kind", KINDS), ("severity", SEVERITIES), ("define", FOR_DEFINE)):
            if r[key].strip("` ").lower() not in allowed:
                errs.append("findings %s: %s '%s' is not one of %s" % (rid, key, r[key], ", ".join(allowed)))
        for key in ("where", "finding", "suggestion"):
            if not r[key]:
                errs.append("findings %s: %s is empty" % (rid, key))
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        errs.append("findings: duplicate ids " + ", ".join(dup))
    return errs


def counts(rows):
    c = {k: 0 for k in SEVERITIES + FOR_DEFINE}
    for r in rows:
        for k in ("severity", "define"):
            v = r[k].strip("` ").lower()
            if v in c:
                c[v] += 1
    return c


# ---------- commands ----------
def pick_run(cfg, a):
    rs = runs(cfg, a.app)
    if getattr(a, "run", None):
        rs = [r for r in rs if r.name == a.run]
    return rs[-1] if rs else None


def cmd_list(cfg, a):
    pl = personas(cfg)
    if a.json:
        print(json.dumps(pl, ensure_ascii=False, indent=1))
        return
    for p in pl:
        print("%-16s %-48s widths %s%s" % (p["id"], p["name"], ",".join(map(str, p["widths"])), "" if p["builtin"] else "  (project)"))


def cmd_init(cfg, a):
    app = app_cfg(cfg, a.app)
    pl = personas(cfg)
    if a.personas:
        want = [x.strip() for x in a.personas.split(",") if x.strip()]
        pl = [p for p in pl if p["id"] in want or p.get("set") in want]
    if not pl:
        die("no persona in force (review.personaSet / --personas)")
    run = datetime.now().strftime("%Y%m%d-%H%M%S")
    d = pdir(cfg, a.app) / run
    d.mkdir(parents=True, exist_ok=True)
    slim = [{"id": p["id"], "name": p["name"], "widths": p["widths"]} for p in pl]
    (d / "report.md").write_text(render(cfg, app, a.scope, pl, run, V.shown(cfg, d / "report.md")), encoding="utf-8")
    (d / "persona.json").write_text(json.dumps({"app": a.app, "scope": a.scope, "run": run, "personas": slim,
                                                "fingerprint": fingerprint(cfg, app, personas_key(cfg))},
                                               ensure_ascii=False, indent=1), encoding="utf-8")
    print("template written · %d personas · %s" % (len(pl), V.shown(cfg, d / "report.md")))


def personas_key(cfg):
    return [{"id": p["id"], "name": p["name"], "widths": p["widths"]} for p in personas(cfg)]


def load_run(run):
    meta = json.loads((run / "persona.json").read_text(encoding="utf-8"))
    text = (run / "report.md").read_text(encoding="utf-8") if (run / "report.md").is_file() else ""
    return meta, text


def cmd_check(cfg, a):
    run = pick_run(cfg, a)
    if not run:
        die("no persona report for %s (persona.py init --app %s --scope ...)" % (a.app, a.app))
    meta, text = load_run(run)
    errs = check_text(cfg, text, [p["id"] for p in meta["personas"]])
    if errs:
        print("incomplete · %d problem(s) · %s" % (len(errs), V.shown(cfg, run / "report.md")))
        for e in errs[: (None if a.verbose else 12)]:
            print("  - " + e)
        sys.exit(1)
    print("complete · %d findings · %s" % (len(parse_findings(text)), V.shown(cfg, run / "report.md")))


def cmd_status(cfg, a):
    app = app_cfg(cfg, a.app)
    run = pick_run(cfg, a)
    if not run:
        print("none · no persona report for %s yet (review, persona mode)" % a.app)
        sys.exit(1)
    meta, text = load_run(run)
    reasons = stale_reasons(fingerprint(cfg, app, personas_key(cfg)), meta.get("fingerprint") or {})
    errs = check_text(cfg, text, [p["id"] for p in meta["personas"]])
    c = counts(parse_findings(text))
    state = "stale" if reasons else "incomplete" if errs else "fresh"
    print("%s · run %s · scope %s · findings high %d, medium %d, low %d · for define: question %d, change %d, new %d%s" % (
        state, run.name, meta.get("scope"), c["high"], c["medium"], c["low"], c["question"], c["change"], c["new"],
        " · " + "; ".join(reasons) if reasons else " · %d problem(s): persona.py check" % len(errs) if errs else ""))
    sys.exit(0 if state == "fresh" else 1)


def cmd_prompt(cfg, a):
    run = pick_run(cfg, a)
    if not run:
        die("no persona report for %s" % a.app)
    meta, _ = load_run(run)
    for title, body in prompts(cfg, app_cfg(cfg, a.app), meta.get("scope"), meta["personas"], V.shown(cfg, run / "report.md")):
        print("## " + title + "\n\n```text\n" + body + "\n```\n")


def cmd_findings(cfg, a):
    run = pick_run(cfg, a)
    if not run:
        die("no persona report for %s" % a.app)
    meta, text = load_run(run)
    rows = parse_findings(text)
    if a.json:
        print(json.dumps({"run": run.name, "scope": meta.get("scope"), "report": V.shown(cfg, run / "report.md"),
                          "findings": rows}, ensure_ascii=False, indent=1))
        return
    for r in rows:
        print("%s [%s/%s] %s · %s · %s" % (r["id"], r["severity"], r["define"], r["personas"], r["where"], r["finding"]))
    print("%d findings · %s" % (len(rows), V.shown(cfg, run / "report.md")))


# ---------- selftest ----------
def selftest():
    for lang in ("en", "vi"):
        cfg = {"language": lang, "review": {}}
        pl = personas(cfg)
        assert [p["id"] for p in pl] == list(BUILTIN), pl
        assert all("review.persona." not in p["name"] for p in pl), "every built-in persona has a name in locale " + lang
        txt = render(cfg, {"id": "acme-web", "path": "apps/acme-web"}, "Scheduled tasks", pl, "20260101-000000", "docs/validation/acme-web/persona/20260101-000000/report.md")
        assert txt.count("```text") == 2 and "docs/validation/acme-web/persona/20260101-000000/report.md" in txt.split("## 5.")[1] and "apps/acme-web" in txt.split("## 5.")[1], "prompts in section 5"
        ids = [p["id"] for p in pl]
        errs = check_text(cfg, txt, ids)
        assert any("placeholder" in e for e in errs), errs
        # fill it
        filled = txt.replace("| %s | %s |" % (FILL, FILL), "| effort | slow entry |").replace(FILL, "Text.")
        hdr = "|" + "---|" * len(COLS)
        filled = filled.replace(hdr + "\n", hdr + "\n| P01 | vn-biz-staff, vn-gov-officer | S02 | data | Date is mm/dd. | Use dd/mm/yyyy. | high | question |\n"
                                "| P02 | vn-gov-leader | S05 | access | No delegation. | Ask BA. | medium | new |\n")
        assert check_text(cfg, filled, ids) == [], check_text(cfg, filled, ids)
        rows = parse_findings(filled)
        assert [r["id"] for r in rows] == ["P01", "P02"] and counts(rows)["high"] == 1 and counts(rows)["new"] == 1, rows
        bad = filled.replace("| high | question |", "| urgent | ask |").replace("vn-gov-leader | S05", "ceo | S05")
        e = check_text(cfg, bad, ids)
        assert any("severity 'urgent'" in x for x in e) and any("define 'ask'" in x for x in e) and any("unknown persona 'ceo'" in x for x in e), e
        moved = filled.replace("#### " + section_titles(cfg)[1], "#### Other", 1)
        assert any("sub-headings" in x for x in check_text(cfg, moved, ids)), "renamed sub-heading is caught"
        assert any("template marker" in x for x in check_text(cfg, filled.replace(MARK, ""), ids))
        assert any("no section" in x for x in check_text(cfg, filled, ids + ["x-new"]))
        assert any("section 5" in x for x in check_text(cfg, filled.split("## 5.")[0], ids)), "deleted prompts are caught"
    # personaSet by set name and by id; project personas
    cfg = {"language": "en", "review": {"personaSet": ["vn-public", "own"], "personas": [{"id": "own", "name": "Clinic nurse"}]}}
    assert [p["id"] for p in personas(cfg)] == ["vn-gov-officer", "vn-gov-leader", "own"], personas(cfg)
    cfg = {"language": "en", "review": {"personas": [{"id": "own"}]}}
    assert [p["id"] for p in personas(cfg)][-1] == "own" and len(personas(cfg)) == 6
    # stale reasons
    old = {"appHash": "a", "files": {"x": "1"}, "ds": {"version": "1"}, "personas": "p"}
    assert stale_reasons(dict(old, ds={"version": "1"}), old) == []
    r = stale_reasons({"appHash": "b", "files": {"x": "2"}, "fileCount": 1, "ds": {"version": "2"}, "personas": "q"}, old)
    assert len(r) == 3 and "x" in r[0], r
    print("selftest OK")


def main():
    if "--selftest" in sys.argv:
        selftest()
        return
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", help="project folder (default: the current folder)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list", help="personas in force")
    p.add_argument("--app")
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("init", help="write the fixed report template")
    p.add_argument("--app", required=True)
    p.add_argument("--scope", required=True, help="feature or flows walked (the scope of the next handoff)")
    p.add_argument("--personas", help="comma list of persona ids or set names (default: all in force)")
    for name, hlp in (("check", "is the report complete and in the template?"), ("status", "fresh / stale / incomplete / none"),
                      ("findings", "rows of Findings for define"), ("prompt", "print the prompts for another agent")):
        p = sub.add_parser(name, help=hlp)
        p.add_argument("--app", required=True)
        p.add_argument("--run")
        p.add_argument("--json", action="store_true")
        p.add_argument("--verbose", action="store_true")
    a = ap.parse_args()
    cfg = load(a.project, app=getattr(a, "app", None)) if a.project else load(app=getattr(a, "app", None))
    {"list": cmd_list, "init": cmd_init, "check": cmd_check, "status": cmd_status, "findings": cmd_findings, "prompt": cmd_prompt}[a.cmd](cfg, a)


if __name__ == "__main__":
    main()
