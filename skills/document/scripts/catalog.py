#!/usr/bin/env python3
"""Machine-readable component catalogue: catalog.json next to catalog.md in the DS profile.

catalog.md stays the human source for classes, variants, states, tokens and components.map ('- Use:' and '- Avoid:'
lines of a component, items split by " | ", become its usage rules). catalog.json adds
what agents need to act safely and keeps the fields people maintain: Figma mapping, status (active, experimental,
deprecated with a replacement), usage rules and accessibility notes. Rebuilding never drops those fields.

Commands:
  catalog.py build                 Parse catalog.md (+ components.map) into catalog.json, keeping maintained fields.
  catalog.py check                 Every class exists in the DS CSS bundle, every token is defined, deprecated
                                   components name an existing replacement, ids are unique. Exit 1 on error.
  catalog.py find <words>          Components and page patterns whose name, class, code names or usage match (for agents).
  catalog.py patterns              Page patterns and templates (master-detail, split layouts, list pages…): the
                                   '## Patterns' section of catalog.md ('### <Name>' with '- Class:', '- Use:') and
                                   ds.json > patterns ([{"name", "classes", "use"}]). Works without catalog.json.
  catalog.py show <id|.class>      Print one component (or page pattern) as JSON.
  catalog.py by-figma <key|node|name>
                                   The component a Figma instance maps to (catalog.json > figma): its component key, then
                                   its node id (1-2 and 1:2 are the same), then its component name (case-insensitive).
                                   Prints it as JSON (a deprecated one with its status and replacement) or says none maps.
  catalog.py deviations [words]    Intentional deviations, "needs design confirmation" and "proposal" items of the DS
                                   (ds.json > deviations: a list, or a JSON file in the profile holding one; each
                                   {"component", "kind", "text", "where"?}); words filter by component or text.
  catalog.py set <id> [--status active|experimental|deprecated] [--replaced-by <id>] [--reason "..."]
                      [--figma-component "Button"] [--figma-key <key>] [--figma-node <node id>]
                      [--use "..."] [--avoid "..."] [--a11y "..."]
  catalog.py scan --app <id>       Count component classes used in an app and list deprecated ones still in use
                                   (catalogue of the app's own DS profile when kit.config.json > apps[].ds is set).

  catalog.py export-code-connect --out <dir> [--stack react|vue|html|all] [--app <id>] [--import-from <specifier>] [--force]
                                   Write Code Connect files from catalog.json > figma and ds.json > figma.libraries[].fileKey:
                                   react/ and vue/ <Component>.figma.ts templates (no property mapping), html/ snippets and
                                   INDEX.md; UNMAPPED.md lists what has no mapping (a stack skipped for want of an import
                                   specifier counts once too). Existing component files stay unless --force; UNMAPPED.md and
                                   html/INDEX.md are generated lists and always rewritten (hand edits there are lost).
                                   Never calls Figma and never publishes.

Runs from a project (kit.config.json > ds) or with --ds <profile folder>. Never commits or sends anything.
"""
import argparse
import json
import os
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import quote

KIT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KIT / "scripts"))
from kitconf import load, app as app_cfg, DS_DEFAULTS, _merge, css_load, t  # noqa: E402
from rules import ascii_fold  # noqa: E402

SCHEMA = "kit-catalog/1"
STATUSES = ("active", "experimental", "deprecated")
MAINTAINED = ("figma", "status", "replacedBy", "reason", "usage", "a11y")
FIELD = re.compile(r"^- (Class|Variants|States|Source|Notes|Structure|Tokens|Use|Avoid):\s*(.*)$")
PATTERN_SECTIONS = ("patterns", "page patterns", "page templates", "templates")
TICK = re.compile(r"`([^`]+)`")
EXT_SCAN = {".html", ".htm", ".tsx", ".jsx", ".ts", ".js", ".vue", ".css"}


def die(msg):
    print("ERROR: " + msg)
    sys.exit(1)


def profile(a):
    if a.ds:
        d = Path(a.ds).resolve()
        f = d / "ds.json"
        if not f.is_file():
            die("ds.json not found in %s" % d)
        ds = _merge(DS_DEFAULTS, json.loads(f.read_text(encoding="utf-8")))
        return {"_ds": ds, "_ds_dir": str(d), "_root": str(d)}, d
    cfg = load(app=getattr(a, "app", None))  # scan --app: the app's own DS profile (apps[].ds)
    if not cfg["_ds"]:
        die("no DS profile linked (kit.config.json > ds)")
    return cfg, Path(cfg["_ds_dir"])


def slug(s):
    """Ids keep letters of any language readable: diacritics folded (Trang danh sách -> trang-danh-sach)."""
    return re.sub(r"[^a-z0-9]+", "-", ascii_fold(s).lower()).strip("-")


def split_top(s):
    out, depth, cur = [], 0, ""
    for ch in s:
        depth += ch == "("
        depth -= ch == ")"
        if ch == "," and depth == 0:
            out.append(cur.strip()); cur = ""
        else:
            cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def parse_variants(text, base):
    out = []
    if text.strip() in ("", "—", "-"):
        return out
    for item in split_top(text):
        default = "(default)" in item
        m = TICK.search(item)
        if m and m.group(1).startswith("--"):
            name = m.group(1)[2:]
            out.append({"name": name, "class": (base + m.group(1)) if base else None, "default": default})
        else:
            name = re.sub(r"\(.*?\)", "", item).strip(" `")
            note = re.search(r"\((?!default)(.*?)\)", item)
            v = {"name": name, "class": None, "default": default}
            if note:
                v["note"] = note.group(1)
            out.append(v)
    return out


def parse_map(lines):
    """Rows of the components.map table: {class: {"react", "vue", "kind"}}. Columns are found by their header (React, Vue,
    Kind) when it names them, so a profile may add columns (usage counts…); else class | react | vue | kind."""
    rows, col = {}, {"react": 1, "vue": 2, "kind": 3}
    for ln in lines:
        cells = [c.strip() for c in ln.strip().strip("|").split("|")]
        heads = {c.lower(): i for i, c in enumerate(cells)}
        if not cells[0].startswith("`.") and {"react", "vue"} & set(heads):
            col = {k: heads.get(k) for k in ("react", "vue", "kind")}
            continue
        if len(cells) < 3 or not cells[0].startswith("`."):
            continue
        cls = cells[0].strip("`").lstrip(".")
        rows[cls] = {k: cells[i] if i is not None and i < len(cells) else "" for k, i in col.items()}
    return rows


def parse_patterns(md):
    """Page patterns of catalog.md: '### <Name>' entries under a '## Patterns' (or 'Page patterns', 'Templates') heading."""
    out, cur, on = [], None, False
    for ln in md.splitlines():
        if ln.startswith("## "):
            on, cur = ln[3:].strip().lower() in PATTERN_SECTIONS, None
            continue
        if not on:
            continue
        if ln.startswith("### "):
            cur = {"id": slug(ln[4:].strip()), "name": ln[4:].strip(), "classes": [], "use": "", "structure": "", "notes": "",
                   "source": "catalog.md"}
            out.append(cur)
            continue
        m = FIELD.match(ln)
        if cur is not None and m:
            k, v = m.group(1).lower(), m.group(2).strip()
            if k == "class":
                cur["classes"] = [x.lstrip(".") for x in TICK.findall(v) if x.startswith(".")]
            elif k in ("use", "structure", "notes"):
                cur[k] = v
    return out


def ds_patterns(ds):
    """ds.json > patterns: [{"name", "classes" (or "class"), "use", "structure"}], for profiles built by a project script."""
    out = []
    for p in (ds or {}).get("patterns") or []:
        if not isinstance(p, dict) or not p.get("name"):
            continue
        cls = p.get("classes") or ([p["class"]] if p.get("class") else [])
        out.append({"id": slug(p["name"]), "name": p["name"], "classes": [c.lstrip(".") for c in cls], "use": p.get("use", ""),
                    "structure": p.get("structure", ""), "notes": p.get("notes", ""), "source": "ds.json"})
    return out


def all_patterns(ds, md):
    """Patterns of catalog.md, then those of ds.json not already listed (same id)."""
    out = parse_patterns(md)
    ids = {p["id"] for p in out}
    return out + [p for p in ds_patterns(ds) if p["id"] not in ids]


def parse_catalog(md):
    lines = md.splitlines()
    comps, cur, section = [], None, None
    map_lines, in_map = [], False
    for ln in lines:
        if ln.startswith("## "):
            section = ln[3:].strip().lower()
            in_map = section.startswith("components.map")
            cur = None
            continue
        if in_map:
            map_lines.append(ln)
            continue
        if section != "components":
            continue
        if ln.startswith("### "):
            cur = {"name": ln[4:].strip(), "_fields": {}}
            comps.append(cur)
            continue
        m = FIELD.match(ln)
        if cur is not None and m:
            cur["_fields"][m.group(1).lower()] = m.group(2).strip()
    cmap = parse_map(map_lines)
    out = []
    for c in comps:
        f = c["_fields"]
        classes = [x.lstrip(".") for x in TICK.findall(f.get("class", "")) if x.startswith(".")]
        base = classes[0] if classes else None
        states = [] if f.get("states", "—").strip() in ("—", "-", "") else [s.strip() for s in split_top(f["states"])]
        src = (f.get("source") or "").split("(")[0].strip() or "unknown"
        m = cmap.get(base or "", {})
        notes = f.get("notes", "")
        out.append({
            "id": slug(c["name"]), "name": c["name"], "class": base, "classes": classes,
            "variants": parse_variants(f.get("variants", ""), base), "states": states, "source": src,
            "structure": f.get("structure", ""), "notes": notes,
            "tokens": TICK.findall(f.get("tokens", "")),
            "code": {"html": ("." + base) if base else "", "react": m.get("react", ""), "vue": m.get("vue", "")},
            "figma": {"component": "", "key": "", "node": ""},
            "status": "active", "replacedBy": None, "reason": "",
            "usage": {"use": [x.strip() for x in f.get("use", "").split(" | ") if x.strip()],
                      "avoid": [x.strip() for x in f.get("avoid", "").split(" | ") if x.strip()]},
            "a11y": [s.strip() for s in re.split(r"(?<=\.)\s+", notes) if re.search(r"aria|touch target|label|focus|contrast|keyboard", s, re.I)],
        })
    return out


