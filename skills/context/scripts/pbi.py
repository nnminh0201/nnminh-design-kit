#!/usr/bin/env python3
"""Two-layer product context: modules (what the product does today) and PBIs (what one work item changes).

Layer 1, modules: <paths.context>/modules/<app>/<slug>.md, one file per functional area. It describes the current
state only; every rule or flow line cites its source, e.g. "(PBI <id>, D-012)".
Layer 2, PBIs: <paths.context>/pbi/<id>/ with
  pbi.md      header (app, modules, status, version, handoff, figma, source) + goal, scope, where it stands, generated trace
  yeu-cau.md  source requirements, quoted word for word
  hoi-dap.md  questions to PO/BA and verbatim answers
  delta.md    per module: ADDED / MODIFIED / REMOVED lines (THÊM / SỬA / BỎ in Vietnamese)
Decisions stay in the one decision log (decisions/); a decision belongs to a PBI through its scope ("PBI-1234") or
because the PBI's handoff package lists it (<handoff>/spec/decisions.md).

PBI status: active -> handed-off -> merged; handed-off -> active (rework); merged -> active (a new version);
any -> dropped. A PBI moves to merged only through `merge`, which checks that every module named in delta.md
cites "PBI <id>".

Commands:
  pbi.py module <app>/<slug> --title "..."          create a module file (never overwrites)
  pbi.py init <id> --title "..." --app <app> --modules a/b[,c/d] [--version x.y.z] [--handoff <dir>]
                   [--figma <url>] [--source "..."]  create pbi/<id>/ with the four files (never overwrites)
  pbi.py set <id> <active|handed-off|dropped> [--version x.y.z]
  pbi.py merge <id> --by "<name>"                    delta merged into the modules: check, then status merged
  pbi.py index                                       write pbi/index.md, the trace of every PBI, the PBI list
                                                     of every module
  pbi.py trace <id>                                  print the trace of one PBI
  pbi.py list [--status handed-off]
  pbi.py check [--id <id>] [--strict]                ERROR: bad header, unknown module, merged PBI whose module
                                                     does not cite it. WARN: handed-off PBI not merged yet
                                                     (ERROR with --strict, used by handoff), prompts left.

Never commits, pushes or sends anything.
"""
import argparse
import datetime as dt
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[2]
sys.path.insert(0, str(KIT / "scripts"))
sys.path.insert(0, str(HERE))
from kitconf import load, t  # noqa: E402
import decisions as dec  # noqa: E402

STATUSES = ("active", "handed-off", "merged", "dropped")
MOVES = {"active": {"handed-off", "dropped"}, "handed-off": {"active", "merged", "dropped"},
         "merged": {"active", "dropped"}, "dropped": {"active"}}
PFIELDS = ("id", "title", "app", "modules", "status", "version", "handoff", "figma", "source", "merged")
MFIELDS = ("id", "title", "app")
FILES = ("pbi", "yeu-cau", "hoi-dap", "delta")
DELTA = re.compile(r"^\s*-\s*(ADDED|MODIFIED|REMOVED|THÊM|SỬA|BỎ)\s*:", re.I | re.M)
PROMPT = "<!-- fill:"


def die(msg):
    print("ERROR: " + msg)
    sys.exit(1)


def cdir(cfg):
    return Path(cfg["_root"]) / cfg["paths"]["context"]


def head_re(kind):
    return re.compile(r"^<!--\s*%s\s*\n(.*?)\n-->\s*\n" % kind, re.S)


def read_head(path, kind, fields):
    text = path.read_text(encoding="utf-8")
    m = head_re(kind).match(text)
    if not m:
        raise ValueError("%s: missing the <!-- %s ... --> header" % (path, kind))
    rec = {k: "" for k in fields}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            rec[k.strip()] = v.strip()
    rec["_path"], rec["_text"], rec["_body"] = path, text, text[m.end():]
    return rec


def write_head(rec, kind, fields, body):
    head = "<!-- %s\n%s\n-->\n" % (kind, "\n".join("%s: %s" % (k, rec.get(k, "")) for k in fields))
    rec["_path"].write_text(head + body, encoding="utf-8")


def mods_of(rec):
    return [m.strip() for m in rec.get("modules", "").split(",") if m.strip()]


