#!/usr/bin/env python3
"""DESIGN.md: the project-root file that tells a designer's or developer's agent how this product should look and feel.

Commands:
  design.py init      Write DESIGN.md (<paths.design>) with its sections and generated index, in the project language.
                      Never overwrites: an existing file is kept.
  design.py update    Rewrite the generated index between <!-- kit:design:begin --> and <!-- kit:design:end -->
                      from the DS profile(s), catalogue and rules. Nothing else in the file changes. Idempotent.
                      No markers: ERROR (exit 1), add the two marker lines first.
  design.py --selftest

The file never holds token values: token names and prefixes only. Never commits, pushes or sends anything.
"""
import argparse
import contextlib
import io
import json
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[2]
sys.path.insert(0, str(KIT / "scripts"))
sys.path.insert(0, str(KIT / "skills" / "document" / "scripts"))
import kitconf  # noqa: E402
from kitconf import load, t  # noqa: E402
import catalog  # noqa: E402
import rules as rules_mod  # noqa: E402

KEYS = ("feel", "thesis", "composition", "patterns", "beyond", "dos", "references")
BEGIN, END = "<!-- kit:design:begin -->", "<!-- kit:design:end -->"
PROMPT = "<!-- fill:"
ANCHOR = re.compile(r"^<!-- kit:design:section (\w+) -->\s*$")
CONFIRM = re.compile(r"^<!-- kit:design:confirmed (\w+) by (.+?) on (\S+) -->\s*$")
OBSERVED = re.compile(r"\(observed:")


def die(msg):
    print("ERROR: " + msg)
    sys.exit(1)


def design_path(cfg):
    return Path(cfg["_root"]) / cfg["paths"]["design"]


def index_block(cfg):
    """Markdown between the markers: per DS profile the token role and scale prefixes, components, patterns and the must
    rules, then the files to read for details. Names only, never a value."""
    profs = kitconf.profiles(cfg) or {None: []}
    try:
        rules, _errs = rules_mod.load_rules(cfg)
    except Exception:   # a broken rule file is reported by rules.py check, not here
        rules = []
    out = []
    for rel, apps in profs.items():
        ds, ddir = kitconf.read_profile(cfg["_root"], rel) if rel else (None, None)
        if len(profs) > 1:
            out += ["### " + ((ds or {}).get("label") or rel or "—"), ""]
        if ds is None and rel:
            out += [t(cfg, "context.design.idx.none"), ""]
        tk = (ds or {}).get("tokens") or {}
        for key, title in (("roles", "context.design.idx.roles"), ("scale", "context.design.idx.scale")):
            if tk.get(key):
                out += [t(cfg, title)] + ["- %s: %s*" % (n, pre) for n, pre in tk[key].items()] + [""]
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
        out.append(t(cfg, "context.design.idx.details"))
        if ds is not None:
            out += [t(cfg, "context.design.idx.detailsDs", ds=rel),
                    t(cfg, "context.design.idx.detailsCatalog", ds=rel, catalog=ds.get("catalog") or "catalog.md")]
        out += [t(cfg, "context.design.idx.detailsRules"), ""]
    return "\n".join(out).strip("\n")


def skeleton(cfg):
    """DESIGN.md of a new project: title, intro, the seven sections with their anchors and prompts, the generated index."""
    L = [t(cfg, "context.design.title"), "", t(cfg, "context.design.intro"), ""]
    for k in KEYS:
        fill = t(cfg, "context.design.fill." + k, cols=t(cfg, "context.design.refCols")) if k == "references" else t(cfg, "context.design.fill." + k)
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


def cmd_init(cfg, a):
    init(cfg)


def cmd_update(cfg, a):
    sys.exit(update(cfg))


def selftest():
    import shutil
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
    cfg = load(d)
    init(cfg)
    s = design_path(cfg).read_text()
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
    update(cfg)
    s3 = design_path(cfg).read_text()
    assert "stale line" not in s3 and "## Edited" in s3 and "Note above." in s3 and set(parse(s3)) == set(KEYS)
    update(cfg)
    assert design_path(cfg).read_text() == s3   # idempotent
    design_path(cfg).write_text("# Mine\n")
    rc = update(cfg)
    assert rc == 1 and design_path(cfg).read_text() == "# Mine\n"
    # confirm line, observed marks, a "## " inside a section body, text after the last section
    s4 = s.replace("<!-- kit:design:section thesis -->", "<!-- kit:design:section thesis -->\n<!-- kit:design:confirmed thesis by Mai Tran on 2026-12-06 -->")
    s4 = s4.replace("<!-- kit:design:section dos -->", "<!-- kit:design:section dos -->\n\nOne primary button per view (observed: PRD).\n\n## Sub heading\n\nMore (observed: app).")
    p4 = parse(s4)
    assert p4["thesis"]["confirmed"] == {"by": "Mai Tran", "on": "2026-12-06"} and p4["feel"]["confirmed"] is None, p4["thesis"]
    assert p4["dos"]["observed"] == 2 and "## Sub heading" in p4["dos"]["body"] and p4["references"]["body"].count("|") >= 7, p4["dos"]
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
    print("design.py selftest OK")


def main():
    if "--selftest" in sys.argv:
        selftest()
        return
    ap = argparse.ArgumentParser(description="DESIGN.md: look and feel of the product for the agents.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init", help="write DESIGN.md when it is missing")
    sub.add_parser("update", help="rewrite the generated index between the markers")
    a = ap.parse_args()
    cfg = load()
    {"init": cmd_init, "update": cmd_update}[a.cmd](cfg, a)


if __name__ == "__main__":
    main()