def cat_path(cfg, d):
    return d / (cfg["_ds"].get("catalog_json") or "catalog.json")


def read_cat(cfg, d):
    p = cat_path(cfg, d)
    if not p.is_file():
        die("%s not found: run build first" % p.name)
    return json.loads(p.read_text(encoding="utf-8"))


def write_cat(cfg, d, data):
    cat_path(cfg, d).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def cmd_build(cfg, d, a):
    md = d / (cfg["_ds"].get("catalog") or "catalog.md")
    if not md.is_file():
        die("%s not found in the DS profile" % md.name)
    text = md.read_text(encoding="utf-8")
    comps, pats = parse_catalog(text), all_patterns(cfg["_ds"], text)
    if not comps and not pats:
        die("no components found: catalog.md needs a '## Components' section with '### <Name>' entries and '- Class:' lines")
    old = {}
    p = cat_path(cfg, d)
    if p.is_file():
        old = {c["id"]: c for c in json.loads(p.read_text(encoding="utf-8")).get("components", [])}
    kept = set()
    for c in comps:
        o = old.get(c["id"])
        if o:
            for k in MAINTAINED:
                if k in o and o[k] not in (None, "", [], {}, {"component": "", "key": "", "node": ""}, {"use": [], "avoid": []}) and o[k] != c.get(k):
                    c[k] = o[k]
                    kept.add(c["id"])
    gone = sorted(set(old) - {c["id"] for c in comps})
    ds = cfg["_ds"]
    data = {"$schema": SCHEMA, "ds": ds.get("name") or "", "label": ds.get("label") or "", "version": ds.get("version", ""),
            "prefix": ds["tokens"]["prefix"], "generatedFrom": md.name, "components": comps, "patterns": pats}
    write_cat(cfg, d, data)
    print("Wrote %s: %d components, %d page patterns; maintained fields kept for %d" % (p.name, len(comps), len(pats), len(kept))
          + (" (%s)" % ", ".join(sorted(kept)) if kept else ""))
    if not pats:
        print("NOTE: no page patterns (catalog.md '## Patterns' or ds.json > patterns): define and prototype cannot see "
              "list-detail, split or other page layouts the DS has")
    for g in gone:
        print("WARN: %s was in catalog.json but is no longer in catalog.md (its maintained fields are dropped)" % g)
    missing = [c["id"] for c in comps if not c["class"]]
    if missing:
        print("WARN: no class for: " + ", ".join(missing))


def defined(cfg, d):
    b = cfg["_ds"]["css"]["bundle"]
    if not b or "://" in b:
        return None, None
    p = d / b
    if not p.is_file():
        return None, None
    css = p.read_text(encoding="utf-8")
    return set(re.findall(r"\.(-?[a-zA-Z_][\w-]*)", css)), set(re.findall(r"(--[\w-]+)\s*:", css))


def cmd_check(cfg, d, a):
    data = read_cat(cfg, d)
    errs, warns = [], []
    if data.get("$schema") != SCHEMA:
        errs.append("$schema must be %s" % SCHEMA)
    classes, tokens = defined(cfg, d)
    if classes is None:
        warns.append("CSS bundle not readable: class and token checks skipped")
    ids = [c.get("id") for c in data.get("components", [])]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        errs.append("duplicate ids: " + ", ".join(dup))
    for c in data.get("components", []):
        i = c.get("id")
        if c.get("status") not in STATUSES:
            errs.append("%s: status must be one of %s" % (i, ", ".join(STATUSES)))
        if c.get("status") == "deprecated":
            if not c.get("replacedBy"):
                errs.append("%s: deprecated without replacedBy" % i)
            elif c["replacedBy"] not in ids:
                errs.append("%s: replacedBy %s is not a component" % (i, c["replacedBy"]))
            if not c.get("reason"):
                warns.append("%s: deprecated without a reason" % i)
        if classes is not None:
            for cl in c.get("classes") or []:
                if cl not in classes:
                    errs.append("%s: class .%s is not in the DS CSS" % (i, cl))
            for v in c.get("variants") or []:
                if v.get("class") and v["class"] not in classes:
                    errs.append("%s: variant class .%s is not in the DS CSS" % (i, v["class"]))
            for tk in c.get("tokens") or []:
                if tk not in tokens:
                    errs.append("%s: token %s is not defined in the DS CSS" % (i, tk))
        if not (c.get("code") or {}).get("react") and not (c.get("code") or {}).get("vue"):
            warns.append("%s: no React or Vue mapping in components.map" % i)
    for pt in data.get("patterns") or []:
        if classes is not None:
            for cl in pt.get("classes") or []:
                if cl not in classes:
                    errs.append("pattern %s: class .%s is not in the DS CSS" % (pt.get("id"), cl))
    for w in warns:
        print("WARN:", w)
    for e in errs:
        print("ERROR:", e)
    print("Catalog OK (%d components)" % len(ids) if not errs else "%d error(s)" % len(errs))
    sys.exit(1 if errs else 0)


def from_sources(cfg, d):
    """catalog.json content read from catalog.md and ds.json when there is no catalog.json (profiles built by a project
    script). A catalog.md with no '## Components' section gives one entry per components.map row."""
    md = d / (cfg["_ds"].get("catalog") or "catalog.md")
    text = md.read_text(encoding="utf-8") if md.is_file() else ""
    comps = parse_catalog(text)
    if not comps:
        lines = text.splitlines()
        start = next((i for i, ln in enumerate(lines) if ln.lower().startswith("## components.map")), len(lines))
        end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
        for cls, m in parse_map(lines[start + 1:end]).items():
            comps.append({"id": slug(cls), "name": m["vue"].strip("`<>/ ") or m["react"].strip("`<>/ ") or cls, "class": cls,
                          "classes": [cls], "structure": "", "status": "active", "replacedBy": None,
                          "code": {"html": "." + cls, "react": m["react"], "vue": m["vue"]}, "usage": {"use": [], "avoid": []}})
    return {"components": comps, "patterns": all_patterns(cfg["_ds"], text)}


def cmd_find(cfg, d, a):
    words = [w.lower() for w in a.words]
    data = load_any(cfg, d)
    hits = []
    for c in data["components"]:
        hay = " ".join([c["id"], c["name"], c.get("class") or "", c["code"].get("react", ""), c["code"].get("vue", ""),
                        c.get("structure", ""), " ".join((c.get("usage") or {}).get("use", []))]).lower()
        score = sum(3 if re.search(r"\b%s(?:s|es)?\b" % re.escape(w), hay) else (1 if re.search(r"\b%s" % re.escape(w), hay) else 0) for w in words)
        if score:
            hits.append((score, c))
    for _, c in sorted(hits, key=lambda x: (-x[0], x[1]["name"])):
        flag = " [DEPRECATED → %s]" % c["replacedBy"] if c["status"] == "deprecated" else (" [experimental]" if c["status"] == "experimental" else "")
        code = ("react: " + c["code"]["react"][:30]) if c["code"].get("react") else ("vue: " + c["code"].get("vue", "")[:30]) if c["code"].get("vue") else ""
        print("%-20s .%-22s %-37s%s" % (c["id"], c.get("class") or "-", code, flag))
        u = c.get("usage") or {}
        if u.get("use") or u.get("avoid"):  # usage rules travel with the hit, so the variant is chosen from them
            print("%22s use: %s" % ("", " | ".join(u.get("use") or []) or "-"))
            if u.get("avoid"):
                print("%22s avoid: %s" % ("", " | ".join(u["avoid"])))
    for pt in data.get("patterns") or []:
        hay = " ".join([pt["id"], pt["name"], " ".join(pt.get("classes") or []), pt.get("use", ""), pt.get("structure", "")]).lower()
        if any(re.search(r"\b%s" % re.escape(w), hay) for w in words):
            hits.append((0, pt))
            print("%-20s .%-22s [page pattern] %s" % (pt["id"], (pt.get("classes") or ["-"])[0], pt.get("use", "")[:60]))
    if not hits:
        print("No component or page pattern matches. Not in the DS → prototype component gate.")


def cmd_patterns(cfg, d, a):
    p = cat_path(cfg, d)
    if p.is_file():
        pats = json.loads(p.read_text(encoding="utf-8")).get("patterns")
    else:
        pats = None
    if pats is None:  # no catalog.json, or one built before patterns: read the sources
        md = d / (cfg["_ds"].get("catalog") or "catalog.md")
        pats = all_patterns(cfg["_ds"], md.read_text(encoding="utf-8") if md.is_file() else "")
    for pt in pats:
        print("%-22s %-34s %s" % (pt["id"], " ".join("." + c for c in pt.get("classes") or []) or "-", pt.get("use") or pt.get("structure") or ""))
    if not pats:
        print("No page patterns listed (catalog.md '## Patterns' or ds.json > patterns). Search the DS CSS and library before "
              "calling a page layout missing.")


def load_any(cfg, d):
    """catalog.json, or the same content read from catalog.md and ds.json when there is none (with a NOTE)."""
    if cat_path(cfg, d).is_file():
        return read_cat(cfg, d)
    print("NOTE: no %s: read catalog.md and ds.json > patterns (catalog.py build writes the full catalogue)"
          % cat_path(cfg, d).name)
    return from_sources(cfg, d)