def cites(text, pid):
    return re.search(r"PBI[\s\-_]*%s\b" % re.escape(pid), text, re.I) is not None


def fill_block(text, name, lines):
    a, b = "<!-- %s:start -->" % name, "<!-- %s:end -->" % name
    if a not in text or b not in text:
        return text
    pre, rest = text.split(a, 1)
    post = rest.split(b, 1)[1]
    return pre + a + "\n" + "\n".join(lines) + ("\n" if lines else "") + b + post


def own_text(body):
    """A module body without its generated PBI list, which must not count as a citation."""
    return re.sub(r"<!-- pbi:start -->.*?<!-- pbi:end -->", "", body, flags=re.S)


# ---------- load ----------

def load_modules(cfg):
    d, recs, errs = cdir(cfg) / "modules", {}, []
    for f in sorted(d.glob("*/*.md")) if d.is_dir() else []:
        try:
            r = read_head(f, "module", MFIELDS)
        except ValueError as e:
            errs.append(str(e))
            continue
        want = "%s/%s" % (f.parent.name, f.stem)
        if r["id"] != want:
            errs.append("%s: id must be %s" % (f.relative_to(cfg["_root"]), want))
        recs[r["id"]] = r
    return recs, errs


def load_pbis(cfg):
    d, recs, errs = cdir(cfg) / "pbi", {}, []
    for f in sorted(d.glob("*/pbi.md")) if d.is_dir() else []:
        try:
            r = read_head(f, "pbi", PFIELDS)
        except ValueError as e:
            errs.append(str(e))
            continue
        if r["id"] != f.parent.name:
            errs.append("%s: id must be %s (the folder name)" % (f.relative_to(cfg["_root"]), f.parent.name))
        if r["status"] not in STATUSES:
            errs.append("PBI %s: unknown status %r (%s)" % (r["id"], r["status"], ", ".join(STATUSES)))
        recs[r["id"]] = r
    return recs, errs


def find(cfg, pid):
    recs, _ = load_pbis(cfg)
    if pid not in recs:
        die("PBI %s not found in %s" % (pid, (cdir(cfg) / "pbi").relative_to(cfg["_root"])))
    return recs[pid]


def delta_mods(cfg, pid):
    """{module id: number of ADDED/MODIFIED/REMOVED lines} of pbi/<id>/delta.md."""
    f = cdir(cfg) / "pbi" / pid / "delta.md"
    out = {}
    if not f.is_file():
        return out
    for sec in re.split(r"^## ", f.read_text(encoding="utf-8"), flags=re.M)[1:]:
        name, _, body = sec.partition("\n")
        n = len(DELTA.findall(re.sub(r"<!--.*?-->", "", body, flags=re.S)))
        if n:
            out[name.strip()] = n
    return out


# ---------- trace ----------

def trace(cfg, rec, mods=None):
    """Lines of the trace of one PBI: modules, decisions in scope, plans, handoff package, Figma."""
    pid, root = rec["id"], Path(cfg["_root"])
    T = lambda k: t(cfg, "context.pbi.trace." + k)
    none = T("none")
    if mods is None:
        mods, _ = load_modules(cfg)
    hand = rec.get("handoff") or "%s/%s" % ((cfg.get("handoff") or {}).get("dir", "docs/handover"), pid)
    hand_ok = (root / hand).is_dir()
    pkg_dec = root / hand / "spec" / "decisions.md"
    in_pkg = set(re.findall(r"\bD-\d{3,}\b", pkg_dec.read_text(encoding="utf-8"))) if pkg_dec.is_file() else set()
    recs, _ = dec.load_all(cfg)
    ds = [r for r in recs if r["id"] in in_pkg or cites(r.get("scope", "") + " " + r.get("title", ""), pid)]
    plans_dir = root / cfg["paths"].get("plans", "docs/plans")
    plans = []
    for f in sorted(plans_dir.glob("*.md")) if plans_dir.is_dir() else []:
        if pid in f.name or cites(f.read_text(encoding="utf-8", errors="ignore"), pid):
            plans.append(f.relative_to(root).as_posix())
    lines = ["- **%s**: %s" % (T("modules"), ", ".join(
        "[%s](../../modules/%s.md)" % (m, m) if m in mods else "%s (?)" % m for m in mods_of(rec)) or none)]
    lines.append("- **%s** (%d)%s" % (T("decisions"), len(ds), ":" if ds else ": " + none))
    lines += ["  - %s %s (%s)" % (r["id"], r["title"], r["status"]) for r in ds]
    lines.append("- **%s**: %s" % (T("plans"), ", ".join("`%s`" % p for p in plans) or none))
    lines.append("- **%s**: %s" % (T("handoff"), ("`%s`%s" % (hand, (" v" + rec["version"]) if rec.get("version") else ""))
                                    if hand_ok else none))
    lines.append("- **%s**: %s" % (T("figma"), rec.get("figma") or none))
    return lines


