#!/usr/bin/env python3
"""DESIGN.md: the project-root file that tells a designer's or developer's agent how this product should look and feel.

Commands:
  design.py init      Write DESIGN.md (<paths.design>) with its sections and generated index, in the project language.
                      Never overwrites: an existing file is kept.
                      The dos section starts with five default lines marked (observed: kit default).
  design.py update    Rewrite the generated index between <!-- kit:design:begin --> and <!-- kit:design:end -->
                      from the DS profile(s), catalogue and rules. Nothing else in the file changes. Idempotent.
                      No markers: ERROR (exit 1), add the two marker lines first.
  design.py check     Report problems of DESIGN.md as ERROR / WARN / NOTE lines. ERROR (exit 1): the file is there but a
                      marker or a section anchor is missing. WARN: stale index, over 50 KB, prompts left, a cited token
                      the DS bundle does not define, a reference row with a missing Capture path or an unknown App.
                      NOTE: sections not confirmed, observed items, reference rows outside 3 to 6. No file: one NOTE.
  design.py confirm <key> --by "<name>" [--on YYYY-MM-DD]
                      Write (or replace) the confirmation line under the section's anchor. Only a human confirms:
                      run it when the person has said so.
  design.py draft [--json]
                      Print the material an agent needs to draft DESIGN.md: the product context files, approved and
                      implemented decisions, the chosen direction of each exploration, the validated screens per app
                      (with capture paths and the Figma board link) and the sections now in DESIGN.md. Markdown, or JSON
                      with --json. Writes nothing: the prose is the agent's, to be confirmed by a person.
  design.py pack [--app <id>] --out <file> [--tokens-json]
                      Write the self-contained copy for a handoff package: confirmed sections only (WARN for each one left
                      out), observed items, comments and links to project files removed; the token names the sections cite
                      with their value (light mode, WARN when the bundle has none); reference rows with a Figma link only
                      (WARN for each dropped row); the index of the app's DS profile and the must rules of the app, its
                      prefixes pointing to tokens.json with --tokens-json. No confirmed section: NOTE, nothing written.
  design.py --selftest

The project file never holds token values: token names and prefixes only (the packed copy resolves the cited names). Never commits, pushes or sends anything.
"""
import argparse
import contextlib
import io
import json
import re
import sys
import tempfile
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[2]
sys.path.insert(0, str(KIT / "scripts"))
sys.path.insert(0, str(KIT / "skills" / "document" / "scripts"))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(KIT / "skills" / "handoff" / "scripts"))
import kitconf  # noqa: E402
from kitconf import load, t  # noqa: E402
import catalog  # noqa: E402
import rules as rules_mod  # noqa: E402
import decisions as dec  # noqa: E402   (does not import design or context; context is imported inside draft_material)

KEYS = ("feel", "thesis", "composition", "patterns", "beyond", "dos", "references")
BEGIN, END = "<!-- kit:design:begin -->", "<!-- kit:design:end -->"
PROMPT = "<!-- fill:"
ANCHOR = re.compile(r"^<!-- kit:design:section (\w+) -->\s*$")
CONFIRM = re.compile(r"^<!-- kit:design:confirmed (\w+) by (.+?) on (\S+) -->\s*$")
OBSERVED = re.compile(r"\(observed:")
TOKEN = re.compile(r"--[A-Za-z0-9_-]+")
MAX_BYTES = 51200


def design_path(cfg):
    return Path(cfg["_root"]) / cfg["paths"]["design"]


def index_block(cfg):
    """Markdown between the markers: per DS profile the token role and scale prefixes, components, patterns and the must
    rules, then the files to read for details. Names only, never a value."""
    profs = kitconf.profiles(cfg) or {None: []}
    rules = _rules(cfg)
    out = []
    for rel, apps in profs.items():
        if len(profs) > 1:
            ds = kitconf.read_profile(cfg["_root"], rel)[0] if rel else None
            out += ["### " + ((ds or {}).get("label") or rel or "—"), ""]
        out += _profile_index(cfg, rules, rel, apps)
    return "\n".join(out).strip("\n")


def _rules(cfg):
    try:
        return rules_mod.load_rules(cfg)[0]
    except Exception:   # a broken rule file is reported by rules.py check, not here
        return []


def _profile_index(cfg, rules, rel, apps, values=None, details=True, must_note=None):
    """Lines of the index of one DS profile (rel) and the must rules of its apps (None = the project as a whole).
    values: a line after the token prefixes (where the values are); details: the lines that point to project files;
    must_note: a line under a non-empty must list."""
    ds, ddir = kitconf.read_profile(cfg["_root"], rel) if rel else (None, None)
    out = []
    if ds is None and rel:
        out += [t(cfg, "context.design.idx.none"), ""]
    tk = (ds or {}).get("tokens") or {}
    for key, title in (("roles", "context.design.idx.roles"), ("scale", "context.design.idx.scale")):
        if tk.get(key):
            out += [t(cfg, title)] + ["- %s: %s*" % (n, pre) for n, pre in tk[key].items()] + [""]
    if values and (tk.get("roles") or tk.get("scale")):
        out += [values, ""]
    if ds is not None:
        pcfg = dict(cfg, ds=rel, _ds=ds, _ds_dir=ddir)
        with contextlib.redirect_stdout(io.StringIO()):   # load_any prints a NOTE when there is no catalog.json
            cat = catalog.load_any(pcfg, Path(ddir))
        comps = ["- %s%s" % (c["name"], (" · ." + c["class"]) if c.get("class") else "") for c in cat.get("components") or []]
        pats = ["- " + p["name"] for p in cat.get("patterns") or []]
        for lines, title in ((comps, "context.design.idx.components"), (pats, "context.design.idx.patterns")):
            if lines:
                out += [t(cfg, title)] + lines + [""]
    must, seen = [], set()
    for app in apps or [None]:
        for r in rules_mod.resolve(cfg, rules, app=app, severity="must")[0]:
            if r["id"] not in seen:
                seen.add(r["id"])
                must.append(r)
    if must:
        out += [t(cfg, "context.design.idx.must")] + ["- %s · %s" % (r["id"], r["title"]) for r in sorted(must, key=lambda r: r["id"])] + [""]
        out += [must_note, ""] if must_note else []
    if details:
        out.append(t(cfg, "context.design.idx.details"))
        if ds is not None:
            out += [t(cfg, "context.design.idx.detailsDs", ds=rel),
                    t(cfg, "context.design.idx.detailsCatalog", ds=rel, catalog=ds.get("catalog") or "catalog.md")]
        out += [t(cfg, "context.design.idx.detailsRules"), ""]
    return out


def dos_defaults(cfg):
    """The five default dos of a new DESIGN.md, one list line each, marked (observed: kit default): nobody confirmed them yet."""
    return ["- " + t(cfg, "context.design.dos.%d" % i) for i in range(1, 6)]


def skeleton(cfg):
    """DESIGN.md of a new project: title, intro, the seven sections with their anchors and prompts, the generated index."""
    L = [t(cfg, "context.design.title"), "", t(cfg, "context.design.intro"), ""]
    for k in KEYS:
        fill = t(cfg, "context.design.fill." + k, cols=t(cfg, "context.design.refCols")) if k == "references" else t(cfg, "context.design.fill." + k)
        if k == "dos":
            fill += "\n\n" + "\n".join(dos_defaults(cfg))
        L += ["## " + t(cfg, "context.design.h." + k), "<!-- kit:design:section %s -->" % k, "", fill, ""]
    L += ["## " + t(cfg, "context.design.h.index"), "", t(cfg, "context.design.generated"), "", BEGIN, index_block(cfg), END, ""]
    return "\n".join(L)


def parse(text):
    """{section key: {"body", "confirmed": {"by", "on"} or None, "prompts", "observed"}} of the sections whose anchor is in
    the text (a missing anchor = a missing key). The body runs from the anchor (and its confirm line) to the next "## "
    heading that is followed by another anchor or by the generated block; a "## " inside a section stays in its body."""
    lines = text.split("\n")
    heads = [i for i, ln in enumerate(lines) if ln.startswith("## ")]

    def boundary(h):   # does the "## " heading at line h open a section or the generated index?
        nxt = next((x for x in heads if x > h), len(lines))
        return any(ANCHOR.match(ln) or ln.strip() == BEGIN for ln in lines[h + 1:nxt])
    out = {}
    for i, ln in enumerate(lines):
        m = ANCHOR.match(ln)
        if not m or m.group(1) not in KEYS:
            continue
        end = next((h for h in heads if h > i and boundary(h)), len(lines))
        body, conf = lines[i + 1:end], None
        for j, b in enumerate(body):
            if b.strip():
                c = CONFIRM.match(b)
                if c and c.group(1) == m.group(1):
                    conf = {"by": c.group(2), "on": c.group(3)}
                    body = body[j + 1:]
                break
        body = "\n".join(body).strip("\n")
        out[m.group(1)] = {"body": body, "confirmed": conf, "prompts": body.count(PROMPT), "observed": len(OBSERVED.findall(body))}
    return out