def cmd_show(cfg, d, a):
    data = load_any(cfg, d)
    key = a.id.lstrip(".")
    for c in data["components"]:
        if c["id"] == a.id or c.get("class") == key:
            print(json.dumps(c, ensure_ascii=False, indent=2))
            return
    for pt in data.get("patterns") or []:
        if pt["id"] == a.id:
            print(json.dumps(pt, ensure_ascii=False, indent=2))
            return
    die("component %s not found" % a.id)


def node_id(s):
    """A Figma node id written with '-' (URL) or ':' (API) compares as the same id."""
    return str(s or "").strip().replace("-", ":")


def by_figma(data, q):
    """The component whose figma.key equals q, else figma.node (1-2 = 1:2), else figma.component (trimmed, case-insensitive).
    An empty query or an empty field never matches. Names and ids only: no Figma value (colour, size, font) is read."""
    q = (q or "").strip()
    if not q:
        return None
    comps = data.get("components") or []
    fig = [(c, c.get("figma") or {}) for c in comps]
    tests = (lambda f: str(f.get("key") or "").strip() == q,
             lambda f: node_id(f.get("node")) == node_id(q),
             lambda f: str(f.get("component") or "").strip().lower() == q.lower())
    for t in tests:
        for c, f in fig:
            if t(f):
                return c
    return None


def cmd_by_figma(cfg, d, a):
    c = by_figma(load_any(cfg, d), a.query)
    if c:
        print(json.dumps(c, ensure_ascii=False, indent=2))
    else:
        print('No component maps to "%s" (catalog.json > figma): use the build ladder.' % a.query)


KINDS = ("intentional", "confirm", "proposal")


def deviations(cfg, d):
    """ds.json > deviations: [{component, kind (intentional | confirm | proposal), text, where?}], inline or a JSON file
    (relative to the profile) holding that list."""
    v = (cfg["_ds"] or {}).get("deviations") or []
    if isinstance(v, str):
        p = d / v
        if not p.is_file():
            die("ds.json > deviations names %s, which is not in the profile" % v)
        v = json.loads(p.read_text(encoding="utf-8"))
        v = v.get("deviations", []) if isinstance(v, dict) else v
    return [x for x in v if isinstance(x, dict) and x.get("text")]


def cmd_deviations(cfg, d, a):
    words = [w.lower() for w in a.words]
    items = [x for x in deviations(cfg, d)
             if all(w in ("%s %s" % (x.get("component", ""), x.get("text", ""))).lower() for w in words)]
    for x in items:
        print("%-24s %-12s %s%s" % (x.get("component") or "-", x.get("kind") or "intentional", x["text"][:160],
                                    "  (%s)" % x["where"] if x.get("where") else ""))
    if not items:
        print("No recorded deviation%s (ds.json > deviations)." % (" matches" if words else ""))


def cmd_set(cfg, d, a):
    data = read_cat(cfg, d)
    ids = [c["id"] for c in data["components"]]
    c = next((x for x in data["components"] if x["id"] == a.id), None)
    if not c:
        die("component %s not found" % a.id)
    if a.status:
        if a.status not in STATUSES:
            die("status must be one of %s" % ", ".join(STATUSES))
        if a.status == "deprecated" and not (a.replaced_by or c.get("replacedBy")):
            die("deprecated needs --replaced-by <id>")
        c["status"] = a.status
        if a.status != "deprecated":
            c["replacedBy"] = None
    if a.replaced_by:
        if a.replaced_by not in ids or a.replaced_by == a.id:
            die("--replaced-by must be another component id")
        c["replacedBy"] = a.replaced_by
    if a.reason:
        c["reason"] = a.reason
    for k, v in (("component", a.figma_component), ("key", a.figma_key), ("node", a.figma_node)):
        if v is not None:
            c["figma"][k] = v
    if a.use:
        c["usage"]["use"].append(a.use)
    if a.avoid:
        c["usage"]["avoid"].append(a.avoid)
    if a.a11y:
        c["a11y"].append(a.a11y)
    write_cat(cfg, d, data)
    print("Updated %s" % a.id)


def is_ds_copy(cfg, app, f):
    ds = cfg.get("_ds") or {}
    b = (ds.get("css") or {}).get("bundle")
    if b and "://" not in b and f.name == Path(b).name:
        return True
    lp = css_load(cfg, app.get("id"))["linkPath"]
    return bool(lp) and f.resolve() == (Path(cfg["_root"]) / app["path"] / lp).resolve()


def strip_ds(cfg, text):
    """Text without the embedded DS CSS: the region between ds.json > css.marker and <style id="<css.styleBlocks>…">."""
    css = ((cfg.get("_ds") or {}).get("css") or {})
    mk = css.get("marker") or {"begin": "@ds:begin", "end": "@ds:end"}
    text = re.sub(r"/\*\s*%s[^*]*\*/.*?/\*\s*%s[^*]*\*/" % (re.escape(mk["begin"]), re.escape(mk["end"])), " ", text, flags=re.S)
    if css.get("styleBlocks"):
        text = re.sub(r"<style[^>]*\bid\s*=\s*[\"']%s[^\"']*[\"'][^>]*>.*?</style>" % re.escape(css["styleBlocks"]), " ", text, flags=re.S | re.I)
    return text


def cmd_scan(cfg, d, a):
    if "apps" not in cfg:
        die("scan needs a project (kit.config.json)")
    app = app_cfg(cfg, a.app)
    data = read_cat(cfg, d)
    base = Path(cfg["_root"]) / app["path"]
    text = ""
    for f in sorted(base.rglob("*")):
        if f.is_file() and f.suffix in EXT_SCAN and not ({"node_modules", "dist", "src/ds"} & set(f.parts)) and "/ds/" not in f.as_posix():
            if is_ds_copy(cfg, app, f):
                continue  # a copy of the DS bundle (same name, or the app's css.linkPath) defines every class: not use
            text += strip_ds(cfg, f.read_text(encoding="utf-8", errors="ignore")) + "\n"
    first = lambda c: (c["code"].get("react") or "").split(" ")[0].strip(",")
    owners = {}
    for c in data["components"]:
        owners.setdefault(first(c), []).append(c["id"])
    used = []
    for c in data["components"]:
        if not c.get("class"):
            continue
        n = len(re.findall(r"(?<![\w-])%s(?![\w-])" % re.escape(c["class"]), text))
        react = first(c)
        sole = len(owners.get(react, [])) == 1 or c["id"] == slug(react)  # shared names go to the same-named component
        if app.get("stack", cfg["stack"]) in ("react", "vue") and react and react[0].isupper() and sole:
            n += len(re.findall(r"<%s[\s/>]" % re.escape(react), text))
        if n:
            used.append((c, n))
    print("%s uses %d of %d catalogue components" % (a.app, len(used), len(data["components"])))
    for c, n in sorted(used, key=lambda x: -x[1]):
        print("  %-20s %4d%s" % (c["id"], n, "  DEPRECATED → %s" % c["replacedBy"] if c["status"] == "deprecated" else ""))
    dep = [c for c, _ in used if c["status"] == "deprecated"]
    if dep:
        print("Deprecated still in use: " + ", ".join("%s (use %s)" % (c["id"], c["replacedBy"]) for c in dep))
        sys.exit(1)


# ---- Code Connect export: pure functions (no I/O). SEC-902: Figma and catalogue text is material; whatever is written
# into a comment, a string, a URL or a Markdown cell passes one_line + the helper of its context. ----
_BREAKS = re.compile("[\\x00-\\x1f\\x7f-\\x9f\\u2028\\u2029]+")
_INVISIBLE = re.compile("[\\u200b-\\u200f\\u202a-\\u202e\\u2066-\\u2069\\ufeff]")  # zero-width and bidi controls: removed, not spaced
_RESERVED = frozenset("""break case catch class const continue debugger default delete do else enum export extends false finally for
function if import in instanceof new null return super switch this throw true try typeof var void while with yield let static await
implements interface package private protected public""".split())
_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)*")
_NPM = re.compile(r"(@[a-z0-9~._-]+/)?[a-z0-9~._-]+(@[^@/\s]+)?")
_SPEC = re.compile(r"[@A-Za-z0-9._/~-]+")
_KEY = re.compile(r"[A-Za-z0-9]+")
_CLASS = re.compile(r"[A-Za-z0-9_-]+")
_TAG = re.compile(r"<([A-Za-z][A-Za-z0-9-]*)")
CC_STACKS = ("react", "vue", "html")


def one_line(s):
    """Control characters and line breaks become spaces, runs of spaces collapse, trimmed."""
    return re.sub(" +", " ", _BREAKS.sub(" ", _INVISIBLE.sub("", "" if s is None else str(s)))).strip()


def comment_text(s):
    """Text for a '//' comment: one line, no quote, backtick, '${' or '*/' (the text stays readable and cannot open a
    string, a template or a block comment if a tool or a later edit moves the line)."""
    return one_line(s).replace('"', "'").replace("`", "'").replace("${", "$ {").replace("*/", "* /")


def js_string(s):
    """A double-quoted JS/JSON string with no raw quote, backslash, line break, '<', '>', backtick or '$'."""
    out = json.dumps(one_line(s))
    for ch, esc in (("<", "\\u003c"), (">", "\\u003e"), ("`", "\\u0060"), ("$", "\\u0024")):
        out = out.replace(ch, esc)
    return out


def md_cell(s):
    """Text for a Markdown table cell: one line, markup characters and the cell separator escaped."""
    return re.sub(r"([\\`|<>\[\]*_])", r"\\\1", one_line(s))


def code_name(raw):
    """The component name inside a catalogue code cell (`<Button>` -> Button), or None when it is not an identifier or its first
    segment is a reserved word (`class`; `Form.class` is a property access and stays)."""
    if not isinstance(raw, str):
        return None
    name = raw.strip(" \t\r\n`<>/")
    return name if _NAME.fullmatch(name) and name.split(".")[0] not in _RESERVED else None


