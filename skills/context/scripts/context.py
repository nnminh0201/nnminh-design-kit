#!/usr/bin/env python3
"""Product context: the files every skill reads before it plans, explores or builds.

Commands:
  context.py init       Create <paths.context>/ with product-overview.md, personas.md, ux-principles.md,
                        business-rules.md, constraints.md and decisions/index.md, in the project language.
                        Never overwrites: existing files are kept and listed.
  context.py check      Report which files are missing or still unfilled (template prompts left), and run the
                        decision log check. Exit 1 when a file is missing or a decision is invalid.
  context.py summary    Print a short digest for agents: filled files, open template prompts, decisions by status,
                        approved decisions that are not yet implemented.

Modules and PBIs (pbi.py, the two-layer context) are checked by check and counted by summary when the project has them.
DESIGN.md (design.py) is created by init, checked by check and counted by summary; a project without one gets one NOTE.

Never commits, pushes or sends anything.
"""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[2]
sys.path.insert(0, str(KIT / "scripts"))
sys.path.insert(0, str(HERE))
from kitconf import load, t  # noqa: E402
import decisions as dec  # noqa: E402
import design  # noqa: E402
import pbi  # noqa: E402

FILES = ("product-overview", "personas", "ux-principles", "business-rules", "constraints")
PROMPT = "<!-- fill:"


def die(msg):
    print("ERROR: " + msg)
    sys.exit(1)


def cdir(cfg):
    return Path(cfg["_root"]) / cfg["paths"]["context"]


def cmd_init(cfg, a):
    d = cdir(cfg)
    (d / "decisions").mkdir(parents=True, exist_ok=True)
    made, kept = [], []
    for name in FILES:
        f = d / (name + ".md")
        if f.exists():
            kept.append(f.name)
            continue
        f.write_text(t(cfg, "context.file." + name), encoding="utf-8")
        made.append(f.name)
    if not (d / "decisions" / "index.md").exists():
        dec.write_index(cfg)
        made.append("decisions/index.md")
    rel = d.relative_to(cfg["_root"])
    print("Context folder: %s" % rel)
    if made:
        print("Created: " + ", ".join(made))
    if kept:
        print("Kept (already there): " + ", ".join(kept))
    design.cmd_init(cfg, a)
    print("Next: fill each file from the user's answers and existing material; mark anything inferred as observed, with its source.")


def file_state(f):
    if not f.is_file():
        return "missing", 0
    text = f.read_text(encoding="utf-8")
    return ("unfilled" if PROMPT in text else "filled"), text.count(PROMPT)


def cmd_check(cfg, a):
    d = cdir(cfg)
    if not d.is_dir():
        die("no product context in %s (run init)" % d.relative_to(cfg["_root"]))
    errs = 0
    for name in FILES:
        state, n = file_state(d / (name + ".md"))
        if state == "missing":
            print("ERROR: %s.md missing" % name)
            errs += 1
        elif state == "unfilled":
            print("WARN: %s.md has %d prompt(s) left to fill" % (name, n))
    recs, derrs = dec.check_all(cfg)
    for e in derrs:
        print("ERROR: decision " + e)
    errs += len(derrs)
    dlines, derr = design.report(cfg)
    for ln in dlines:
        print(ln)
    errs += derr
    plines, perr = pbi.report(cfg)
    for ln in plines:
        print(ln)
    errs += perr
    print("Context OK (%d decisions)" % len(recs) if not errs else "%d error(s)" % errs)
    sys.exit(1 if errs else 0)


def cmd_summary(cfg, a):
    d = cdir(cfg)
    if not d.is_dir():
        print("No product context (%s). Skills work without it; suggest the context skill." % cfg["paths"]["context"])
        return
    print("Product context: %s" % d.relative_to(cfg["_root"]))
    for name in FILES:
        state, n = file_state(d / (name + ".md"))
        print("  %-22s %s%s" % (name + ".md", state, (" (%d prompts left)" % n) if n else ""))
    recs, derrs = dec.load_all(cfg)
    by = {}
    for r in recs:
        by.setdefault(r["status"], []).append(r)
    print("Decisions: %d%s" % (len(recs), ("  " + ", ".join("%s %d" % (s, len(by[s])) for s in dec.STATUSES if s in by)) if recs else ""))
    for r in by.get("approved", []):
        print("  approved, not built yet: %s %s [%s]" % (r["id"], r["title"], r["scope"] or "-"))
    for r in by.get("proposed", []):
        print("  waiting for a human: %s %s" % (r["id"], r["title"]))
    if derrs:
        print("  %d unreadable decision file(s); run check" % len(derrs))
    print(design.summary_line(cfg))
    mods, _ = pbi.load_modules(cfg)
    pbis, _ = pbi.load_pbis(cfg)
    if mods or pbis:
        st = {}
        for p in pbis.values():
            st[p["status"]] = st.get(p["status"], 0) + 1
        print("Modules: %d; PBIs: %d%s" % (len(mods), len(pbis), ("  " + ", ".join(
            "%s %d" % (s, st[s]) for s in pbi.STATUSES if s in st)) if st else ""))
        for p in pbis.values():
            if p["status"] == "handed-off":
                print("  handed off, delta not merged: PBI %s %s" % (p["id"], p["title"]))