def init(cfg):
    """Write the skeleton when the file is missing; an existing file is never touched."""
    f = design_path(cfg)
    if f.exists():
        print("Kept (already there): %s" % f.relative_to(cfg["_root"]))
        return
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(skeleton(cfg), encoding="utf-8")
    print("Created: %s" % f.relative_to(cfg["_root"]))


def update(cfg):
    """Replace the text between the markers with index_block. Returns 0 (ok) or 1 (error: no file, no markers)."""
    f = design_path(cfg)
    rel = f.relative_to(cfg["_root"]).as_posix()
    if not f.is_file():
        print("ERROR: %s not found (run design.py init)" % rel)
        return 1
    text = f.read_text(encoding="utf-8")
    b, e = text.find(BEGIN), text.find(END)
    if b < 0 or e < b:
        print("ERROR: %s has no generated block: add the two marker lines %s and %s where the index belongs, then run update"
              % (rel, BEGIN, END))
        return 1
    new = text[:b + len(BEGIN)] + "\n" + index_block(cfg) + "\n" + text[e:]
    if new == text:
        print("unchanged: " + rel)
        return 0
    f.write_text(new, encoding="utf-8")
    print("updated: " + rel)
    return 0


def confirm(cfg, key, by, on=None):
    """Write the confirmation line directly under the anchor of section key, replacing an earlier one.
    ValueError: key not in KEYS, empty or unsafe name, no file, or no anchor for the key."""
    if key not in KEYS:
        raise ValueError(t(cfg, "context.design.confirm.badKey", sec=key, keys=", ".join(KEYS)))
    by = (by or "").strip()
    if not by:
        raise ValueError(t(cfg, "context.design.confirm.noBy"))
    if "\n" in by or "\r" in by or "-->" in by:
        raise ValueError(t(cfg, "context.design.confirm.badBy"))
    on = date.today().isoformat() if on is None else on
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", on):
        raise ValueError(t(cfg, "context.design.confirm.badOn", on=on))
    try:
        date.fromisoformat(on)
    except ValueError:
        raise ValueError(t(cfg, "context.design.confirm.badOn", on=on)) from None
    f = design_path(cfg)
    rel = f.relative_to(cfg["_root"]).as_posix()
    if not f.is_file():
        raise ValueError(t(cfg, "context.design.confirm.noFile", file=rel))
    lines = f.read_text(encoding="utf-8").split("\n")
    i = next((n for n, ln in enumerate(lines) if (ANCHOR.match(ln) or [0, None])[1] == key), None)
    if i is None:
        raise ValueError(t(cfg, "context.design.confirm.noAnchor", sec=key, file=rel))
    line = "<!-- kit:design:confirmed %s by %s on %s -->" % (key, by, on)
    j = next((n for n in range(i + 1, len(lines)) if lines[n].strip()), None)
    if j is not None and (CONFIRM.match(lines[j]) or [0, None])[1] == key:
        lines[j] = line
    else:
        lines.insert(i + 1, line)
    f.write_text("\n".join(lines), encoding="utf-8")


def cited_tokens(cfg, text):
    """Distinct custom property names in text that start with the DS token prefix (ds.json > tokens.prefix), in order of
    first use. A name ending in "-" is a prefix, not a token, and is skipped."""
    pre = (((cfg or {}).get("_ds") or {}).get("tokens") or {}).get("prefix")
    out = []
    for m in TOKEN.findall(text or ""):
        if pre and m.startswith(pre) and not m.endswith("-") and m not in out:
            out.append(m)
    return out


def _profile_cfgs(cfg):
    """One cfg per DS profile in use, so tokens are checked against the profile that owns the prefix."""
    out = []
    for rel in kitconf.profiles(cfg):
        ds, ddir = kitconf.read_profile(cfg["_root"], rel)
        if ds is not None:
            out.append(dict(cfg, ds=rel, _ds=ds, _ds_dir=ddir))
    return out or [cfg]


def _ref_rows(cfg, body):
    """Data rows (list of 6 cells) of the references table: header, separator and empty rows are left out."""
    heads = {tuple(c.strip() for c in t(lang, "context.design.refCols").strip("|").split("|")) for lang in ("en", "vi")}
    rows = []
    for ln in body.split("\n"):
        ln = ln.strip()
        if not ln.startswith("|") or ln.startswith(PROMPT):
            continue
        cells = [c.strip() for c in ln.strip("|").split("|")]
        if all(re.fullmatch(r":?-+:?", c) for c in cells if c) and any(cells) or tuple(cells) in heads or not any(cells):
            continue
        rows.append((cells + [""] * 6)[:6])
    return rows