def file_stem(name):
    return name.replace(".", "-")


def npm_specifier(pkg):
    """npm name of components.vue.package (version removed, scope kept); None for a folder path."""
    if not isinstance(pkg, str) or pkg.startswith((".", "/")) or not _NPM.fullmatch(pkg):
        return None
    m = _NPM.fullmatch(pkg)
    return pkg[:m.start(2)] if m.group(2) else pkg


def file_key(ds):
    """fileKey of the first web library (no platform counts as web); None unless it is a plain key."""
    libs = ((ds or {}).get("figma") or {}).get("libraries") or []
    for lib in libs:
        if isinstance(lib, dict) and (lib.get("platform") or "web") == "web":
            k = lib.get("fileKey")
            return k if isinstance(k, str) and _KEY.fullmatch(k) else None
    return None


def figma_url(key, ds_name, node):
    slug_name = re.sub(r"\s+", "-", one_line(ds_name)) or "file"
    return "https://www.figma.com/design/%s/%s?node-id=%s" % (
        quote(str(key), safe=""), quote(slug_name, safe="-._~"), quote(one_line(node).replace(":", "-"), safe="-._~"))


def html_snippet(c):
    """<tag class="DS-class default-variant-class">…</tag>; None without a code.html class or with a class that is not plain."""
    classes = [x for x in str((c.get("code") or {}).get("html") or "").split(".") if x.strip()]
    if not classes or not all(_CLASS.fullmatch(x.strip()) for x in classes):
        return None
    out = [x.strip() for x in classes]
    for v in c.get("variants") or []:
        vc = v.get("class") if isinstance(v, dict) and v.get("default") else None
        if isinstance(vc, str) and vc.split() and all(_CLASS.fullmatch(x) for x in vc.split()):
            out += [x for x in vc.split() if x not in out]
            break
    m = _TAG.search(str(c.get("structure") or ""))
    tag = m.group(1) if m else "div"
    return '<%s class="%s">…</%s>' % (tag, " ".join(out), tag)


def _cc_specifier(ds, stack, import_from):
    spec = import_from
    if spec is None and stack == "vue":
        spec = npm_specifier((((ds or {}).get("components") or {}).get("vue") or {}).get("package"))
    if not isinstance(spec, str) or not _SPEC.fullmatch(spec):
        raise ValueError("--import-from <specifier> is needed for %s: the npm package or the folder alias the code imports "
                         "the components from (letters, digits and . _ / @ ~ - only)" % stack)
    return spec


def _cc_file(c, name, url, spec):
    lines = ["// url=" + url, "// source=" + spec, "// component=" + name]
    vs = [comment_text(v.get("name")) for v in c.get("variants") or [] if isinstance(v, dict) and one_line(v.get("name"))]
    if vs:
        lines.append("// DS variants (map them to Figma properties): " + ", ".join(vs))
    f = c.get("figma") or {}
    if one_line(f.get("component")) or one_line(f.get("key")):
        lines.append("// figma component=%s key=%s" % (comment_text(f.get("component")), comment_text(f.get("key"))))
    lines += ["import figma from 'figma'", "const instance = figma.selectedInstance", "",
              "export default {",
              "  example: figma.code`<%s />`," % name,
              "  imports: ['import { %s } from \"%s\"']," % (name.split(".")[0], spec),
              "  id: %s," % js_string(c.get("id")),
              "  metadata: { nestable: true }",
              "}"]
    return "\n".join(lines) + "\n"


def plan_export(data, ds, stack, import_from):
    """Plan the export of catalog.json > figma for one stack. Pure: returns
    {"files": [(relpath, text)], "unmapped": [(id, reason, detail)], "indexRows": [(figma component, node, snippet)]}.
    Reasons: deprecated (detail replacedBy), noFigma, noCode, noNode, noFileKey, duplicate (detail: the file name).
    Raises ValueError before planning anything when React or Vue has no valid import specifier."""
    if stack not in CC_STACKS:
        raise ValueError("stack must be one of: " + ", ".join(CC_STACKS))
    spec = None if stack == "html" else _cc_specifier(ds, stack, import_from)
    key = file_key(ds)
    files, unmapped, rows, seen = [], [], [], set()
    for c in data.get("components") or []:
        cid = str(c.get("id") or "")
        f = c.get("figma") if isinstance(c.get("figma"), dict) else {}
        comp, fkey, node = (one_line(f.get(k)) for k in ("component", "key", "node"))
        if c.get("status") == "deprecated":
            unmapped.append((cid, "deprecated", one_line(c.get("replacedBy")))); continue
        if not (comp or fkey or node):
            unmapped.append((cid, "noFigma", "")); continue
        if stack == "html":
            snip, rel = html_snippet(c), "html/%s.html" % slug(cid)
            if snip is None or not slug(cid):
                unmapped.append((cid, "noCode", one_line((c.get("code") or {}).get("html")))); continue
            if not (node or comp):
                unmapped.append((cid, "noNode", "")); continue
            text = snip + "\n"
        else:
            raw = (c.get("code") or {}).get(stack)
            name = code_name(raw)
            if name is None:
                unmapped.append((cid, "noCode", one_line(raw))); continue
            if not node:
                unmapped.append((cid, "noNode", "")); continue
            if key is None:
                unmapped.append((cid, "noFileKey", "")); continue
            rel, text = "%s/%s.figma.ts" % (stack, file_stem(name)), None
        if rel.casefold() in seen:
            unmapped.append((cid, "duplicate", rel)); continue
        seen.add(rel.casefold())
        if text is None:
            text = _cc_file(c, name, figma_url(key, (ds or {}).get("name"), node), spec)
        files.append((rel, text))
        if stack == "html":
            rows.append((comp, node, snip))
    return {"files": files, "unmapped": unmapped, "indexRows": rows}


STACK_SKIP = "noSpecifier"  # a stack skipped under --stack all: its specifier could not be resolved
STACK_FREE = ("deprecated", "noFigma")  # reasons that do not depend on the stack: listed once under --stack all


def plan_all(data, ds, stacks, import_from, named):
    """plan_export for several stacks. A stack whose specifier cannot be resolved raises ValueError when it was asked for by
    name (named=True), else it is skipped and listed. Returns {"files", "unmapped": [(stack|None, id, reason, detail)], "indexRows"}."""
    files, unmapped, rows, seen = [], [], [], set()
    for s in stacks:
        try:
            r = plan_export(data, ds, s, import_from)
        except ValueError as e:
            if named:
                raise
            unmapped.append((s, s, STACK_SKIP, str(e)))
            continue
        files += r["files"]
        rows += r["indexRows"]
        for cid, reason, detail in r["unmapped"]:
            if reason in STACK_FREE:
                if (cid, reason) in seen:
                    continue
                seen.add((cid, reason))
                unmapped.append((None, cid, reason, detail))
            else:
                unmapped.append((s if len(stacks) > 1 else None, cid, reason, detail))
    return {"files": files, "unmapped": unmapped, "indexRows": rows}


def render_unmapped(cfg, unmapped, names):
    """UNMAPPED.md: a heading, one list line per entry '- <name> (<id>): <reason>', then the next step. Every cell passes md_cell
    (SEC-902), so a name with a line break or a '|' cannot start a second item or break the line."""
    out = ["# " + t(cfg, "document.unmapped.title"), ""]
    for stack, cid, reason, detail in unmapped:
        if reason == STACK_SKIP:
            out.append("- %s (stack): %s" % (md_cell(stack), t(cfg, "document.unmapped.noSpecifier")))
            continue
        why = t(cfg, "document.unmapped." + reason, replacedBy=md_cell(detail) or "-", file=md_cell(detail))
        tag = " [%s]" % md_cell(stack) if stack else ""
        out.append("- %s (%s)%s: %s" % (md_cell(names.get(cid) or cid), md_cell(cid), tag, why))
    return "\n".join(out + ["", t(cfg, "document.unmapped.next"), ""])


def render_index(cfg, rows):
    """html/INDEX.md: the table 'Figma component | node | snippet', every cell through md_cell."""
    out = ["# " + t(cfg, "document.index.title"), "",
           "| %s | %s | %s |" % tuple(md_cell(t(cfg, "document.index." + k)) for k in ("component", "node", "snippet")), "|---|---|---|"]
    out += ["| %s |" % " | ".join(md_cell(c) for c in row) for row in rows]
    return "\n".join(out) + "\n"