# ---------- commands ----------

def cmd_module(cfg, a):
    if not re.match(r"^[a-z0-9][a-z0-9-]*/[a-z0-9][a-z0-9-]*$", a.module):
        die("module id must be <app>/<slug> in lower case, e.g. acme-web/billing")
    f = cdir(cfg) / "modules" / (a.module + ".md")
    if f.exists():
        print("Kept (already there): %s" % f.relative_to(cfg["_root"]))
        return
    f.parent.mkdir(parents=True, exist_ok=True)
    rec = {"id": a.module, "title": a.title, "app": a.module.split("/")[0], "_path": f}
    write_head(rec, "module", MFIELDS, t(cfg, "context.module.file", title=a.title))
    print("Created: %s" % f.relative_to(cfg["_root"]))


def cmd_init(cfg, a):
    if not re.match(r"^[A-Za-z0-9][A-Za-z0-9._-]*$", a.id):
        die("PBI id must be letters, digits, '.', '_' or '-'")
    d = cdir(cfg) / "pbi" / a.id
    d.mkdir(parents=True, exist_ok=True)
    mods = [m.strip() for m in (a.modules or "").split(",") if m.strip()]
    known, _ = load_modules(cfg)
    made, kept = [], []
    for name in FILES:
        f = d / (name + ".md")
        if f.exists():
            kept.append(f.name)
            continue
        if name == "pbi":
            rec = {"id": a.id, "title": a.title, "app": a.app or "", "modules": ",".join(mods), "status": "active",
                   "version": a.version or "", "handoff": a.handoff or "", "figma": a.figma or "",
                   "source": a.source or "", "merged": "", "_path": f}
            write_head(rec, "pbi", PFIELDS, t(cfg, "context.pbi.file.pbi", id=a.id, title=a.title))
        elif name == "delta":
            body = t(cfg, "context.pbi.file.delta", id=a.id) + "".join(
                "\n" + t(cfg, "context.pbi.file.delta.module", module=m) for m in mods)
            f.write_text(body, encoding="utf-8")
        else:
            f.write_text(t(cfg, "context.pbi.file." + name, id=a.id), encoding="utf-8")
        made.append(f.name)
    print("PBI folder: %s" % d.relative_to(cfg["_root"]))
    if made:
        print("Created: " + ", ".join(made))
    if kept:
        print("Kept (already there): " + ", ".join(kept))
    for m in mods:
        if m not in known:
            print("WARN: module %s has no file yet (pbi.py module %s --title \"...\")" % (m, m))


def move(rec, new):
    if new == rec["status"]:
        return
    if new not in MOVES.get(rec["status"], ()):
        die("PBI %s: %s -> %s is not allowed (allowed: %s)" % (
            rec["id"], rec["status"], new, ", ".join(sorted(MOVES.get(rec["status"], ()))) or "none"))
    rec["status"] = new


def cmd_set(cfg, a):
    rec = find(cfg, a.id)
    if a.status == "merged":
        die("use `pbi.py merge %s --by <name>`: it checks that the modules cite the PBI" % a.id)
    move(rec, a.status)
    if a.version:
        rec["version"] = a.version
    if a.status == "active":
        rec["merged"] = ""
    write_head(rec, "pbi", PFIELDS, rec["_body"])
    print("PBI %s: %s" % (a.id, rec["status"]))


def unmerged(cfg, rec, mods):
    """Problems that keep a PBI from merged: delta modules without a file, or whose file does not cite the PBI."""
    out = []
    for m in delta_mods(cfg, rec["id"]):
        if m not in mods:
            out.append("delta names module %s, which has no file" % m)
        elif not cites(own_text(mods[m]["_body"]), rec["id"]):
            out.append("module %s does not cite \"PBI %s\" yet" % (m, rec["id"]))
    return out