def check(cfg):
    """(errors, warnings, notes) of DESIGN.md. No file: ([], [], [one note])."""
    f = design_path(cfg)
    rel = f.relative_to(cfg["_root"]).as_posix()
    if not f.is_file():
        return [], [], [t(cfg, "context.design.check.missing")]
    raw = f.read_bytes()
    text = raw.decode("utf-8", errors="replace")
    errs, warns, notes = [], [], []
    p = parse(text)
    for k in KEYS:
        if k not in p:
            errs.append(t(cfg, "context.design.check.noAnchor", file=rel, sec=k, anchor="<!-- kit:design:section %s -->" % k))
    b, e = text.find(BEGIN), text.find(END)
    if b < 0 or e < b:
        errs.append(t(cfg, "context.design.check.noMarkers", file=rel, begin=BEGIN, end=END))
    elif text[b + len(BEGIN):e].strip("\n") != index_block(cfg).strip("\n"):
        warns.append(t(cfg, "context.design.check.stale", file=rel))
    if len(raw) > MAX_BYTES:
        warns.append(t(cfg, "context.design.check.size", file=rel, kb=round(len(raw) / 1024, 1), max=MAX_BYTES // 1024))
    for k in KEYS:
        if k in p and p[k]["prompts"]:
            warns.append(t(cfg, "context.design.check.prompts", sec=k, n=p[k]["prompts"]))
    for pc in _profile_cfgs(cfg):
        defined = kitconf.css_tokens(pc)
        if not defined:   # no bundle to compare with
            continue
        for k in KEYS:
            for tok in cited_tokens(pc, p.get(k, {}).get("body", "")):
                if tok not in defined:
                    warns.append(t(cfg, "context.design.check.token", sec=k, token=tok))
    refs = p.get("references")
    if refs:
        app_ids = {a.get("id") for a in cfg.get("apps") or []}
        rows = _ref_rows(cfg, refs["body"])
        for screen, app, _route, _fig, cap, _shows in rows:
            cap = cap.strip("`").strip()
            if cap and "://" not in cap and not (Path(cfg["_root"]) / cap).exists():
                warns.append(t(cfg, "context.design.check.refCapture", screen=screen, path=cap))
            if app_ids and app.strip("`").strip() not in app_ids:
                warns.append(t(cfg, "context.design.check.refApp", screen=screen, app=app))
        if not refs["prompts"] and not 3 <= len(rows) <= 6:
            notes.append(t(cfg, "context.design.check.refRows", n=len(rows)))
    unconf = [k for k in KEYS if k in p and not p[k]["confirmed"]]
    if unconf:
        notes.append(t(cfg, "context.design.check.unconfirmed", n=len(unconf), total=len(KEYS), keys=", ".join(unconf)))
    obs = sum(len(OBSERVED.findall(re.sub(r"<!--.*?-->", "", v["body"], flags=re.S))) for v in p.values())   # not the prompts
    if obs:
        notes.append(t(cfg, "context.design.check.observed", n=obs))
    return errs, warns, notes


def report(cfg):
    """(ERROR/WARN/NOTE lines, error count) of check, for design.py check and context.py check."""
    errs, warns, notes = check(cfg)
    return (["ERROR: " + x for x in errs] + ["WARN: " + x for x in warns] + ["NOTE: " + x for x in notes]), len(errs)


def summary_line(cfg):
    """One line for context.py summary."""
    if not design_path(cfg).is_file():
        return t(cfg, "context.design.summary.none")
    p = parse(design_path(cfg).read_text(encoding="utf-8"))
    return t(cfg, "context.design.summary.line", n=sum(1 for v in p.values() if v["confirmed"]), total=len(KEYS), w=len(check(cfg)[1]))


def _slug(s):
    """Same as slug() in validate.js: the screen part of a screenshot name."""
    return re.sub(r"[^a-z0-9]+", "-", str(s or "").lower()).strip("-") or "x"


def _rel(cfg, p):
    try:
        return Path(p).resolve().relative_to(Path(cfg["_root"]).resolve()).as_posix()
    except ValueError:
        return str(p)


def _decision_text(cfg, rec):
    """The "Decision" section of a decision record (its heading is in the project language); "" when empty."""
    m = re.search(r"^## %s\s*\n(.*?)(?=^## |\Z)" % re.escape(t(cfg, "context.decision.decision")), rec.get("_body", ""), re.S | re.M)
    txt = (m.group(1) if m else "").strip()
    return "" if txt == "—" else txt


def _chosen_line(cfg, text):
    """The "Chosen direction" line of an exploration decision.md (explore.py choose writes it), in either language."""
    for lang in ("en", "vi"):
        pre = t(lang, "explore.decisionMdChosen").split("{id}")[0]
        for ln in text.split("\n"):
            if ln.startswith(pre):
                return ln.strip()
    return ""


def _board_link(cfg, app_id):
    """Figma board link of the app: figma_file and figma_board of the newest <handoff.dir>/*/pkg.json for the app (written by
    wireflow setmap), built by pkg.board_url; "" when none."""
    base = Path(cfg["_root"]) / cfg["handoff"]["dir"]
    best = None
    for f in sorted(base.glob("*/pkg.json")) if base.is_dir() else []:
        try:
            pc = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if isinstance(pc, dict) and pc.get("app") == app_id and pc.get("figma_file") and pc.get("figma_board"):
            if best is None or f.stat().st_mtime >= best[0]:
                best = (f.stat().st_mtime, pc)
    if not best:
        return ""
    import pkg   # the same link as the handoff package gives; here, not at the top: pkg.py is a large module
    return pkg.board_url(best[1])


def _app_screens(cfg, app_id):
    """{"run", "screens": [{"id", "name", "route", "capture"}]} of the newest validation run of the app: the screens of
    <paths.validation>/<app>/plan.json that have a screenshot in the run's shots folder (report.json > shotsDir). Layout as
    validation.py status reads it; the default state is preferred as the capture."""
    d = Path(cfg["_root"]) / cfg["paths"]["validation"] / app_id
    runs = sorted(p for p in d.glob("2*") if (p / "report.json").is_file()) if d.is_dir() else []
    out = {"run": "", "screens": []}
    if not runs:
        return out
    run = runs[-1]
    out["run"] = run.name
    try:
        rep = json.loads((run / "report.json").read_text(encoding="utf-8"))
        plan = json.loads((d / "plan.json").read_text(encoding="utf-8")) if (d / "plan.json").is_file() else {}
    except ValueError:
        return out
    failed = {str(r[1]).split(" · ")[0] for r in rep.get("fail") or [] if len(r) > 1 and r[0] not in ("flow", "rule")}   # where = "<screen id> · <state> · ..."
    shots = Path(rep.get("shotsDir") or run / "shots")
    shots = shots if shots.is_absolute() else Path(cfg["_root"]) / shots
    pngs = sorted(p.name for p in shots.glob("*.png")) if shots.is_dir() else []
    for sc in plan.get("screens") or []:
        if sc.get("id") in failed:   # a reference screen must have passed validate
            continue
        mine = [n for n in pngs if n.startswith(_slug(sc.get("id")) + "__")]
        if not mine:
            continue
        pick = next((n for n in mine if "__default__" in n), mine[0])
        out["screens"].append({"id": sc.get("id") or "", "name": sc.get("name") or "", "route": sc.get("route") or "",
                               "capture": _rel(cfg, shots / pick)})
    return out


def draft_material(cfg):
    """Everything an agent reads to draft the sections of DESIGN.md; no prose of its own. Every key is always there:
    context {file: text}, decisions [approved and implemented], explorations [decision.md and its chosen line],
    screens {app: {run, figma, screens}}, decisionErrors [decision files that do not parse], current (parse of DESIGN.md, {} when there is none)."""
    import context   # here, not at the top: context imports this module
    root = Path(cfg["_root"])
    cd = context.cdir(cfg)
    ctx = {}
    for name in context.FILES:
        f = cd / (name + ".md")
        if f.is_file():
            ctx[name + ".md"] = f.read_text(encoding="utf-8")
    recs, derrs = dec.load_all(cfg)
    decisions = [{"id": r["id"], "title": r["title"], "status": r["status"], "decision": _decision_text(cfg, r), "scope": r["scope"]}
                 for r in recs if r["status"] in ("approved", "implemented")]
    ex = []
    base = root / cfg["paths"]["explorations"]
    for f in sorted(base.glob("*/decision.md")) if base.is_dir() else []:
        ex.append({"path": _rel(cfg, f), "chosen": _chosen_line(cfg, f.read_text(encoding="utf-8"))})
    screens = {}
    for a in cfg.get("apps") or []:
        if a.get("id"):
            screens[a["id"]] = dict(_app_screens(cfg, a["id"]), figma=_board_link(cfg, a["id"]))
    f = design_path(cfg)
    cur = parse(f.read_text(encoding="utf-8")) if f.is_file() else {}
    return {"context": ctx, "decisions": decisions, "decisionErrors": derrs, "explorations": ex, "screens": screens, "current": cur}


def draft_markdown(cfg, m):
    """The material as Markdown: one "## " heading per key, in the project language; an empty key says so."""
    none = t(cfg, "context.design.draft.none")
    L = [t(cfg, "context.design.draft.title"), "", t(cfg, "context.design.draft.intro"), ""]

    def sect(key):
        L.extend(["## " + t(cfg, "context.design.draft.h." + key), ""])
        if not m[key]:
            L.extend([none, ""])
            return False
        return True
    if sect("context"):
        for name, text in m["context"].items():
            L.extend(["### " + name, "", text.strip("\n"), ""])
    if sect("decisions"):
        for d in m["decisions"]:
            L.extend(["### %s · %s (%s)" % (d["id"], d["title"], d["status"]), ""]
                     + (["%s %s" % (t(cfg, "context.design.draft.scope"), d["scope"]), ""] if d["scope"] else [])
                     + [d["decision"] or none, ""])
    if sect("decisionErrors"):
        L.extend(["WARN: " + e for e in m["decisionErrors"]] + [""])
    if sect("explorations"):
        L.extend(["- %s: %s" % (e["path"], e["chosen"] or none) for e in m["explorations"]] + [""])
    if sect("screens"):
        for app_id, v in m["screens"].items():
            L.extend(["### " + app_id, "",
                      "- %s %s" % (t(cfg, "context.design.draft.run"), v["run"] or none),
                      "- %s %s" % (t(cfg, "context.design.draft.figma"), v["figma"] or none)])
            L.extend("- %s · %s · %s · %s" % (s["id"], s["name"] or "—", s["route"] or "/", s["capture"]) for s in v["screens"])
            L.append("")
    if sect("current"):
        for k, v in m["current"].items():
            conf = t(cfg, "context.design.draft.confirmed", by=v["confirmed"]["by"], on=v["confirmed"]["on"]) if v["confirmed"] \
                else t(cfg, "context.design.draft.notConfirmed")
            L.extend(["### %s (%s)" % (k, conf), "", v["body"] or none, ""])
    return "\n".join(L).rstrip("\n") + "\n"


BULLET = re.compile(r"^(\s*)(?:[-*+]|\d+[.)])\s")
HEADING = re.compile(r"^(#{1,6})\s")


def _indent(ln):
    return len(ln) - len(ln.lstrip())


def _observed_span(lines, i):
    """(start, end) of the whole item that carries the (observed: mark on line i: a table row is its line; a heading runs
    to the next heading of the same or a higher level; a list item runs from its bullet through its continuation lines and
    deeper-indented lines; a paragraph runs between blank lines."""
    n = len(lines)
    if lines[i].strip().startswith("|"):
        return i, i + 1
    h = HEADING.match(lines[i])
    if h:
        e = i + 1
        while e < n:
            m = HEADING.match(lines[e])
            if m and len(m.group(1)) <= len(h.group(1)):
                break
            e += 1
        return i, e

    def stop(ln):   # a line that ends a paragraph or opens another block
        return not ln.strip() or HEADING.match(ln) or ln.strip().startswith("|")
    s = i
    if not BULLET.match(lines[i]):   # a continuation line belongs to the nearest bullet above it in the same block
        j = i - 1
        while j >= 0 and not stop(lines[j]) and not BULLET.match(lines[j]):
            j -= 1
        s = j if j >= 0 and BULLET.match(lines[j]) and not stop(lines[j]) else None
    if s is None:   # a paragraph
        s = i
        while s > 0 and not stop(lines[s - 1]) and not BULLET.match(lines[s - 1]):
            s -= 1
        e = i + 1
        while e < n and not stop(lines[e]) and not BULLET.match(lines[e]):
            e += 1
        return s, e
    ind, e = _indent(lines[s]), s + 1
    while e < n:
        ln = lines[e]
        if HEADING.match(ln) or ln.strip().startswith("|"):
            break
        if not ln.strip():   # a blank line: the item goes on only when deeper-indented text follows
            nxt = next((x for x in lines[e + 1:] if x.strip()), None)
            if nxt is None or _indent(nxt) <= ind:
                break
        elif BULLET.match(ln) and _indent(ln) <= ind:
            break
        e += 1
    return s, e


def _clean(text):
    """(text, observed marks dropped, the first 60 characters of each dropped item) of a section body for the package: <!-- --> comments removed (an unclosed one runs
    to the end), every item carrying (observed: dropped whole (see _observed_span), Markdown links to project files turned
    into their link text."""
    text = re.sub(r"<!--.*?(?:-->|\Z)", "", text, flags=re.S)
    lines = text.split("\n")
    gone, items = set(), []
    for i, ln in enumerate(lines):
        if i not in gone and OBSERVED.search(ln):
            a, b = _observed_span(lines, i)
            gone.update(range(a, b))
            txt = " ".join(x.strip() for x in lines[a:b] if x.strip())
            items.append(txt if len(txt) <= 60 else txt[:60].rstrip() + "…")
    keep = [ln for i, ln in enumerate(lines) if i not in gone]
    dropped = sum(len(OBSERVED.findall(lines[i])) for i in gone)
    text = LINK.sub(lambda m: m.group(0) if "://" in m.group(3) else m.group(2), "\n".join(keep))
    return re.sub(r"\n{3,}", "\n\n", text).strip("\n"), dropped, items


def _figma_link(cell):
    """Does the cell link to Figma only: at least one URL, every URL on figma.com or a subdomain of it?"""
    from urllib.parse import urlsplit
    urls = re.findall(r"[a-z][a-z0-9+.-]*://[^\s)|>]+", cell or "", re.I)
    hosts = [(urlsplit(u).hostname or "").lower() for u in urls]
    return bool(hosts) and all(h == "figma.com" or h.endswith(".figma.com") for h in hosts)


def _is_pack(path):
    """Is the file a copy written by pack (its first line is the pack header in either language)?"""
    try:
        first = Path(path).read_text(encoding="utf-8").split("\n", 1)[0]
    except (OSError, UnicodeDecodeError):
        return False
    return any(first.startswith(t(lang, "context.design.pack.header").split("{date}")[0]) for lang in ("en", "vi"))


LINK = re.compile(r"(!?)\[([^\]]*)\]\(([^)\s]*)(?:\s+\"[^\"]*\")?\)")


BUILD_SKILLS = {"prototype", "mockup", "explore", "review", "validate"}   # the must rules a packed copy lists: these or no skill


def pack(cfg, app, out, has_tokens_json):
    """Write the self-contained DESIGN.md of a handoff package to out: the confirmed sections only, without observed items,
    comments or links to project files; the values of the tokens they cite (light mode); reference screens as Figma links;
    the index of the app's DS profile and the must rules of the app. Nothing is written when no section is confirmed, and an earlier
    copy at out (first line = the pack header) is removed. app None: the project as a whole. Returns {"packed", "sections", "left_out", "observed_dropped", "observed_items": [(key, text)], "unresolved", "refs_dropped",
    "removed"}. ValueError (nothing written): out is the project DESIGN.md, or a file there is not a packed copy. The must
    rules listed are those with no skill or one of BUILD_SKILLS, with a note that they never decide whether something exists."""
    acfg = kitconf.for_app(cfg, app) if app else cfg
    f = design_path(cfg)
    p = parse(f.read_text(encoding="utf-8")) if f.is_file() else {}
    res = {"packed": False, "sections": [k for k in KEYS if k in p and p[k]["confirmed"]], "observed_dropped": 0,
           "observed_items": [], "unresolved": [], "refs_dropped": []}
    res["left_out"] = [k for k in KEYS if k not in res["sections"]]
    res["removed"] = False
    if not res["sections"]:
        if Path(out).is_file() and _is_pack(out):   # an earlier copy must not ship content that is no longer confirmed
            Path(out).unlink()
            res["removed"] = True
        return res
    out = Path(out)
    if out.resolve() == f.resolve():
        raise ValueError(t(acfg, "context.design.pack.sameFile", file=out))
    if out.exists() and not _is_pack(out):
        raise ValueError(t(acfg, "context.design.pack.foreign", file=out))
    L = [t(acfg, "context.design.pack.header", date=date.today().isoformat()), "", t(acfg, "context.design.title"), ""]
    for k in res["sections"]:
        body = re.split(r"^(?:<!-- kit:design:section \w+ -->|%s)\s*$" % re.escape(BEGIN), p[k]["body"], maxsplit=1, flags=re.M)[0]
        body, n, items = _clean(body)   # above: an anchor (or the index) without its heading still ends the section
        res["observed_dropped"] += n
        res["observed_items"] += [(k, x) for x in items]
        if k == "references":
            prose = "\n".join(ln for ln in body.split("\n") if not ln.strip().startswith("|")).strip("\n")
            rows = []
            for screen, _app, _route, fig, _cap, shows in _ref_rows(acfg, body):
                if _figma_link(fig):
                    rows.append("| %s | %s | %s |" % (screen, fig, shows))
                else:
                    res["refs_dropped"].append(screen)
            body = "\n\n".join(x for x in (prose, "\n".join([t(acfg, "context.design.pack.refCols"), "|---|---|---|"] + rows) if rows else "") if x)
        L += ["## " + t(acfg, "context.design.h." + k), ""] + ([body, ""] if body else [])
    toks = cited_tokens(acfg, "\n".join(L))
    if toks:
        vals = kitconf.css_tokens(acfg)
        L += ["## " + t(acfg, "context.design.pack.tokens"), "", t(acfg, "context.design.pack.tokenCols")]
        L += ["| %s | %s |" % (n, vals[n]["value"]) for n in toks if n in vals] + [""]
        res["unresolved"] = [n for n in toks if n not in vals]
        L += [t(acfg, "context.design.pack.noValue", token=n) for n in res["unresolved"]] + ([""] if res["unresolved"] else [])
    L += ["## " + t(acfg, "context.design.h.index"), ""]
    rules = [r for r in _rules(cfg) if not r.get("skills") or "*" in r["skills"] or set(r["skills"]) & BUILD_SKILLS]
    L += _profile_index(acfg, rules, acfg.get("ds"), [app], details=False, must_note=t(acfg, "context.design.pack.mustNote"),
                        values=t(acfg, "context.design.pack.values") if has_tokens_json else None)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L).rstrip("\n") + "\n", encoding="utf-8")
    res["packed"] = True
    return res