def cmd_export(cfg, d, a):
    if not str(a.out).strip():
        die("--out must name a folder")
    if a.stack:
        stack = a.stack
    elif "apps" in cfg:  # a project: the stack of --app, else of the project
        stack = app_cfg(cfg, a.app)["stack"] if a.app else cfg["stack"]
    else:
        die("--stack is needed without a project")
    if stack != "all" and stack not in CC_STACKS:
        die("stack must be one of: %s, all (got %s)" % (", ".join(CC_STACKS), one_line(stack)))
    try:
        data = read_cat(cfg, d)
    except (ValueError, OSError) as e:  # not JSON, not UTF-8, not readable
        die("%s cannot be read: %s" % (cat_path(cfg, d).name, one_line(e)))
    if not isinstance(data, dict) or not isinstance(data.get("components"), list) or not all(isinstance(c, dict) for c in data["components"]):
        die("%s: components must be a list of objects" % cat_path(cfg, d).name)
    try:
        plan = plan_all(data, cfg["_ds"], CC_STACKS if stack == "all" else (stack,), a.import_from, stack != "all")
    except ValueError as e:
        die(str(e))
    except (AttributeError, TypeError, KeyError) as e:
        die("%s has an unexpected shape (%s: %s)" % (cat_path(cfg, d).name, type(e).__name__, one_line(e)))
    names = {str(c.get("id") or ""): c.get("name") for c in data["components"]}
    files = list(plan["files"])
    if stack in ("html", "all"):
        files.append(("html/INDEX.md", render_index(cfg, plan["indexRows"])))
    out = Path(a.out)
    todo, skip, always = [], 0, []
    try:
        if out.exists() and not out.is_dir():
            die("--out %s exists and is not a folder" % a.out)
        top = next((q for q in out.parents if q.exists()), None) if not out.exists() else None
        if top is not None and not top.is_dir():
            die("%s is not a folder, so --out %s cannot be created" % (top, a.out))
        for rel, text in files + [("UNMAPPED.md", render_unmapped(cfg, plan["unmapped"], names))]:
            p, bad = out, None
            parts = rel.split("/")
            shown = rel if len(rel) <= 80 else rel[:77] + "..."
            if any(x in ("", ".", "..") for x in parts):
                bad = "is not a relative path"
            elif any(len(x.encode("utf-8")) > 255 for x in parts):
                bad = "has a file name longer than 255 bytes"
            for i, part in enumerate(parts):
                if bad:
                    break
                p = p / part
                if p.is_symlink():  # dangling, looping or pointing anywhere: never written through
                    bad = "has a symbolic link in its path (%s)" % "/".join(parts[:i + 1])
                elif i < len(parts) - 1 and p.exists() and not p.is_dir():
                    bad = "has a file where a folder belongs (%s)" % "/".join(parts[:i + 1])
                elif i == len(parts) - 1 and p.exists() and not p.is_file():  # a folder, a fifo, a socket, a device
                    bad = "is not a regular file"
            if bad:
                die("%s %s: nothing was written" % (shown, bad))
            generated = rel in ("UNMAPPED.md", "html/INDEX.md")  # generated lists: always rewritten
            if p.exists() and not a.force and not generated:
                skip += 1
            else:
                todo.append((p, text))
                if not generated:
                    always.append(rel)
    except (OSError, RuntimeError) as e:  # an unreadable folder, a loop
        die("--out %s cannot be checked (%s): nothing was written" % (a.out, one_line(getattr(e, "strerror", None) or e)))
    try:
        for p, text in todo:  # the whole plan succeeded: only now anything is written
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(text.encode("utf-8"))
    except OSError as e:
        die("could not write %s: %s" % (one_line(getattr(e, "filename", "") or a.out), one_line(e.strerror or e)))
    n = len({(r == STACK_SKIP, cid) for _, cid, r, _ in plan["unmapped"]})  # components, once each under --stack all
    print("%d written \u00b7 %d skipped (already there) \u00b7 %d without mapping" % (len(always), skip, n))
    print("Files: %s" % a.out)
    nokey = any(r == "noFileKey" for _, _, r, _ in plan["unmapped"])
    print("%d without mapping: %s/UNMAPPED.md%s" % (n, str(a.out).rstrip("/") or "/",
                                                  " (no file key: fill ds.json > figma.libraries[].fileKey)" if nokey else ""))


def selftest():
    assert slug("Trang danh sách (List Page)") == "trang-danh-sach-list-page" and slug("Đơn") == "don", slug("Trang danh sách")
    import tempfile
    d = Path(tempfile.mkdtemp(prefix="catalog-selftest-"))
    (d / "apps" / "w").mkdir(parents=True)
    cfg = {"_root": str(d), "_ds": {"css": {"bundle": "dist/acme.css", "marker": {"begin": "@ds:begin", "end": "@ds:end"}, "styleBlocks": "lib"}},
           "apps": [{"id": "w", "path": "apps/w", "css": {"load": "link", "linkPath": "shared/ds.css"}}]}
    app = cfg["apps"][0]
    assert is_ds_copy(cfg, app, d / "apps" / "w" / "acme.css") and is_ds_copy(cfg, app, d / "apps" / "w" / "shared" / "ds.css")
    assert not is_ds_copy(cfg, app, d / "apps" / "w" / "app.css")
    t = strip_ds(cfg, '<style>/* @ds:begin */.btn{}/* @ds:end */</style><style id="libA">.card{}</style><b class="btn">')
    assert ".btn{}" not in t and ".card{}" not in t and 'class="btn"' in t, t
    md = ("## Components\n\n### Button\n\n- Class: `.btn`\n\n## Patterns\n\n### Master detail\n\n- Class: `.pg-split`, `.pg-side`\n"
          "- Use: list on the left, detail on the right; one pane on compact screens\n\n## components.map\n")
    pats = all_patterns({"patterns": [{"name": "Master detail", "classes": ["x"]}, {"name": "Settings page", "class": ".pg-set"}]}, md)
    assert [p["id"] for p in pats] == ["master-detail", "settings-page"] and pats[0]["classes"] == ["pg-split", "pg-side"], pats
    assert pats[0]["source"] == "catalog.md" and pats[1]["classes"] == ["pg-set"] and "compact" in pats[0]["use"], pats
    assert [c["id"] for c in parse_catalog(md)] == ["button"], "patterns are not components"
    u = parse_catalog("## Components\n\n### Dialog\n\n- Class: `.dlg`\n- Use: confirm | a form: `.dlg.form`\n- Avoid: long pages\n")[0]["usage"]
    assert u == {"use": ["confirm", "a form: `.dlg.form`"], "avoid": ["long pages"]}, u
    m = parse_map(["| Class | Used in apps | React | Vue |", "|---|---|---|---|", "| `.btn` | 992 |  | `<Button>` |"])
    assert m["btn"] == {"react": "", "vue": "`<Button>`", "kind": ""}, m
    assert parse_map(["| `.btn` | `Button` | `<Btn>` | input |"])["btn"]["kind"] == "input", "no header: positional columns"
    (d / "ds").mkdir()
    (d / "ds" / "catalog.md").write_text("# Catalogue\n\n## components.map\n\n| Class | Used | React | Vue |\n|---|---|---|---|\n"
                                         "| `.srch` | 45 |  | `<Search>` |\n\n## Patterns\n\n### List page\n\n- Class: `.pgx`\n- Use: filters and a table\n")
    src = from_sources({"_ds": {"patterns": []}}, d / "ds")
    assert [c["id"] for c in src["components"]] == ["srch"] and src["components"][0]["name"] == "Search", src
    assert [p["id"] for p in src["patterns"]] == ["list-page"], src
    import contextlib, io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cmd_show({"_ds": {"patterns": []}}, d / "ds", argparse.Namespace(id=".srch"))
    assert '"vue": "`<Search>`"' in buf.getvalue() and "NOTE: no catalog.json" in buf.getvalue(), buf.getvalue()
    (d / "ds" / "dev.json").write_text(json.dumps({"deviations": [
        {"component": "Dialog", "kind": "intentional", "text": "Header is 56 px, not 48 px as in Figma", "where": "#dialog"},
        {"component": "Tabs", "kind": "confirm", "text": "Underline 3 px"}, {"component": "x"}]}))
    cfg2 = {"_ds": {"deviations": "dev.json"}}
    assert [x["component"] for x in deviations(cfg2, d / "ds")] == ["Dialog", "Tabs"]
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cmd_deviations(cfg2, d / "ds", argparse.Namespace(words=["dialog"]))
    assert "56 px" in buf.getvalue() and "Tabs" not in buf.getvalue(), buf.getvalue()
    assert deviations({"_ds": {"deviations": [{"component": "A", "text": "t"}]}}, d) == [{"component": "A", "text": "t"}]
    _selftest_code_connect()
    _selftest_export()
    comps = {"components": [
        {"id": "button", "figma": {"component": "Button", "key": "k1", "node": "1:2"}},
        {"id": "chip", "figma": {"component": "", "key": "", "node": ""}},
        {"id": "link-old", "status": "deprecated", "replacedBy": "link", "figma": {"component": "", "key": "", "node": "3:4"}}]}
    assert by_figma(comps, "k1")["id"] == "button" and by_figma(comps, "1-2")["id"] == "button" and by_figma(comps, "1:2")["id"] == "button"
    assert by_figma(comps, "button")["id"] == "button" and by_figma(comps, "BUTTON ")["id"] == "button"
    assert by_figma(comps, "") is None and by_figma(comps, "  ") is None and by_figma(comps, "nothing") is None
    lo = by_figma(comps, "3-4")
    assert lo["id"] == "link-old" and lo["status"] == "deprecated" and lo["replacedBy"] == "link", lo
    assert by_figma({"components": [{"id": "x"}, {"id": "y", "figma": None}]}, "x") is None, "no figma field: no match"
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cmd_by_figma({"_ds": {}}, d / "none", argparse.Namespace(query="Nope"))
    assert 'No component maps to "Nope" (catalog.json > figma): use the build ladder.' in buf.getvalue(), buf.getvalue()
    print("catalog.py selftest OK")