def cmd_merge(cfg, a):
    rec = find(cfg, a.id)
    mods, _ = load_modules(cfg)
    probs = unmerged(cfg, rec, mods)
    if not delta_mods(cfg, a.id):
        probs.append("delta.md has no ADDED/MODIFIED/REMOVED line")
    if probs:
        die("PBI %s cannot be merged:\n  " % a.id + "\n  ".join(probs))
    move(rec, "merged")
    rec["merged"] = "%s · %s" % (dt.date.today().isoformat(), a.by)
    write_head(rec, "pbi", PFIELDS, rec["_body"])
    print("PBI %s: merged (%s)" % (a.id, ", ".join(delta_mods(cfg, a.id))))
    cmd_index(cfg, a)


def cmd_index(cfg, a):
    mods, _ = load_modules(cfg)
    pbis, _ = load_pbis(cfg)
    d = cdir(cfg) / "pbi"
    for rec in pbis.values():
        body = fill_block(rec["_body"], "trace", trace(cfg, rec, mods))
        if body != rec["_body"]:
            write_head(rec, "pbi", PFIELDS, body)
    for mid, m in mods.items():
        rows = ["- [PBI %s](../../pbi/%s/pbi.md) · %s · %s%s" % (
            p["id"], p["id"], p["title"], p["status"], (" · v" + p["version"]) if p.get("version") else "")
            for p in sorted(pbis.values(), key=lambda p: p["id"]) if mid in mods_of(p)]
        body = fill_block(m["_body"], "pbi", rows)
        if body != m["_body"]:
            write_head(m, "module", MFIELDS, body)
    if d.is_dir():
        out = [t(cfg, "context.pbi.index.title"), "", t(cfg, "context.pbi.index.intro"), "",
               "| PBI | | App | %s | Status | Version |" % t(cfg, "context.pbi.trace.modules"), "|---|---|---|---|---|---|"]
        for p in sorted(pbis.values(), key=lambda p: p["id"]):
            out.append("| [%s](%s/pbi.md) | %s | %s | %s | %s | %s |" % (
                p["id"], p["id"], p["title"], p["app"], ", ".join(mods_of(p)), p["status"], p["version"]))
        (d / "index.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("Index written: %d PBI, %d modules" % (len(pbis), len(mods)))


def cmd_trace(cfg, a):
    rec = find(cfg, a.id)
    print("PBI %s · %s [%s]" % (rec["id"], rec["title"], rec["status"]))
    print("\n".join(trace(cfg, rec)))
    dm = delta_mods(cfg, rec["id"])
    print("- delta: %s" % (", ".join("%s (%d)" % kv for kv in dm.items()) or "-"))


def cmd_list(cfg, a):
    pbis, _ = load_pbis(cfg)
    for p in sorted(pbis.values(), key=lambda p: p["id"]):
        if a.status and p["status"] != a.status:
            continue
        print("%-10s %-11s %-8s %s [%s]" % (p["id"], p["status"], p["version"] or "-", p["title"], ", ".join(mods_of(p))))


def report(cfg, pid=None, strict=False):
    """(lines, error count) of the two-layer check; used by context.py check too."""
    lines, errs = [], 0
    mods, merr = load_modules(cfg)
    pbis, perr = load_pbis(cfg)
    for e in merr + perr:
        lines.append("ERROR: " + e)
    errs += len(merr) + len(perr)
    for rec in pbis.values():
        if pid and rec["id"] != pid:
            continue
        for m in mods_of(rec):
            if m not in mods:
                lines.append("ERROR: PBI %s: module %s has no file" % (rec["id"], m))
                errs += 1
        for name in FILES:
            if not (rec["_path"].parent / (name + ".md")).is_file():
                lines.append("WARN: PBI %s: %s.md missing" % (rec["id"], name))
        if PROMPT in rec["_text"]:
            lines.append("WARN: PBI %s: pbi.md has prompts left to fill" % rec["id"])
        probs = unmerged(cfg, rec, mods)
        if rec["status"] == "merged":
            for p in probs:
                lines.append("ERROR: PBI %s is merged but %s" % (rec["id"], p))
                errs += 1
        elif rec["status"] == "handed-off":
            lvl = "ERROR" if strict else "WARN"
            lines.append("%s: PBI %s is handed off but its delta is not merged into the modules (pbi.py merge %s)"
                         % (lvl, rec["id"], rec["id"]))
            errs += strict
    if pid and pid not in pbis:
        lines.append("ERROR: PBI %s not found" % pid)
        errs += 1
    return lines, errs


def cmd_check(cfg, a):
    lines, errs = report(cfg, a.id, a.strict)
    for ln in lines:
        print(ln)
    print("PBI layer OK" if not errs else "%d error(s)" % errs)
    sys.exit(1 if errs else 0)


# ---------- selftest ----------

def selftest():
    import contextlib
    import io
    import json
    import shutil
    import tempfile
    d = Path(tempfile.mkdtemp(prefix="pbi-selftest-"))
    (d / "kit.config.json").write_text(json.dumps({"language": "vi"}))
    (d / "docs/plans").mkdir(parents=True)
    (d / "docs/plans/acme-pbi-1234-plan.md").write_text("# Plan\n")
    (d / "docs/plans/other.md").write_text("Theo PBI 1234 mục 2\n")
    (d / "docs/plans/noise.md").write_text("Số 12345 không liên quan\n")
    (d / "docs/handover/1234").mkdir(parents=True)
    cfg = load(d)
    ns = argparse.Namespace

    def run(fn, **kw):
        buf, rc = io.StringIO(), 0
        with contextlib.redirect_stdout(buf):
            try:
                fn(cfg, ns(**kw))
            except SystemExit as e:
                rc = e.code or 0
        return rc, buf.getvalue()

    rc, out = run(cmd_module, module="Acme/Bad", title="x")
    assert rc == 1, out
    rc, out = run(cmd_module, module="acme-web/billing", title="Hoá đơn")
    mf = cdir(cfg) / "modules/acme-web/billing.md"
    assert rc == 0 and mf.is_file() and "Màn chính" in mf.read_text(encoding="utf-8"), out
    assert "Kept" in run(cmd_module, module="acme-web/billing", title="x")[1]
    rc, out = run(cmd_init, id="1234", title="Gửi hoá đơn", app="acme-web", modules="acme-web/billing,acme-web/ghost",
                  version="1.0.0", handoff=None, figma=None, source="BA")
    assert rc == 0 and "WARN: module acme-web/ghost" in out, out
    pd = cdir(cfg) / "pbi/1234"
    assert all((pd / (n + ".md")).is_file() for n in FILES)
    assert "## acme-web/billing" in (pd / "delta.md").read_text(encoding="utf-8")
    # unknown module is an error of check
    rc, out = run(cmd_check, id=None, strict=False)
    assert rc == 1 and "module acme-web/ghost has no file" in out, out
    rec = find(cfg, "1234")
    rec["modules"] = "acme-web/billing"
    write_head(rec, "pbi", PFIELDS, rec["_body"])
    # a decision in scope and the plans show in the trace; 12345 is not 1234
    (cdir(cfg) / "decisions").mkdir(parents=True, exist_ok=True)
    (cdir(cfg) / "decisions/D-001-x.md").write_text(
        "<!-- decision\nid: D-001\ntitle: Gửi lại\nstatus: approved\nscope: PBI-1234,FR-01\n-->\n# D-001\n")
    (cdir(cfg) / "decisions/D-002-y.md").write_text(
        "<!-- decision\nid: D-002\ntitle: Khác\nstatus: approved\nscope: PBI-12345\n-->\n# D-002\n")
    (cdir(cfg) / "decisions/D-003-z.md").write_text(
        "<!-- decision\nid: D-003\ntitle: Trong gói\nstatus: implemented\nscope: acme-web\n-->\n# D-003\n")
    (d / "docs/handover/1234/spec").mkdir(parents=True)
    (d / "docs/handover/1234/spec/decisions.md").write_text("| D-003 | Trong gói |\n")
    rc, out = run(cmd_trace, id="1234")
    assert "D-003 Trong gói" in out and "(2)" in out, out
    assert "D-001 Gửi lại" in out and "D-002" not in out and "acme-pbi-1234-plan.md" in out and "other.md" in out, out
    assert "noise.md" not in out and "docs/handover/1234" in out and "v1.0.0" in out, out
    run(cmd_index)
    assert "D-001" in (pd / "pbi.md").read_text(encoding="utf-8")
    assert "[PBI 1234](../../pbi/1234/pbi.md)" in mf.read_text(encoding="utf-8")
    assert "| [1234](1234/pbi.md)" in (cdir(cfg) / "pbi/index.md").read_text(encoding="utf-8")
    run(cmd_index)  # idempotent
    assert mf.read_text(encoding="utf-8").count("PBI 1234](") == 1
    # lifecycle
    assert run(cmd_set, id="1234", status="merged", version=None)[0] == 1
    assert run(cmd_set, id="1234", status="handed-off", version="1.1.0")[0] == 0
    assert find(cfg, "1234")["version"] == "1.1.0"
    rc, out = run(cmd_check, id="1234", strict=False)
    assert rc == 0 and "WARN: PBI 1234 is handed off" in out, out
    rc, out = run(cmd_check, id="1234", strict=True)
    assert rc == 1 and "ERROR: PBI 1234 is handed off" in out, out
    # merge refuses an empty delta, then a module that does not cite the PBI
    rc, out = run(cmd_merge, id="1234", by="Lan")
    assert rc == 1 and "no ADDED/MODIFIED/REMOVED" in out, out
    (pd / "delta.md").write_text("# Delta\n\n## acme-web/billing\n\n- THÊM: nút Gửi lại (FR-01, D-001)\n")
    rc, out = run(cmd_merge, id="1234", by="Lan")
    assert rc == 1 and "does not cite" in out, out
    # the module's own generated PBI list does not count as a citation
    m = read_head(mf, "module", MFIELDS)
    write_head(m, "module", MFIELDS, m["_body"].replace("## Luật thường trực\n",
                                                        "## Luật thường trực\n\n- Hoá đơn đã gửi có nút Gửi lại (PBI 1234, D-001)\n"))
    rc, out = run(cmd_merge, id="1234", by="Lan")
    assert rc == 0 and find(cfg, "1234")["status"] == "merged" and "Lan" in find(cfg, "1234")["merged"], out
    assert run(cmd_check, id=None, strict=True)[0] == 0
    # a merged PBI whose citation disappears is an error
    m = read_head(mf, "module", MFIELDS)
    write_head(m, "module", MFIELDS, m["_body"].replace("(PBI 1234, D-001)", "(D-001)"))
    rc, out = run(cmd_check, id=None, strict=False)
    assert rc == 1 and "merged but module acme-web/billing does not cite" in out, out
    # new version reopens
    assert run(cmd_set, id="1234", status="active", version="2.0.0")[0] == 0 and find(cfg, "1234")["merged"] == ""
    assert run(cmd_set, id="1234", status="merged", version=None)[0] == 1
    shutil.rmtree(d, ignore_errors=True)
    print("pbi.py selftest OK")


def main():
    if "--selftest" in sys.argv:
        selftest()
        return
    ap = argparse.ArgumentParser(description="Two-layer product context: modules and PBIs.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("module", help="create a module file")
    p.add_argument("module")
    p.add_argument("--title", required=True)
    p = sub.add_parser("init", help="create a PBI folder")
    p.add_argument("id")
    p.add_argument("--title", required=True)
    p.add_argument("--app")
    p.add_argument("--modules")
    for k in ("--version", "--handoff", "--figma", "--source"):
        p.add_argument(k)
    p = sub.add_parser("set", help="change the status of a PBI")
    p.add_argument("id")
    p.add_argument("status", choices=[s for s in STATUSES if s != "merged"])
    p.add_argument("--version")
    p = sub.add_parser("merge", help="the delta is merged into the modules")
    p.add_argument("id")
    p.add_argument("--by", required=True)
    sub.add_parser("index", help="write the index, traces and module PBI lists")
    p = sub.add_parser("trace", help="print the trace of one PBI")
    p.add_argument("id")
    p = sub.add_parser("list", help="list PBIs")
    p.add_argument("--status", choices=STATUSES)
    p = sub.add_parser("check", help="check the two layers")
    p.add_argument("--id")
    p.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    cfg = load()
    {"module": cmd_module, "init": cmd_init, "set": cmd_set, "merge": cmd_merge, "index": cmd_index,
     "trace": cmd_trace, "list": cmd_list, "check": cmd_check}[a.cmd](cfg, a)


if __name__ == "__main__":
    main()