def cmd_init(cfg, a):
    init(cfg)


def cmd_update(cfg, a):
    sys.exit(update(cfg))


def cmd_check(cfg, a):
    lines, nerr = report(cfg)
    print("\n".join(lines) if lines else t(cfg, "context.design.check.ok"))
    sys.exit(1 if nerr else 0)


def cmd_confirm(cfg, a):
    try:
        confirm(cfg, a.key, a.by, a.on)
    except ValueError as e:
        print("ERROR: %s" % e)
        sys.exit(1)
    print(t(cfg, "context.design.confirm.done", sec=a.key, by=a.by.strip(), on=date.today().isoformat() if a.on is None else a.on))


def cmd_draft(cfg, a):
    m = draft_material(cfg)
    print(json.dumps(m, ensure_ascii=False, indent=2) if a.json else draft_markdown(cfg, m), end="\n" if a.json else "")


def pack_report(cfg, r, out):
    """The WARN / NOTE / done lines for a pack() result (shared by `design.py pack` and `pkg.py finalize`)."""
    lines = ["WARN: " + t(cfg, "context.design.pack.leftOut", sec=k) for k in r["left_out"]]
    lines += ["WARN: " + t(cfg, "context.design.pack.observedItem", sec=k, text=x) for k, x in r.get("observed_items") or []]
    lines += ["WARN: " + t(cfg, "context.design.pack.refDropped", screen=x) for x in r["refs_dropped"]]
    lines += ["WARN: " + t(cfg, "context.design.pack.unresolved", token=x) for x in r["unresolved"]]
    lines.append(t(cfg, "context.design.pack.done", file=out, n=len(r["sections"]), obs=r["observed_dropped"]) if r["packed"]
                 else "NOTE: " + t(cfg, "context.design.pack.nothing")
                 + (" " + t(cfg, "context.design.pack.removedOld", file=out) if r["removed"] else ""))
    return lines


def cmd_pack(cfg, a):
    try:
        r = pack(cfg, a.app, Path(a.out), a.tokens_json)
    except ValueError as e:
        print("ERROR: %s" % e)
        sys.exit(1)
    print("\n".join(pack_report(cfg, r, a.out)))