def _selftest_code_connect():
    """Code Connect export: pure functions only (no files, no network)."""
    assert one_line("a\nb\r\tc") == "a b c" and one_line("  x \u2028 y  ") == "x y" and one_line(None) == ""
    bad = 'x"' + "`" + "${y}\n*/"
    js = js_string(bad)
    inner = js[1:-1]
    assert js[0] == js[-1] == '"' and not re.search(r'(?<!\\)"', inner), js
    assert not any(ch in js for ch in "`$<>\n\r"), js
    assert json.loads(js) == one_line(bad) and js_string("<b>") == '"\\u003cb\\u003e"', js
    assert comment_text("a */ b\nc") == "a * / b c" and "*/" not in comment_text("*/*/")
    assert comment_text('q"`${x}') == "q''$ {x}", comment_text('q"`${x}')
    assert md_cell("a|b\n`c`") == "a\\|b \\`c\\`", md_cell("a|b\n`c`")
    names = {"`<Button>`": "Button", "<Button />": "Button", "Foo bar": None, "<a href>": None, '"x"': None, "": None,
             "a.b.C": "a.b.C", " `Card` ": "Card", "1Up": None, "Card\nX": None, "A.": None, None: None}
    for raw, want in names.items():
        assert code_name(raw) == want, (raw, code_name(raw), want)
    for kw in ("class", "default", "import", "<class />", "class.Foo", "await", "null"):
        assert code_name(kw) is None, "a reserved word is not a component name: " + kw
    assert code_name("Form.class") == "Form.class" and code_name("Default") == "Default" and code_name("classy") == "classy"
    assert one_line("a\u200bb\u202ec\ufeffd\u2066e\u200f") == "abcde" and one_line("a\u200b \u2028 b") == "a b", "bidi and zero-width characters are removed"
    assert file_stem("a.b.C") == "a-b-C" and file_stem("Card") == "Card"
    assert npm_specifier("@acme/vue@1.2.0") == "@acme/vue" and npm_specifier("acme-ui") == "acme-ui"
    assert npm_specifier("acme-ui@2") == "acme-ui" and npm_specifier("./libs/ds-vue") is None
    assert npm_specifier("/abs/ds") is None and npm_specifier("libs/ds-vue") is None and npm_specifier("") is None and npm_specifier(None) is None
    web = {"name": "Acme Web", "platform": "web", "fileKey": "AbC123"}
    assert file_key({"figma": {"libraries": [web]}}) == "AbC123"
    assert file_key({"figma": {"libraries": [{"name": "x", "fileKey": "AbC123"}]}}) == "AbC123", "no platform counts as web"
    assert file_key({"figma": {"libraries": [{"platform": "web", "fileKey": None}]}}) is None
    assert file_key({"figma": {"libraries": [{"platform": "web", "fileKey": "a b"}]}}) is None
    assert file_key({"figma": {"libraries": [{"platform": "web", "fileKey": "ab\n"}]}}) is None, "no trailing line break"
    assert file_key({"figma": {"libraries": [{"platform": "mobile", "fileKey": "AbC123"}]}}) is None
    assert file_key({"figma": {"libraries": []}}) is None and file_key({}) is None
    assert figma_url("AbC123", "Acme Web", "1:2") == "https://www.figma.com/design/AbC123/Acme-Web?node-id=1-2"
    u = figma_url("AbC123", 'Ac"me\n`${x}*/ ?#', "1:2\n&x=1")
    assert re.fullmatch(r"https://www\.figma\.com/design/AbC123/[A-Za-z0-9._~%-]+\?node-id=[A-Za-z0-9._~%-]+", u), u

    def comp(cid, name, react="", vue="", html="", node="", comp_name="", key="", **kw):
        c = {"id": cid, "name": name, "class": None, "variants": [], "structure": "", "status": "active", "replacedBy": None,
             "code": {"html": html, "react": react, "vue": vue}, "figma": {"component": comp_name, "key": key, "node": node}}
        c.update(kw)
        return c
    variants = [{"name": "primary", "class": "acme-btn--primary", "default": True}, {"name": "secondary", "class": "acme-btn--secondary", "default": False}]
    button = comp("button", "Button", react="`<Button>`", html=".acme-btn", node="1:2", comp_name="Button", key="k1",
                  variants=variants, structure="`<button>`")
    card = comp("card", "Card", vue="Card", html=".acme-card", node="3:4")
    chip = comp("chip", "Chip", react="Chip", html=".acme-chip")
    old = comp("link-old", "Link old", react="Link", node="9:9", status="deprecated", replacedBy="link")
    badge = comp("badge", "Badge", react="Foo bar", node="5:6")
    modal = comp("modal", "Modal", react="Modal", html=".acme-modal", comp_name="Modal", key="k9")
    menu = comp("menu", "Menu", react="Menu", node="7:8")
    data = {"components": [button, card, chip, old, badge, modal, menu]}
    ds = {"name": "Acme Web", "figma": {"libraries": [web]}, "components": {"vue": {"package": "@acme/vue@1.2.0"}}}
    snippet = '<button class="acme-btn acme-btn--primary">\u2026</button>'
    assert html_snippet(button) == snippet, html_snippet(button)
    assert html_snippet(card) == '<div class="acme-card">\u2026</div>' and html_snippet(comp("x", "X")) is None
    assert html_snippet(comp("x", "X", html=".a.b")) == '<div class="a b">\u2026</div>'
    assert html_snippet(comp("x", "X", html='.a" onclick="x')) is None, "a class that is not a plain token is never written"

    r = plan_export(data, ds, "react", "acme-ui")
    files = dict(r["files"])
    assert sorted(files) == ["react/Button.figma.ts", "react/Menu.figma.ts"], sorted(files)
    t = files["react/Button.figma.ts"]
    assert t.startswith("// url=https://www.figma.com/design/AbC123/Acme-Web?node-id=1-2\n// source=acme-ui\n// component=Button\n"), t
    assert "// DS variants (map them to Figma properties): primary, secondary\n" in t and "// figma component=Button key=k1\n" in t, t
    assert "import figma from 'figma'\nconst instance = figma.selectedInstance\n" in t and "example: figma.code`<Button />`," in t, t
    assert "imports: ['import { Button } from \"acme-ui\"']," in t and 'id: "button",' in t and "metadata: { nestable: true }" in t, t
    assert t.endswith("}\n") and ".figma." + "tsx" not in t and "figma." + "connect" not in t
    m = files["react/Menu.figma.ts"]
    assert "DS variants" not in m and "// figma component" not in m, "those lines only when there is something to say"
    um = {(i, k): v for i, k, v in r["unmapped"]}
    assert um == {("chip", "noFigma"): "", ("link-old", "deprecated"): "link", ("card", "noCode"): "", ("badge", "noCode"): "Foo bar",
                  ("modal", "noNode"): ""}, um
    assert r["indexRows"] == []

    # SEC-902: a hostile name cannot break out of its comment or string
    evil = "A\"b\nc`d${e}f*/g'h\\"
    base = plan_export({"components": [button]}, ds, "react", "acme-ui")["files"][0][1]
    hostile = dict(button, id=evil, figma={"component": evil, "key": evil, "node": "1:2"},
                   variants=[{"name": evil, "class": None, "default": True}])
    ev = plan_export({"components": [hostile]}, dict(ds, name=evil), "react", "acme-ui")["files"][0][1]
    assert ev.count("\n") == base.count("\n"), "same number of lines"
    head, _, rest = ev.partition("import figma")
    assert all(ln.startswith("// ") for ln in head.splitlines()) and "*/" not in head, head
    assert not any(ch in head for ch in "\"`"), head
    assert ev.count("`") == 2 and "${" not in ev, ev
    idl = [ln for ln in ev.splitlines() if ln.startswith("  id: ")]
    assert len(idl) == 1 and not re.search(r'(?<!\\)"', idl[0][7:-2]) and idl[0].endswith('",'), idl
    assert json.loads(idl[0][6:-1]) == one_line(evil), idl
    assert plan_export({"components": [dict(hostile, id="a" + evil)]}, ds, "html", None)["files"][0][0].startswith("html/a")
    for bad_spec in ("x\ny", 'a"b', "a b", "a`b", "", "${x}"):
        try:
            plan_export(data, ds, "react", bad_spec)
        except ValueError as e:
            assert "--import-from" in str(e), e
        else:
            raise AssertionError("specifier %r must be refused" % bad_spec)

    # no file key: React and Vue components are listed, nothing is written, HTML still exports
    for ds_nokey in ({"name": "Acme Web", "figma": {"libraries": [{"platform": "web", "fileKey": None}]}},
                     {"name": "Acme Web", "figma": {"libraries": []}}, {"name": "Acme Web"},
                     {"name": "Acme Web", "figma": {"libraries": [{"platform": "web", "fileKey": "a b"}]}}):
        r = plan_export(data, ds_nokey, "react", "acme-ui")
        nk = sorted(i for i, k, _ in r["unmapped"] if k == "noFileKey")
        assert r["files"] == [] and nk == ["button", "menu"], (r, ds_nokey)
        h = plan_export(data, ds_nokey, "html", None)
        assert sorted(f for f, _ in h["files"]) == ["html/button.html", "html/card.html", "html/modal.html"], h["files"]

    # Vue: npm package from ds.json, else --import-from; a folder package without the flag is an error
    r = plan_export(data, ds, "vue", None)
    assert [f for f, _ in r["files"]] == ["vue/Card.figma.ts"] and "// source=@acme/vue\n" in r["files"][0][1], r["files"]
    assert 'imports: [\'import { Card } from "@acme/vue"\']' in r["files"][0][1]
    assert "// source=acme-ui\n" in plan_export(data, ds, "vue", "acme-ui")["files"][0][1], "--import-from wins"
    for pkg in ("./libs/ds-vue", "libs/ds-vue", None, ""):
        d2 = dict(ds, components={"vue": {"package": pkg}})
        try:
            plan_export(data, d2, "vue", None)
        except ValueError as e:
            assert "--import-from" in str(e), e
        else:
            raise AssertionError("folder package %r needs --import-from" % pkg)
    assert plan_export(data, dict(ds, components={"vue": {"package": "./libs/ds-vue"}}), "vue", "./libs/ds-vue")["files"], "flag given"

    # duplicate file names: the first component keeps the file, the other is listed
    twin = comp("button-2", "Button 2", react="Button", node="8:8")
    r = plan_export({"components": [button, twin, comp("sel", "Sel", react="a.b.C", node="2:2"), comp("sel2", "Sel2", react="a-b-c", node="2:3")]},
                    ds, "react", "acme-ui")
    assert [f for f, _ in r["files"]] == ["react/Button.figma.ts", "react/a-b-C.figma.ts"], r["files"]
    assert [u for u in r["unmapped"] if u[1] == "duplicate"] == [("button-2", "duplicate", "react/Button.figma.ts")], r["unmapped"]
    assert 'import { a } from "acme-ui"' in r["files"][1][1] and "<a.b.C />" in r["files"][1][1], r["files"][1][1]
    r = plan_export({"components": [button, dict(twin, id="Button-Two", code={"html": ".acme-btn", "react": "BUTTON", "vue": ""})]}, ds, "react", "acme-ui")
    assert len(r["files"]) == 1 and r["unmapped"][0][1] == "duplicate", "names that differ only by case collide on some file systems"

    # html: no file key, no specifier; a node or a component name is enough; the index has one row per file
    r = plan_export(data, {"name": "Acme Web"}, "html", None)
    assert dict(r["files"])["html/button.html"] == snippet + "\n", r["files"]
    assert ("Button", "1:2", snippet) in r["indexRows"] and ("Modal", "", '<div class="acme-modal">\u2026</div>') in r["indexRows"], r["indexRows"]
    um = {(i, k) for i, k, _ in r["unmapped"]}
    assert um == {("chip", "noFigma"), ("link-old", "deprecated"), ("badge", "noCode"), ("menu", "noCode")}, um
    assert len(r["indexRows"]) == len(r["files"]) == 3
    try:
        plan_export(data, ds, "svelte", None)
    except ValueError:
        pass
    else:
        raise AssertionError("unknown stack")