def _run(fn, cfg):
    """(exit code, printed text) of a command function."""
    import contextlib
    import io
    buf, rc = io.StringIO(), 0
    with contextlib.redirect_stdout(buf):
        try:
            fn(cfg, None)
        except SystemExit as e:
            rc = e.code or 0
    return rc, buf.getvalue()


def selftest():
    import json
    import re
    import shutil
    import tempfile
    d = Path(tempfile.mkdtemp(prefix="context-selftest-"))
    (d / "kit.config.json").write_text(json.dumps({}))
    cfg = load(d)
    rc, out = _run(cmd_init, cfg)
    assert rc == 0 and design.design_path(cfg).is_file() and "DESIGN.md" in out, out   # init also writes DESIGN.md
    # a project without DESIGN.md behaves as before: at most one NOTE about it, no error, one summary line
    design.design_path(cfg).unlink()
    rc, out = _run(cmd_check, cfg)
    assert rc == 0 and "ERROR" not in out and sum("DESIGN.md" in ln for ln in out.splitlines()) <= 1, out
    assert all(ln.startswith("NOTE") for ln in out.splitlines() if "DESIGN.md" in ln), out
    rc, out = _run(cmd_summary, cfg)
    assert out.count("DESIGN.md") == 1 and t(cfg, "context.design.summary.none") in out and "DESIGN.md: none" in out, out
    # with DESIGN.md: counts confirmed sections and warnings
    _run(cmd_init, cfg)
    rc, out = _run(cmd_summary, cfg)
    m = re.search(r"DESIGN\.md: (\d+)/7 sections confirmed, (\d+) warnings", out)
    assert m and m.group(1) == "0" and int(m.group(2)) >= 6, out
    design.confirm(cfg, "feel", "Lan")
    assert "DESIGN.md: 1/7 sections confirmed" in _run(cmd_summary, cfg)[1]
    rc, out = _run(cmd_check, cfg)
    assert rc == 0 and "WARN: " in out and "NOTE: " in out and "DESIGN.md" in out, out
    # an error in DESIGN.md counts as an error of check and fails it
    design.design_path(cfg).write_text("# Mine\n")
    rc, out = _run(cmd_check, cfg)
    assert rc == 1 and "ERROR: " in out and "error(s)" in out and "Context OK" not in out, out
    # the language of the project decides the text
    cv = dict(cfg, language="vi")
    design.design_path(cfg).unlink()
    out = _run(cmd_summary, cv)[1]
    assert t(cv, "context.design.summary.none") in out and t(cv, "context.design.summary.none") != t(cfg, "context.design.summary.none"), out
    # the two layers: counted by summary, a handed-off PBI is a WARN of check, an unknown module an ERROR
    import argparse
    _run(lambda c, a: pbi.cmd_module(c, argparse.Namespace(module="acme-web/billing", title="Billing")), cfg)
    _run(lambda c, a: pbi.cmd_init(c, argparse.Namespace(id="77", title="Invoices", app="acme-web", modules="acme-web/billing",
                                                         version=None, handoff=None, figma=None, source=None)), cfg)
    _run(lambda c, a: pbi.cmd_set(c, argparse.Namespace(id="77", status="handed-off", version=None)), cfg)
    out = _run(cmd_summary, cfg)[1]
    assert "Modules: 1; PBIs: 1  handed-off 1" in out and "delta not merged: PBI 77" in out, out
    rc, out = _run(cmd_check, cfg)
    assert rc == 0 and "WARN: PBI 77 is handed off" in out, out
    shutil.rmtree(d, ignore_errors=True)
    print("context.py selftest OK")


def main():
    if "--selftest" in sys.argv:
        selftest()
        return
    ap = argparse.ArgumentParser(description="Product context files and decision log.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init", help="create the context folder")
    sub.add_parser("check", help="validate the context and the decision log")
    sub.add_parser("summary", help="short digest for agents")
    a = ap.parse_args()
    cfg = load()
    {"init": cmd_init, "check": cmd_check, "summary": cmd_summary}[a.cmd](cfg, a)


if __name__ == "__main__":
    main()