def _quiet(fn, *a):
    """(result, printed text) of fn(*a) with stdout captured."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rv = fn(*a)
    return rv, buf.getvalue()


def _fixture():
    d = Path(tempfile.mkdtemp(prefix="design-selftest-"))
    (d / "ds" / "acme" / "dist").mkdir(parents=True)
    (d / "ds" / "acme" / "rules").mkdir()
    (d / "ds" / "acme" / "ds.json").write_text(json.dumps({
        "name": "acme", "label": "Acme DS", "version": "2.0.0", "css": {"bundle": "dist/acme.css"},
        "tokens": {"prefix": "--a-", "roles": {"bg": "--a-bg-"}, "scale": {"spacing": "--a-num-sp-"}}}))
    (d / "ds" / "acme" / "dist" / "acme.css").write_text(":root{--a-color-blue-500:#0066ff;--a-bg-primary:var(--a-color-blue-500);--a-num-sp-8:8px}")
    (d / "ds" / "acme" / "catalog.md").write_text("# Catalogue\n\n## Components\n\n### Button\n\n- Class: `.a-btn`\n\n## Patterns\n\n### Master detail\n\n- Class: `.a-split`\n")
    (d / "ds" / "acme" / "rules" / "STY-501-one-primary.md").write_text(
        "---\nid: STY-501\ntitle: One primary button per view\ncategory: styling\nlayer: ds\napplies_to: []\nskills: []\nseverity: must\n"
        "status: active\nsince: 2026-12-01\n---\n\nOne primary button per view.\n")
    (d / "kit.config.json").write_text(json.dumps({"ds": "ds/acme"}))
    return d, load(d)


def selftest():
    import shutil
    d, cfg = _fixture()
    _, out = _quiet(init, cfg)
    assert out.startswith("Created: ") and design_path(cfg).is_file(), out
    s = design_path(cfg).read_text()
    _, out = _quiet(init, cfg)   # an existing file is kept, not rewritten
    assert out.startswith("Kept (already there)") and design_path(cfg).read_text() == s, out
    assert all("<!-- kit:design:section %s -->" % k in s for k in KEYS) and s.count(BEGIN) == 1
    p = parse(s)
    assert set(p) == set(KEYS) and all(v["confirmed"] is None and v["prompts"] >= 1 for k, v in p.items() if k != "references")
    blk = index_block(cfg)
    assert "--a-bg-" in blk and ".a-btn" in blk and "#0066ff" not in blk and "8px" not in blk, blk  # names, never values
    assert "STY-501 · One primary button per view" in blk and "Master detail" in blk and "--a-num-sp-" in blk, blk
    # reworded headings and extra prose survive update; only the block changes
    s2 = s.replace("## ", "## Edited ").replace(BEGIN, "Note above.\n" + BEGIN)
    design_path(cfg).write_text(s2)
    s2 = s2.replace(END, "stale line\n" + END)
    design_path(cfg).write_text(s2)
    assert _quiet(update, cfg)[0] == 0
    s3 = design_path(cfg).read_text()
    assert "stale line" not in s3 and "## Edited" in s3 and "Note above." in s3 and set(parse(s3)) == set(KEYS)
    rc, out = _quiet(update, cfg)
    assert rc == 0 and out.startswith("unchanged") and design_path(cfg).read_text() == s3   # idempotent
    design_path(cfg).write_text("# Mine\n")
    rc, out = _quiet(update, cfg)
    assert rc == 1 and out.startswith("ERROR") and design_path(cfg).read_text() == "# Mine\n"
    rev = "x\n" + END + "\ny\n" + BEGIN + "\n"   # END before BEGIN: error, file untouched
    design_path(cfg).write_text(rev)
    rc, out = _quiet(update, cfg)
    assert rc == 1 and out.startswith("ERROR") and design_path(cfg).read_text() == rev
    design_path(cfg).unlink()   # no file at all
    rc, out = _quiet(update, cfg)
    assert rc == 1 and "not found" in out and not design_path(cfg).exists()
    # confirm line, observed marks, a "## " inside a section body, text after the last section
    s4 = s.replace("<!-- kit:design:section thesis -->", "<!-- kit:design:section thesis -->\n<!-- kit:design:confirmed thesis by Mai Tran on 2026-12-06 -->")
    s4 = s4.replace("<!-- kit:design:section dos -->", "<!-- kit:design:section dos -->\n\nOne primary button per view (observed: PRD).\n\n## Sub heading\n\nMore (observed: app).")
    p4 = parse(s4)
    assert p4["thesis"]["confirmed"] == {"by": "Mai Tran", "on": "2026-12-06"} and p4["feel"]["confirmed"] is None, p4["thesis"]
    assert p4["dos"]["observed"] == 2 + 5 and "## Sub heading" in p4["dos"]["body"] and p4["references"]["body"].count("|") >= 7, p4["dos"]
    assert BEGIN not in p4["references"]["body"] and "feel" not in parse(s.replace("<!-- kit:design:section feel -->", "")), "no anchor, no key"
    # two profiles: one sub-section each; the language of the project decides the text
    (d / "ds" / "mob").mkdir()
    (d / "ds" / "mob" / "ds.json").write_text(json.dumps({"name": "mob", "label": "Acme Mobile", "tokens": {"roles": {"fg": "--m-fg-"}}}))
    (d / "kit.config.json").write_text(json.dumps({"ds": "ds/acme", "language": "vi", "apps": [
        {"id": "web", "path": "apps/web"}, {"id": "mob", "path": "apps/mob", "ds": "ds/mob"}]}))
    cv = load(d)
    blk = index_block(cv)
    assert "### Acme DS" in blk and "### Acme Mobile" in blk and "--m-fg-" in blk and "STY-501" in blk.split("### Acme Mobile")[0], blk
    assert "STY-501" not in blk.split("### Acme Mobile")[1], "a ds-layer rule is listed under its own profile only"
    for lang in ("en", "vi"):
        lc = dict(cv, language=lang)
        sk = skeleton(lc)
        assert "context.design" not in sk and all("<!-- kit:design:section %s -->" % k in sk for k in KEYS), lang
        assert t(lc, "context.design.refCols").count("|") == 7 and "|---|" in parse(sk)["references"]["body"], lang
    assert t(cv, "context.design.h.feel") != t("en", "context.design.h.feel"), "vi heading differs from en"
    shutil.rmtree(d, ignore_errors=True)
    selftest_check()
    selftest_draft()
    selftest_pack()
    selftest_dos()
    print("design.py selftest OK")


def selftest_check():
    import shutil
    d, cfg = _fixture()
    f = design_path(cfg)
    assert check(cfg) == ([], [], [t(cfg, "context.design.check.missing")]), "no file: no error, one note"
    _quiet(init, cfg)
    errs, warns, notes = check(cfg)
    assert errs == [] and any("7" in n and "confirm" in n.lower() for n in notes), (errs, notes)
    assert [n for n in notes if "observed" in n] == [t(cfg, "context.design.check.observed", n=5)], "the prompts' (observed: ...) is not an item; the 5 kit defaults are"
    assert len([w for w in warns if "<!-- fill:" in w or "fill" in w.lower()]) >= 6, warns   # prompts left, per section
    # confirm: written under the anchor, replaced (one line per section), validated
    confirm(cfg, "thesis", "Lan", "2026-12-06")
    c = parse(f.read_text())["thesis"]["confirmed"]
    assert c == {"by": "Lan", "on": "2026-12-06"}, c
    confirm(cfg, "thesis", "Minh")
    txt = f.read_text()
    assert txt.count("kit:design:confirmed thesis") == 1 and parse(txt)["thesis"]["confirmed"]["by"] == "Minh"
    assert parse(txt)["thesis"]["confirmed"]["on"] == __import__("datetime").date.today().isoformat()
    assert "<!-- kit:design:section thesis -->\n<!-- kit:design:confirmed thesis by Minh on " in txt, "directly under the anchor"
    for bad in (("thesis", "", None), ("thesis", "  ", None), ("nope", "Lan", None), ("thesis", "a --> b", None),
                ("thesis", "Lan", "6 Dec 2026"), ("thesis", "Lan", "x --> <!-- y"), ("thesis", "Lan", "20261206"),
                ("thesis", "Lan", "2026-13-40"), ("thesis", "Lan", "")):
        try:
            confirm(cfg, *bad)
            raise AssertionError("no ValueError for %r" % (bad,))
        except ValueError:
            pass
    assert f.read_text() == txt, "a refused confirm changes nothing"
    assert any("6" in n for n in check(cfg)[2]), "6 unconfirmed after one confirm"
    # tokens: a defined one passes, a typo is named, the DS prefix only
    body = "Primary uses `var(--a-bg-primary)`; also --a-bg-typo and --other-x and the prefix --a-bg-.\n"
    f.write_text(txt.replace("<!-- kit:design:section dos -->", "<!-- kit:design:section dos -->\n\n" + body))
    assert cited_tokens(cfg, body) == ["--a-bg-primary", "--a-bg-typo"], cited_tokens(cfg, body)
    w = check(cfg)[1]
    assert sum("--a-bg-typo" in x for x in w) == 1 and not any("--a-bg-primary" in x for x in w) and not any("--other-x" in x for x in w), w
    # stale block, size, observed
    f.write_text(txt.replace(END, "stale line\n" + END))
    assert any("update" in x for x in check(cfg)[1]), "stale block warns"
    _quiet(update, cfg)
    assert not any("update" in x for x in check(cfg)[1])
    big = f.read_text() + "x" * 51200
    f.write_text(big)
    errs, warns, _ = check(cfg)
    assert errs == [] and any("50" in x for x in warns), "above 50 KB is a warning"
    f.write_text(txt.replace("<!-- kit:design:section dos -->", "<!-- kit:design:section dos -->\n\nA (observed: PRD). B (observed: app).\n"))
    assert any("7" in n and "observed" in n for n in check(cfg)[2])   # 2 written here + the 5 kit defaults
    # missing anchor / markers are errors
    _quiet(update, cfg)
    f.write_text(txt.replace("<!-- kit:design:section dos -->\n", ""))
    errs = check(cfg)[0]
    assert len(errs) == 1 and "dos" in errs[0], errs
    f.write_text(txt.replace(BEGIN, "").replace(END, ""))
    errs = check(cfg)[0]
    assert len(errs) >= 1 and not any("dos" in e for e in errs), errs
    # references: capture path and app id
    (d / "kit.config.json").write_text(json.dumps({"ds": "ds/acme", "apps": [{"id": "web", "path": "apps/web"}]}))
    cr = load(d)
    (d / "shots").mkdir()
    (d / "shots" / "ok.png").write_text("x")
    rows = ("| Screen | App | Route | Figma | Capture | Shows |\n|---|---|---|---|---|---|\n"
            "| Home | web | / | https://figma.com/x | shots/ok.png | home |\n"
            "| Lost | web | /l | https://figma.com/y | shots/gone.png | lost |\n"
            "| Odd | mobile | /o | https://figma.com/z | `shots/ok.png` | odd |\n")
    txt = re.sub(r"<!-- fill:.*?-->", "", txt, flags=re.S)   # answered prompts: the row count is checked from here on
    f.write_text(txt.replace("<!-- kit:design:section references -->", "<!-- kit:design:section references -->\n\n" + rows))
    errs, warns, notes = check(cr)
    assert errs == [] and sum("shots/gone.png" in x for x in warns) == 1 and sum("mobile" in x for x in warns) == 1, warns
    assert not any("shots/ok.png" in x for x in warns) and not any("3 to 6" in n or "3-6" in n for n in notes), (warns, notes)
    f.write_text(txt.replace("<!-- kit:design:section references -->", "<!-- kit:design:section references -->\n\n" + rows.split("\n| Lost")[0] + "\n"))
    assert any("1" in n and "3" in n for n in check(cr)[2]), "one row is outside 3 to 6"
    # the project language decides the text, and the locales carry every key
    for lang in ("en", "vi"):
        lc = dict(cr, language=lang)
        lines, nerr = report(lc)
        assert all("context.design" not in x for x in lines), (lang, lines)
    assert t(dict(cr, language="vi"), "context.design.check.missing") != t("en", "context.design.check.missing")
    # CLI: confirm prints, a bad key is an error, not a traceback
    _, out = _quiet(cmd_confirm, cr, argparse.Namespace(key="feel", by="Mai", on=None))
    assert "feel" in out and parse(f.read_text())["feel"]["confirmed"]["by"] == "Mai", out
    f.unlink()
    assert check(cr) == ([], [], [t(cr, "context.design.check.missing")])
    shutil.rmtree(d, ignore_errors=True)


def selftest_dos():
    """The five default dos of a new DESIGN.md: seeded as observed, kept out of an existing file, counted, dropped from a package."""
    import shutil
    d, cfg = _fixture()
    f = design_path(cfg)
    n = 5
    _quiet(init, cfg)
    s = f.read_text()
    p = parse(s)
    assert p["dos"]["observed"] == n and p["dos"]["prompts"] == 1, p["dos"]
    lines = [x for x in p["dos"]["body"].split("\n") if x.startswith("- ")]
    assert lines == dos_defaults(cfg) and len(lines) == n and all(x.endswith("(observed: kit default)") for x in lines), lines
    assert p["dos"]["body"].index(PROMPT) < p["dos"]["body"].index(lines[0]), "under the prompt"
    # init never touches an existing file: one made before this change (no defaults) stays byte-identical
    old = s.replace("\n".join(lines), "").replace("\n\n\n", "\n\n")
    assert "(observed: kit default)" not in old
    f.write_text(old)
    _, out = _quiet(init, cfg)
    assert out.startswith("Kept (already there)") and f.read_text() == old, out
    f.write_text(s)
    # check: the NOTE counts the five
    notes = check(cfg)[2]
    assert t(cfg, "context.design.check.observed", n=n) in notes, notes
    # pack with dos confirmed drops all five and says so
    confirm(cfg, "dos", "Lan", "2026-12-06")
    r, printed = _quiet(pack, cfg, None, d / "pkg" / "DESIGN.md", False)
    out = (d / "pkg" / "DESIGN.md").read_text()
    assert r["packed"] and r["sections"] == ["dos"] and r["observed_dropped"] == n and len(r["observed_items"]) == n, r
    assert "(observed:" not in out and "kit default" not in out and "<!--" not in out, out
    # the texts: five keys per language, same keys, Vietnamese really translated, the marker literal in both
    for i in range(1, n + 1):
        k = "context.design.dos.%d" % i
        en, vi = t("en", k), t("vi", k)
        assert k not in (en, vi) and en != vi and en.endswith("(observed: kit default)") and vi.endswith("(observed: kit default)"), (k, en, vi)
    for lang in ("en", "vi"):
        sk = skeleton(dict(cfg, language=lang))
        assert "context.design" not in sk and parse(sk)["dos"]["observed"] == n, lang
    shutil.rmtree(d, ignore_errors=True)


def selftest_draft():
    import shutil
    sys.path.insert(0, str(HERE))
    import context
    # empty project: every key there, empty values, no exception, JSON-able, Markdown has one heading per key
    d, cfg = _fixture()
    m = draft_material(cfg)
    assert set(m) == {"context", "decisions", "decisionErrors", "explorations", "screens", "current"}, m
    assert m["context"] == {} and m["decisions"] == [] and m["decisionErrors"] == [] and m["explorations"] == [] and m["screens"] == {} and m["current"] == {}, m
    json.dumps(m)
    md = draft_markdown(cfg, m)
    assert md.count("\n## ") == 6 and "context.design" not in md and "WARN:" not in md, md
    shutil.rmtree(d, ignore_errors=True)
    # a project with one of each source
    d = Path(tempfile.mkdtemp(prefix="design-draft-"))
    (d / "kit.config.json").write_text(json.dumps({"apps": [{"id": "web", "path": "apps/web"}, {"id": "mob", "path": "apps/mob"}]}))
    cfg = load(d)
    cd = context.cdir(cfg)
    cd.mkdir(parents=True)
    (cd / "product-overview.md").write_text("# Overview\n\nA calm tool for planners.\n")
    did, _ = dec.add_decision(cfg, "Dense tables", status="approved", by="Lan", scope="web", decision="Tables are dense, 32px rows.")
    dec.add_decision(cfg, "Maybe dark", status="proposed")   # not approved: left out
    ex = d / "docs" / "explorations" / "q"
    ex.mkdir(parents=True)
    (ex / "decision.md").write_text("# Decision: Q\n\n" + t(cfg, "explore.decisionMdChosen", id="B", name="Split view") + "\n\nWhy.\n")
    (d / "docs" / "validation" / "web" / "20261206-100000" / "shots").mkdir(parents=True)
    vd = d / "docs" / "validation" / "web"
    (vd / "plan.json").write_text(json.dumps({"screens": [{"id": "S01", "name": "Home", "route": ""}, {"id": "S02", "name": "Lost", "route": "#/x"}]}))
    (vd / "20261206-100000" / "report.json").write_text(json.dumps({"app": "web", "run": "20261206-100000", "shotsDir": "docs/validation/web/20261206-100000/shots"}))
    for n in ("s01__open__1280__light.png", "s01__default__1280__light.png"):
        (vd / "20261206-100000" / "shots" / n).write_bytes(b"x")
    # a screen listed in report.fail is not a validated screen; a fail of another kind (flow) does not hide a screen
    vd.joinpath("plan.json").write_text(json.dumps({"screens": [{"id": "S01", "name": "Home", "route": ""}, {"id": "S02", "name": "Lost", "route": "#/x"},
                                                                {"id": "S03", "name": "Broken", "route": "#/b"}, {"id": "S04", "name": "Flowy", "route": "#/f"}]}))
    for n in ("s03__default__1280__light.png", "s04__default__1280__light.png"):
        (vd / "20261206-100000" / "shots" / n).write_bytes(b"x")
    (vd / "20261206-100000" / "report.json").write_text(json.dumps({
        "app": "web", "run": "20261206-100000", "shotsDir": "docs/validation/web/20261206-100000/shots",
        "fail": [["a11y", "S03 · default · 1280px · light", "x", "a11y|S03"], ["flow", "S04 · checkout", "step 2", "flow|S04 · checkout"]]}))
    (dec.ddir(cfg) / "D-099-broken.md").write_text("no header here\n")   # a decision file that does not parse
    (d / "docs" / "handover" / "7").mkdir(parents=True)
    (d / "docs" / "handover" / "7" / "pkg.json").write_text(json.dumps({"app": "web", "figma_file": "https://www.figma.com/design/K/x?t=1", "figma_board": "1:2"}))
    _quiet(init, cfg)
    m = draft_material(cfg)
    assert list(m["context"]) == ["product-overview.md"] and "calm tool" in m["context"]["product-overview.md"], m["context"]
    assert [x["id"] for x in m["decisions"]] == [did] and m["decisions"][0]["decision"] == "Tables are dense, 32px rows.", m["decisions"]
    assert m["decisions"][0]["scope"] == "web" and m["decisions"][0]["title"] == "Dense tables" and m["decisions"][0]["status"] == "approved"
    assert m["explorations"] == [{"path": "docs/explorations/q/decision.md", "chosen": "**Chosen direction:** B · Split view"}], m["explorations"]
    w = m["screens"]["web"]
    assert w["run"] == "20261206-100000" and w["figma"] == "https://www.figma.com/design/K/x?t=1&node-id=1-2", w
    assert [x["id"] for x in w["screens"]] == ["S01", "S04"] and w["screens"][0]["capture"] == "docs/validation/web/20261206-100000/shots/s01__default__1280__light.png", w
    assert len(m["decisionErrors"]) == 1 and "D-099-broken.md" in m["decisionErrors"][0], m["decisionErrors"]
    assert [x["id"] for x in m["decisions"]] == [did], "the readable decision is still there"
    assert m["screens"]["mob"] == {"run": "", "screens": [], "figma": ""}, m["screens"]
    assert set(m["current"]) == set(KEYS), "the sections of the existing DESIGN.md"
    assert json.loads(json.dumps(m, ensure_ascii=False)) == m
    for lang in ("en", "vi"):
        md = draft_markdown(dict(cfg, language=lang), m)
        assert md.count("\n## ") == 6 and "context.design" not in md and "Split view" in md and "s01__default" in md, (lang, md)
        assert "WARN: " + m["decisionErrors"][0] in md and "S03" not in md, (lang, md)
    # CLI: Markdown by default, JSON with --json, nothing written
    before = sorted(p.name for p in d.rglob("*") if p.is_file())
    _, out = _quiet(cmd_draft, cfg, argparse.Namespace(json=False))
    assert out.startswith(t(cfg, "context.design.draft.title")) and "Dense tables" in out, out
    _, out = _quiet(cmd_draft, cfg, argparse.Namespace(json=True))
    assert json.loads(out)["decisions"][0]["id"] == did
    assert sorted(p.name for p in d.rglob("*") if p.is_file()) == before, "draft writes nothing"
    shutil.rmtree(d, ignore_errors=True)


def selftest_pack():
    import shutil
    d, cfg = _fixture()
    (d / "kit.config.json").write_text(json.dumps({"ds": "ds/acme", "apps": [{"id": "web", "path": "apps/web"}]}))
    cfg = load(d)
    out = d / "pkg" / "DESIGN.md"
    f = design_path(cfg)
    # no file, then no confirmed section: nothing packed, nothing written
    r, _ = _quiet(pack, cfg, "web", out, False)
    assert r["packed"] is False and not out.exists(), r
    _quiet(init, cfg)
    r, _ = _quiet(pack, cfg, "web", out, False)
    assert r["packed"] is False and not out.exists() and r["left_out"] == list(KEYS), r
    # thesis and dos confirmed; dos has one observed line; thesis cites a defined token and a typo
    txt = f.read_text()
    txt = txt.replace("<!-- kit:design:section thesis -->", "<!-- kit:design:section thesis -->\n\n"
                      "Calm and dense: `var(--a-bg-primary)` for the one primary action, never --a-bg-typo. Prefix --a-bg- only.\n"
                      "See [the overview](docs/product-context/product-overview.md) and [Material](https://m3.material.io/x).\n"
                      "<!-- a note\nover two lines -->\n![home](shots/home.png)")
    txt = txt.replace("<!-- kit:design:section dos -->", "<!-- kit:design:section dos -->\n\n"
                      "- One primary button per view.\n- Tables are dense (observed: PRD).")
    txt = txt.replace("<!-- kit:design:section composition -->", "<!-- kit:design:section composition -->\n\nSecret draft text.")
    f.write_text(txt)
    confirm(cfg, "thesis", "Lan", "2026-12-06")
    confirm(cfg, "dos", "Lan", "2026-12-06")
    before = f.read_text()
    r, printed = _quiet(pack, cfg, "web", out, True)
    s = out.read_text()
    assert r["packed"] is True and r["sections"] == ["thesis", "dos"] and "composition" in r["left_out"] and r["observed_dropped"] == 1 + 5, r   # 1 written here + the 5 kit defaults
    assert "(observed:" not in s and "<!--" not in s and "#0066ff" in s and r["unresolved"] == ["--a-bg-typo"], (r, s)
    assert "tokens.json" in s and BEGIN not in s and END not in s and "Secret draft" not in s and "Tables are dense" not in s, s
    assert "One primary button per view." in s and "over two lines" not in s, s
    assert "the overview" in s and "product-overview.md" not in s and "[Material](https://m3.material.io/x)" in s, s
    assert ".png" not in s and "--a-bg-" in s and "STY-501" in s and ".a-btn" in s and "ds.json" not in s, s
    assert s.startswith(t(cfg, "context.design.pack.header", date=date.today().isoformat())), s
    assert s.index(t(cfg, "context.design.h.thesis")) < s.index(t(cfg, "context.design.h.dos")) < s.index(t(cfg, "context.design.pack.tokens")), s
    assert "| --a-bg-primary | #0066ff |" in s and "--a-bg-typo" in s.split(t(cfg, "context.design.pack.tokens"))[1], s
    assert "| --a-bg- |" not in s, "a prefix is not a token row"
    assert f.read_text() == before, "the project file is not changed"
    # F1: never overwrite the project file or a file that is not a packed copy; our own copy is overwritten
    for bad in (f, d / "pkg" / "FOREIGN.md"):
        if bad != f:
            bad.write_text("# Someone else's notes\n")
        keep = bad.read_text()
        try:
            pack(cfg, "web", bad, False)
            raise AssertionError("no ValueError for %s" % bad)
        except ValueError as e:
            assert str(bad.name) in str(e) or "DESIGN.md" in str(e), e
        assert bad.read_text() == keep, "nothing written"
        try:
            _quiet(cmd_pack, cfg, argparse.Namespace(app="web", out=str(bad), tokens_json=False))
            raise AssertionError("no exit")
        except SystemExit as e:
            assert e.code == 1
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        try:
            cmd_pack(cfg, argparse.Namespace(app="web", out=str(f), tokens_json=False))
        except SystemExit:
            pass
    assert buf.getvalue().startswith("ERROR: ") and "context.design" not in buf.getvalue(), buf.getvalue()
    assert (d / "pkg" / "FOREIGN.md").read_text() == "# Someone else's notes\n" and parse(f.read_text())["thesis"]["confirmed"]
    # F3: the packed must rules: kit-wide rules and rules for the building skills; a note under the list
    (d / "ds" / "acme" / "rules" / "STY-502-share.md").write_text(
        "---\nid: STY-502\ntitle: Share links expire\ncategory: styling\nlayer: ds\napplies_to: []\nskills: [share]\nseverity: must\n"
        "status: active\nsince: 2026-12-01\n---\n\nShare links expire.\n")
    (d / "ds" / "acme" / "rules" / "STY-503-proto.md").write_text(
        "---\nid: STY-503\ntitle: Dense tables\ncategory: styling\nlayer: ds\napplies_to: []\nskills: [prototype]\nseverity: must\n"
        "status: active\nsince: 2026-12-01\n---\n\nDense tables.\n")
    _quiet(pack, cfg, "web", out, False)
    s = out.read_text()
    assert "STY-501" in s and "STY-503" in s and "STY-502" not in s and "STY-502" in index_block(cfg), s
    assert t(cfg, "context.design.pack.mustNote") in s and s.index(t(cfg, "context.design.idx.must")) < s.index(t(cfg, "context.design.pack.mustNote")), s
    for x in ("STY-502-share.md", "STY-503-proto.md"):
        (d / "ds" / "acme" / "rules" / x).unlink()
    # without tokens.json: no pointer to it
    r, _ = _quiet(pack, cfg, "web", out, False)
    assert "tokens.json" not in out.read_text(), out.read_text()
    # a confirmed section whose every line is observed: kept, empty, every line counted
    txt = f.read_text().replace("<!-- kit:design:section feel -->", "<!-- kit:design:section feel -->\n\nCalm (observed: PRD).\nQuiet (observed: app).")
    f.write_text(txt)
    confirm(cfg, "feel", "Lan", "2026-12-06")
    r, _ = _quiet(pack, cfg, "web", out, False)
    s = out.read_text()
    assert r["sections"] == ["feel", "thesis", "dos"] and r["observed_dropped"] == 3 + 5 and "Calm (" not in s and "Quiet" not in s, (r, s)
    assert "## " + t(cfg, "context.design.h.feel") in s, s
    # references confirmed: a row with Figma is kept (Screen | Figma | Shows), a row without is dropped
    rows = ("| Screen | App | Route | Figma | Capture | Shows |\n|---|---|---|---|---|---|\n"
            "| Home | web | / | https://www.figma.com/design/K/x?node-id=1-2 | shots/home.png | the list page |\n"
            "| Detail | web | /d |  | shots/detail.png | a record |\n")
    txt = re.sub(r"(<!-- kit:design:section references -->).*?(?=\n## )", lambda m: m.group(1) + "\n\n" + rows, f.read_text(), flags=re.S)
    f.write_text(txt)
    confirm(cfg, "references", "Lan", "2026-12-06")
    r, printed = _quiet(pack, cfg, "web", out, True)
    s = out.read_text()
    assert r["refs_dropped"] == ["Detail"] and "figma.com" in s and ".png" not in s and "shots/" not in s, (r, s)
    assert "| Home | https://www.figma.com/design/K/x?node-id=1-2 | the list page |" in s and "Detail" not in s, s
    assert t(cfg, "context.design.pack.refCols") in s, s
    # CLI: one WARN per left-out section, dropped reference and unresolved token
    _, printed = _quiet(cmd_pack, cfg, argparse.Namespace(app="web", out=str(out), tokens_json=True))
    warns = [x for x in printed.split("\n") if x.startswith("WARN: ")]
    assert len(warns) == len(r["left_out"]) + len(r["observed_items"]) + 2 and sum("Detail" in w for w in warns) == 1 and sum("--a-bg-typo" in w for w in warns) == 1, printed
    assert "tokens.json" in out.read_text() and "NOTE" not in printed, printed
    # app None: cfg unchanged, rules resolved without an app
    r, _ = _quiet(pack, cfg, None, out, False)
    assert r["packed"] and "STY-501" in out.read_text()
    # vi: every text from the locales
    for lang in ("en", "vi"):
        _, printed = _quiet(cmd_pack, dict(cfg, language=lang), argparse.Namespace(app="web", out=str(out), tokens_json=True))
        assert "context.design" not in printed and "context.design" not in out.read_text(), (lang, printed)
    assert t("vi", "context.design.pack.header", date="x") != t("en", "context.design.pack.header", date="x")
    # observed items spanning lines: a list item with its continuation and deeper lines, a paragraph, a heading's subsection
    body = ("- Tables are dense and\n  sorted by date (observed: PRD).\n- Lists are calm.\n- Buttons are flat (observed: app).\n"
            "  - uses --a-num-sp-8 on hover\n- Forms are short.\n\nA paragraph that\nspans lines (observed: brief) and\nends here.\n\n"
            "Kept paragraph.\n\n### Spacing (observed: prototype)\n\nGrid of 8, gutters 24.\n\n- Gap rule inside.\n\n"
            "### Kept heading\n\nKept text.\n<!-- kit:design:section composition -->\nLEAKED unconfirmed composition text\n")
    f.write_text(f.read_text().replace("<!-- kit:design:section patterns -->", "<!-- kit:design:section patterns -->\n\n" + body))
    confirm(cfg, "patterns", "Lan", "2026-12-06")
    r, _ = _quiet(pack, cfg, "web", out, False)
    s = out.read_text()
    assert "patterns" in r["sections"] and r["observed_dropped"] == 7 + 5, r   # + the 5 kit defaults of dos
    for gone in ("Tables are dense", "sorted by", "Buttons are flat", "on hover", "A paragraph that", "ends here", "Spacing",
                 "Grid of 8", "Gap rule", "LEAKED", "--a-num-sp-8"):
        assert gone not in s, (gone, s)
    for kept in ("- Lists are calm.\n- Forms are short.", "Kept paragraph.", "### Kept heading\n\nKept text."):
        assert kept in s, (kept, s)
    # F4: each dropped observed item is named, with its section
    items = [x for x in r["observed_items"] if x[0] == "patterns"]
    assert [x[1][:18] for x in items] == ["- Tables are dense", "- Buttons are flat", "A paragraph that s", "### Spacing (obser"], items
    assert all(len(x[1]) <= 61 for x in r["observed_items"]) and ("feel", "Calm (observed: PRD). Quiet (observed: app).") in r["observed_items"], r
    assert len(r["observed_items"]) == 6 + 5 and r["observed_dropped"] == 7 + 5, r
    rep = pack_report(cfg, r, out)
    named = [x for x in rep if x.startswith("WARN: ") and t(cfg, "context.design.pack.observedItem", sec="patterns", text="").split("{")[0][:20] in x]
    assert sum(1 for x in rep if "patterns" in x and "Tables are dense" in x) == 1 and sum("### Spacing" in x for x in rep) == 1, rep
    assert len([x for x in rep if x.startswith("WARN: ")]) == len(r["left_out"]) + len(r["refs_dropped"]) + len(r["unresolved"]) + 6 + 5, rep
    # references: a non-Figma URL in the Figma cell is dropped; a Markdown link to Figma is kept
    rows2 = ("| Screen | App | Route | Figma | Capture | Shows |\n|---|---|---|---|---|---|\n"
             "| Shot | web | /s | https://cdn.example.com/shots/a.png |  | a shot |\n"
             "| Fake | web | /f | https://figma.com.evil.io/x |  | fake |\n"
             "| Linked | web | /l | [Figma](https://www.figma.com/design/K/y) |  | linked |\n")
    f.write_text(re.sub(r"(<!-- kit:design:confirmed references .*?-->).*?(?=\n## )", lambda m: m.group(1) + "\n\n" + rows2, f.read_text(), flags=re.S))
    r, _ = _quiet(pack, cfg, "web", out, False)
    s = out.read_text()
    assert r["refs_dropped"] == ["Shot", "Fake"] and "cdn.example.com" not in s and "evil" not in s and "| Linked |" in s, (r, s)
    # nothing confirmed any more: the earlier packed copy is removed (a file that is not ours is kept)
    f.write_text(re.sub(r"<!-- kit:design:confirmed .*?-->\n", "", f.read_text()))
    assert out.exists()
    _, printed = _quiet(cmd_pack, cfg, argparse.Namespace(app="web", out=str(out), tokens_json=False))
    assert not out.exists() and str(out) in printed.strip().split("\n")[-1] and printed.strip().split("\n")[-1].startswith("NOTE: "), printed
    out.write_text("# Someone else's DESIGN.md\n")
    r, _ = _quiet(pack, cfg, "web", out, False)
    assert r["packed"] is False and out.read_text() == "# Someone else's DESIGN.md\n"
    out.unlink()
    # nothing confirmed through the CLI: a NOTE, no file
    out2 = d / "pkg2" / "DESIGN.md"
    _, printed = _quiet(cmd_pack, cfg, argparse.Namespace(app="web", out=str(out2), tokens_json=False))
    assert printed.strip().split("\n")[-1] == "NOTE: " + t(cfg, "context.design.pack.nothing") and not out2.exists(), printed
    # the index of the app's own profile only, with must rules of that app
    (d / "ds" / "mob").mkdir()
    (d / "ds" / "mob" / "ds.json").write_text(json.dumps({"name": "mob", "label": "Acme Mobile", "tokens": {"roles": {"fg": "--m-fg-"}}}))
    (d / "kit.config.json").write_text(json.dumps({"ds": "ds/acme", "apps": [{"id": "web", "path": "apps/web"}, {"id": "mob", "path": "apps/mob", "ds": "ds/mob"}]}))
    cm = load(d)
    confirm(cm, "dos", "Lan", "2026-12-06")
    _quiet(pack, cm, "mob", out, False)
    s = out.read_text()
    assert "--m-fg-" in s and "--a-bg-" not in s and "STY-501" not in s and "### " not in s, s
    _quiet(pack, cm, "web", out, False)
    s = out.read_text()
    assert "--a-bg-" in s and "--m-fg-" not in s and "STY-501" in s, s
    shutil.rmtree(d, ignore_errors=True)


def main():
    if "--selftest" in sys.argv:
        selftest()
        return
    ap = argparse.ArgumentParser(description="DESIGN.md: look and feel of the product for the agents.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init", help="write DESIGN.md when it is missing")
    sub.add_parser("update", help="rewrite the generated index between the markers")
    sub.add_parser("check", help="report problems of DESIGN.md (exit 1 on an error)")
    c = sub.add_parser("confirm", help="record that a human confirmed a section")
    c.add_argument("key", choices=KEYS)
    c.add_argument("--by", required=True, help="name of the person who confirms")
    c.add_argument("--on", help="date YYYY-MM-DD (default: today)")
    d = sub.add_parser("draft", help="print the material to draft DESIGN.md from (writes nothing)")
    d.add_argument("--json", action="store_true", help="JSON instead of Markdown")
    k = sub.add_parser("pack", help="write the self-contained DESIGN.md of a handoff package (confirmed sections only)")
    k.add_argument("--app", help="app id of the package (default: the project as a whole)")
    k.add_argument("--out", required=True, help="file to write")
    k.add_argument("--tokens-json", action="store_true", help="the package has tokens.json: point the token prefixes to it")
    a = ap.parse_args()
    cfg = load()
    {"init": cmd_init, "update": cmd_update, "check": cmd_check, "confirm": cmd_confirm, "draft": cmd_draft,
     "pack": cmd_pack}[a.cmd](cfg, a)


if __name__ == "__main__":
    main()