def _selftest_export():
    """The export command on a temp profile: files, counts, no overwrite, nothing written when the plan or --out is refused, escaping in the Markdown lists."""
    import contextlib, io, tempfile
    d = Path(tempfile.mkdtemp(prefix="catalog-export-"))
    pd = d / "ds"
    pd.mkdir()

    def comp(cid, name, react="", vue="", html="", node="", comp_name="", key="", **kw):
        c = {"id": cid, "name": name, "class": None, "variants": [], "structure": "", "status": "active", "replacedBy": None,
             "code": {"html": html, "react": react, "vue": vue}, "figma": {"component": comp_name, "key": key, "node": node}}
        c.update(kw)
        return c
    comps = [comp("button", "Button", react="`<Button>`", html=".acme-btn", node="1:2", comp_name="Button", key="k1",
                  variants=[{"name": "primary", "class": "acme-btn--primary", "default": True}], structure="`<button>`"),
             comp("card", "Card", vue="Card", html=".acme-card", node="3:4", comp_name="Card"),
             comp("chip", "Chip", react="Chip", html=".acme-chip"),
             comp("link-old", "Link old", react="Link", node="9:9", status="deprecated", replacedBy="link"),
             comp("badge", "Badge", react="Foo bar", node="5:6"),
             comp("modal", "Modal", react="Modal", html=".acme-modal", comp_name="Modal")]
    ds = {"name": "Acme Web", "figma": {"libraries": [{"platform": "web", "fileKey": "AbC123"}]},
          "components": {"vue": {"package": "./libs/ds-vue"}}}

    def setup(components, dsj=ds):
        (pd / "ds.json").write_text(json.dumps(dsj), encoding="utf-8")
        (pd / "catalog.json").write_text(json.dumps({"schema": SCHEMA, "components": components}), encoding="utf-8")

    def go(out, stack=None, import_from=None, force=False, ds_dir=pd):
        buf = io.StringIO()
        ns = argparse.Namespace(ds=str(ds_dir), app=None, out=str(out), stack=stack, import_from=import_from, force=force)
        code = 0
        with contextlib.redirect_stdout(buf):
            try:
                c2, dd = profile(ns)
                cmd_export(c2, dd, ns)
            except SystemExit as e:
                code = 1 if e.code else 0
        return code, buf.getvalue()

    def tree(out):
        return sorted(str(f.relative_to(out)) for f in Path(out).rglob("*") if f.is_file()) if Path(out).exists() else []
    setup(comps)
    out = d / "cc"
    code, o = go(out, "react", "acme-ui")
    lines = o.splitlines()
    assert code == 0 and len(lines) == 3, o
    assert lines[0] == "1 written \u00b7 0 skipped (already there) \u00b7 5 without mapping", lines
    assert lines[1] == "Files: %s" % out and lines[2] == "5 without mapping: %s/UNMAPPED.md" % out, lines
    assert tree(out) == ["UNMAPPED.md", "react/Button.figma.ts"], tree(out)
    um = (out / "UNMAPPED.md").read_text(encoding="utf-8")
    for want in ("# Components without a Code Connect mapping", "- Chip (chip): No Figma mapping", "- Link old (link-old): Deprecated, replaced by link;",
                 "- Badge (badge): No code name for this stack", "- Modal (modal): No Figma node id", "- Card (card): No code name for this stack",
                 "Complete the property mapping with the figma-code-connect skill, then publish."):
        assert want in um, (want, um)
    assert um.count("\n- ") == 5, um
    keep = (out / "react/Button.figma.ts").read_text(encoding="utf-8")
    assert "// url=https://www.figma.com/design/AbC123/Acme-Web?node-id=1-2\n" in keep, keep
    # second run: nothing replaced, a hand edit survives; --force replaces
    (out / "react/Button.figma.ts").write_text(keep + "// hand edit\n", encoding="utf-8")
    code, o = go(out, "react", "acme-ui")
    assert code == 0 and o.splitlines()[0] == "0 written \u00b7 1 skipped (already there) \u00b7 5 without mapping", o
    assert (out / "react/Button.figma.ts").read_text(encoding="utf-8").endswith("// hand edit\n")
    code, o = go(out, "react", "acme-ui", force=True)
    assert o.splitlines()[0].startswith("1 written \u00b7 0 skipped") and (out / "react/Button.figma.ts").read_text(encoding="utf-8") == keep, o
    # all stacks: vue resolves through --import-from, html gets an index
    out2 = d / "cc-all"
    code, o = go(out2, "all", "acme-ui")
    assert code == 0 and len(o.splitlines()) == 3, o
    assert tree(out2) == ["UNMAPPED.md", "html/INDEX.md", "html/button.html", "html/card.html", "html/modal.html", "react/Button.figma.ts", "vue/Card.figma.ts"], tree(out2)
    assert o.splitlines()[0].startswith("5 written \u00b7 0 skipped"), o
    idx = (out2 / "html/INDEX.md").read_text(encoding="utf-8")
    assert "| Figma component | node | snippet |\n|---|---|---|\n| Button | 1:2 | \\<button class=\"acme-btn acme-btn--primary\"\\>\u2026\\</button\\> |" in idx, idx
    um = (out2 / "UNMAPPED.md").read_text(encoding="utf-8")
    assert um.count("- Chip (chip): No Figma mapping") == 1 and "- Badge (badge) [react]: No code name" in um and "- Badge (badge) [vue]: No code name" in um, um
    # all stacks without a specifier: react and vue are skipped and listed, html still exports
    out3 = d / "cc-nospec"
    code, o = go(out3, "all")
    assert code == 0 and tree(out3) == ["UNMAPPED.md", "html/INDEX.md", "html/button.html", "html/card.html", "html/modal.html"], (o, tree(out3))
    um = (out3 / "UNMAPPED.md").read_text(encoding="utf-8")
    assert "- react (stack): Stack skipped: no import specifier" in um and "- vue (stack): Stack skipped" in um, um
    # a named stack without a specifier is an error and writes nothing (vue with a folder package, react without a default)
    for st in ("vue", "react"):
        out4 = d / ("cc-err-" + st)
        code, o = go(out4, st)
        assert code == 1 and o.startswith("ERROR:") and "--import-from" in o and tree(out4) == [] and not out4.exists(), (o, tree(out4))
    code, o = go(d / "cc-err-stack", "svelte")
    assert code == 1 and o.startswith("ERROR:") and not (d / "cc-err-stack").exists(), o
    # vue with an npm package needs no flag
    setup(comps, dict(ds, components={"vue": {"package": "@acme/vue@1.0.0"}}))
    code, o = go(d / "cc-vue", "vue")
    assert code == 0 and "// source=@acme/vue\n" in (d / "cc-vue/vue/Card.figma.ts").read_text(encoding="utf-8"), o
    # no file key: nothing for react, the line names ds.json, html still works
    setup(comps, {"name": "Acme Web", "figma": {"libraries": [{"platform": "web", "fileKey": None}]}})
    code, o = go(d / "cc-nokey", "react", "acme-ui")
    assert code == 0 and o.splitlines()[2].endswith("(no file key: fill ds.json > figma.libraries[].fileKey)") and "react" not in " ".join(tree(d / "cc-nokey")), o
    assert "- Button (button): No Figma file key" in (d / "cc-nokey/UNMAPPED.md").read_text(encoding="utf-8")
    # no project and no --stack
    setup(comps)
    code, o = go(d / "cc-nostack")
    assert code == 1 and o.strip() == "ERROR: --stack is needed without a project" and not (d / "cc-nostack").exists(), o
    # --out that is a file; a catalogue that is not readable: nothing is written
    (d / "afile").write_text("x")
    code, o = go(d / "afile", "html")
    assert code == 1 and o.startswith("ERROR:"), o
    (pd / "catalog.json").write_text("{not json", encoding="utf-8")
    code, o = go(d / "cc-bad", "html")
    assert code == 1 and o.startswith("ERROR:") and not (d / "cc-bad").exists(), o
    (pd / "catalog.json").write_text(json.dumps({"components": [{"id": "x", "code": "str", "figma": {"node": "1:2"}}]}), encoding="utf-8")
    code, o = go(d / "cc-bad", "react", "acme-ui")
    assert code == 1 and o.startswith("ERROR:") and not (d / "cc-bad").exists(), o
    # preflight guards: nothing is written when a target, or a folder above it, is not usable
    setup(comps)
    out6 = d / "cc-guard"
    out6.mkdir()
    (out6 / "vue").write_text("a file where the vue folder belongs")
    code, o = go(out6, "all", "acme-ui")
    assert code == 1 and o.startswith("ERROR:") and tree(out6) == ["vue"], (o, tree(out6))
    out6b = d / "cc-guard-dir"
    (out6b / "react/Button.figma.ts").mkdir(parents=True)
    code, o = go(out6b, "react", "acme-ui")
    assert code == 1 and o.startswith("ERROR:") and tree(out6b) == [], (o, tree(out6b))
    out6c = d / "cc-guard-link"
    (out6c / "react").mkdir(parents=True)
    (d / "elsewhere.ts").write_text("outside")
    (out6c / "react/Button.figma.ts").symlink_to(d / "elsewhere.ts")
    code, o = go(out6c, "react", "acme-ui", force=True)
    assert code == 1 and o.startswith("ERROR:") and (d / "elsewhere.ts").read_text() == "outside" and not (out6c / "UNMAPPED.md").exists(), o
    out6d = d / "cc-guard-linkdir"
    out6d.mkdir()
    (d / "elsewhere").mkdir()
    (out6d / "react").symlink_to(d / "elsewhere", target_is_directory=True)
    code, o = go(out6d, "react", "acme-ui")
    assert code == 1 and o.startswith("ERROR:") and tree(d / "elsewhere") == [], o
    # a symlinked folder below --out (dangling, looping, or pointing anywhere) is refused before anything is written
    out6e = d / "cc-guard-dangling"
    out6e.mkdir()
    (out6e / "vue").symlink_to("gone")
    code, o = go(out6e, "all", "acme-ui")
    assert code == 1 and o.startswith("ERROR:") and o.count("\n") == 1 and "Traceback" not in o and tree(out6e) == [], (o, tree(out6e))
    out6f = d / "cc-guard-loop"
    out6f.mkdir()
    (out6f / "vue").symlink_to("loopb")
    (out6f / "loopb").symlink_to("vue")
    code, o = go(out6f, "all", "acme-ui")
    assert code == 1 and o.startswith("ERROR:") and o.count("\n") == 1 and "Traceback" not in o and tree(out6f) == [], (o, tree(out6f))
    out6g = d / "cc-guard-inside"
    (out6g / "real").mkdir(parents=True)
    (out6g / "react").symlink_to("real", target_is_directory=True)
    code, o = go(out6g, "react", "acme-ui")
    assert code == 1 and o.startswith("ERROR:") and tree(out6g) == [], (o, tree(out6g))
    # a file name over 255 bytes is refused before anything is written (a react code name, an html id)
    long_comps = [comps[0], comp("long", "Long", react="A" * 300, node="6:6"), comp("b" * 300, "Long id", html=".acme-x", node="6:7"),
                  comp("w", "Wide", html=".acme-w", node="6:8", react="Wide", vue="Wide")]
    setup(long_comps)
    for st in ("react", "html", "all"):
        out9 = d / ("cc-long-" + st)
        code, o = go(out9, st, "acme-ui")
        assert code == 1 and o.startswith("ERROR:") and o.count("\n") == 1 and "longer than 255 bytes" in o and len(o) < 400 and tree(out9) == [], (st, o, tree(out9))
    setup(comps)
    # a reserved word is never written as a component name
    setup([comp("k", "K", react="class", vue="default", node="1:1"), comp("f", "F", react="Form.class", node="1:2")])
    out10 = d / "cc-reserved"
    code, o = go(out10, "all", "acme-ui")
    assert code == 0 and "react/Form-class.figma.ts" in tree(out10) and "vue" not in " ".join(tree(out10)), (o, tree(out10))
    assert "- K (k) [react]: No code name for this stack" in (out10 / "UNMAPPED.md").read_text(encoding="utf-8"), o
    setup(comps)
    # a fifo or another file that is not regular is refused, also with --force (no hang)
    if hasattr(os, "mkfifo"):
        out11 = d / "cc-fifo"
        (out11 / "react").mkdir(parents=True)
        os.mkfifo(str(out11 / "react/Button.figma.ts"))
        for force in (False, True):
            code, o = go(out11, "react", "acme-ui", force=force)
            assert code == 1 and o.startswith("ERROR:") and "not a regular file" in o and not (out11 / "UNMAPPED.md").exists(), (force, o)
    code, o = go("", "html")
    assert code == 1 and o.startswith("ERROR:") and "--out" in o, o
    # a duplicate file name is listed with the file that was kept
    setup([comps[0], comp("button-2", "Button 2", react="Button", node="8:8")])
    out7 = d / "cc-dup"
    code, o = go(out7, "react", "acme-ui")
    assert code == 0 and "- Button 2 (button-2): Same file name as another component (react/Button.figma.ts); only the first one is exported." in \
        (out7 / "UNMAPPED.md").read_text(encoding="utf-8"), o
    # the count is of components: one without a mapping counts once under --stack all
    setup([comp("chip", "Chip", react="Chip", html=".acme-chip"), comp("badge", "Badge", react="Foo bar", vue="Foo bar", node="5:6")])
    code, o = go(d / "cc-count", "all", "acme-ui")
    um = (d / "cc-count/UNMAPPED.md").read_text(encoding="utf-8")
    assert code == 0 and o.splitlines()[0].endswith("\u00b7 2 without mapping") and um.count("\n- ") == 4, (o, um)
    # SEC-902: a hostile name cannot add a list item, a table row or a column to the Markdown lists
    evil = "Evil | name\nwith `ticks` and\r- fake item"
    setup([comp("e1", evil, html=".acme-x", node="1:1", comp_name=evil), comp("e|2\n- x", evil), comp("ok", "Ok", html=".acme-ok", node="2:2", comp_name="Ok")])
    out5 = d / "cc-evil"
    code, o = go(out5, "all", "acme-ui")
    assert code == 0 and len(o.splitlines()) == 3, o
    um = (out5 / "UNMAPPED.md").read_text(encoding="utf-8")
    items = [ln for ln in um.splitlines() if ln.startswith("- ")]
    assert len(items) == 5 and all("\r" not in ln for ln in um.splitlines()), um  # one item per entry, none from the hostile text
    assert all(re.search(r"\S", ln) for ln in items) and not any(ln.startswith("- fake") for ln in um.splitlines()), um
    rows = [ln for ln in (out5 / "html/INDEX.md").read_text(encoding="utf-8").splitlines() if ln.startswith("| ") and "---" not in ln]
    assert len(rows) == 3, rows  # header + 2 rows: the hostile cell added no line
    assert all(len(re.findall(r"(?<!\\)\|", r)) == 4 for r in rows), rows
    assert not any("\u0060ticks\u0060" in r.replace("\\\u0060", "") for r in rows), rows
    for f in out5.rglob("*"):
        if f.is_file():
            txt = f.read_text(encoding="utf-8")
            assert (".figma." + "tsx") not in f.name and ("figma." + "connect") not in txt, f
    shutil.rmtree(d, ignore_errors=True)
    # locales: the Vietnamese file has every key of the English one, with the same placeholders
    en = json.loads((KIT / "locales/en/document.json").read_text(encoding="utf-8"))
    vi = json.loads((KIT / "locales/vi/document.json").read_text(encoding="utf-8"))
    assert set(en) == set(vi) and all(k.startswith("document.") for k in en), sorted(set(en) ^ set(vi))
    assert all(re.findall(r"\{\w+\}", en[k]) == re.findall(r"\{\w+\}", vi[k]) for k in en), "placeholders differ"
    for k in ("title", "noFigma", "deprecated", "noCode", "noNode", "noFileKey", "duplicate", "next"):
        assert "document.unmapped." + k in en, k
    for k in ("title", "component", "node", "snippet"):
        assert "document.index." + k in en, k


def main():
    if "--selftest" in sys.argv:
        selftest()
        return
    ap = argparse.ArgumentParser(description="Machine-readable component catalogue (catalog.json).",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    ap.add_argument("--ds", help="DS profile folder (default: kit.config.json > ds)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build"); sub.add_parser("check"); sub.add_parser("patterns")
    p = sub.add_parser("find"); p.add_argument("words", nargs="+")
    p = sub.add_parser("show"); p.add_argument("id")
    p = sub.add_parser("by-figma"); p.add_argument("query", help="Figma component key, node id (1-2 or 1:2) or component name")
    p = sub.add_parser("deviations"); p.add_argument("words", nargs="*")
    p = sub.add_parser("set"); p.add_argument("id")
    p.add_argument("--status"); p.add_argument("--replaced-by"); p.add_argument("--reason")
    p.add_argument("--figma-component"); p.add_argument("--figma-key"); p.add_argument("--figma-node")
    p.add_argument("--use"); p.add_argument("--avoid"); p.add_argument("--a11y")
    p = sub.add_parser("scan"); p.add_argument("--app", required=True)
    p = sub.add_parser("export-code-connect", help="write Code Connect files (react, vue, html) from catalog.json > figma")
    p.add_argument("--out", required=True, help="folder to write into (created)")
    p.add_argument("--stack", help="react, vue, html or all (default: the stack of --app, else of the project)")
    p.add_argument("--app", help="app whose stack and DS profile are used")
    p.add_argument("--import-from", help="import specifier of the components (npm package or folder alias); needed for react, "
                                         "and for vue unless ds.json > components.vue.package is an npm name")
    p.add_argument("--force", action="store_true", help="replace component files that already exist (hand edits are lost); UNMAPPED.md and html/INDEX.md are always rewritten")
    a = ap.parse_args()
    cfg, d = profile(a)
    {"build": cmd_build, "check": cmd_check, "find": cmd_find, "show": cmd_show, "by-figma": cmd_by_figma, "set": cmd_set, "scan": cmd_scan, "patterns": cmd_patterns,
     "deviations": cmd_deviations, "export-code-connect": cmd_export}[a.cmd](cfg, d, a)


if __name__ == "__main__":
    main()
