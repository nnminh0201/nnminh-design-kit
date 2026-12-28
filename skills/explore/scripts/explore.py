#!/usr/bin/env python3
"""Design explorations: two to four directions for one design question, a comparison page and the decision.

Commands:
  explore.py init <slug> --title "..." [--question "..."] [--directions 3] [--app acme-web] [--axes density,layout,motion] [--canvas [--screen desktop|phone]]
      Create <paths.explorations>/<slug>/: brief.md, directions.json and one HTML page per direction
      (a/index.html, b/index.html, ...) with the DS CSS embedded, theming defaults on <html>, the
      version label and an "exploration" banner. Never overwrites: an existing folder is an error.
      --axes (any subset): named axes of difference on top of the structural difference. Values come
      from the DS only: density = ds.json > theming.density.values, layout = page pattern ids of the
      catalogue, motion = duration tokens under tokens.roles.duration and, when the DS has a
      tokens.roles.easing role, an optional easing token per direction (key "easing" in axes; with
      easing alone the motion axis carries the easing value only). A density or motion axis the DS
      offers no values for is an error (motion: neither role has tokens).
      --canvas: directions for a Claude Design canvas instead of HTML pages: board/Main.dc.html (a),
      board/B.dc.html, ... Each is markup only; the DS CSS is linked, not embedded.
  explore.py board <slug> --out <folder>
      For --canvas explorations: check, then write the canvas files (project/canvas.json, the artboards and the
      current DS CSS with its fonts) into an empty folder outside the repository and print the list for the
      artifact tool. Uploads nothing.
  explore.py board <slug> --url <canvas link>
      Record the canvas link after it was created. From then on the canvas is the live copy.
  explore.py check <slug>
      Validate the exploration: every direction page exists, embeds the DS markers and the version meta,
      has no raw hex/rgb colours outside the DS block; directions.json has a name, summary, pros, cons
      and effort for every direction; statuses agree with the decision; every chosen axis has a value
      the DS offers (motion: a duration token and, when given, an easing token of the DS) (a layout outside the catalogue patterns is a WARN). Exit 1 on error.
  explore.py compare <slug>
      Write compare.html: the directions side by side (or one at a time) in a phone, tablet or desktop
      frame, with summary, pros, cons, risks and DS fit under each (and "axis: value" when the exploration
      has axes). Opens from the folder (file://).
  explore.py choose <slug> <id> --reason "..." [--by "name"] [--merge "b: keep the filter bar" ...]
      Record the human decision: the chosen direction becomes "chosen", the others "rejected" (or keep
      "merged" parts with --merge), write decision.md and refresh compare.html. Run only after the user
      picked a direction; the skill never chooses.
  explore.py list
      List explorations with their status and chosen direction.
  explore.py --selftest
      Run the built-in tests.

Never commits, pushes, publishes or sends anything.
"""
import argparse
import datetime as dt
import html
import json
import re
import shutil
import sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KIT / "scripts"))
from kitconf import load, t, for_app, css_tokens, ds_path  # noqa: E402
from dshtml import ds_css, wrap_css, html_attrs, version_meta  # noqa: E402

LETTERS = "abcd"
STATUSES = ("draft", "chosen", "rejected", "merged")
SLUG = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
RAW_COLOUR = re.compile(r"#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(")
E = html.escape
AXES = ("density", "layout", "motion")
SCREENS = {"desktop": (1440, 900), "phone": (390, 844)}
CANVAS_URL = re.compile(r"^https://claude\.(?:ai|com)/(?:code/)?artifact/[A-Za-z0-9-]+$")
SUPPORT = '<script src="./support.js"></script>'


def die(msg):
    print("ERROR: " + msg)
    sys.exit(1)


def folder(cfg, slug, must_exist=True):
    if not SLUG.match(slug):
        die("slug must be lowercase letters, digits and hyphens: %r" % slug)
    d = Path(cfg["_root"]) / cfg["paths"]["explorations"] / slug
    if must_exist and not (d / "directions.json").is_file():
        die("exploration not found: %s (run init first)" % d)
    return d


def read_json(d):
    return json.loads((d / "directions.json").read_text(encoding="utf-8"))


def write_json(d, data):
    (d / "directions.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def today():
    return dt.date.today().isoformat()


def page_path(data, letter):
    """The file of one direction, relative to the exploration folder."""
    if data.get("canvas"):
        return Path("board") / ("Main.dc.html" if letter == "a" else letter.upper() + ".dc.html")
    return Path(letter) / "index.html"


# ---------- axes of difference ----------

def ds_pattern_ids(cfg):
    """Page pattern ids of the DS catalogue: catalog.json > patterns, else catalog.md '## Patterns' and ds.json > patterns."""
    ds, dd = cfg.get("_ds"), cfg.get("_ds_dir")
    if not ds or not dd:
        return []
    sys.path.insert(0, str(KIT / "skills" / "document" / "scripts"))
    import catalog  # noqa: E402
    pats = None
    cj = Path(dd) / (ds.get("catalog_json") or "catalog.json")
    if cj.is_file():
        try:
            pats = json.loads(cj.read_text(encoding="utf-8")).get("patterns")
        except (OSError, ValueError, AttributeError):
            pats = None
    if pats is None:
        md = Path(dd) / (ds.get("catalog") or "catalog.md")
        pats = catalog.all_patterns(ds, md.read_text(encoding="utf-8") if md.is_file() else "")
    return [p["id"] for p in pats if isinstance(p, dict) and p.get("id")]


def axis_options(cfg):
    """{axis: [values the DS offers]}: density = ds.json > theming.density.values, layout = catalogue page pattern ids,
    motion = names of the duration tokens (tokens.roles.duration prefix) defined in the DS CSS bundle,
    easing = names of the easing tokens (tokens.roles.easing prefix); easing is the second value of the motion axis,
    never an axis of its own."""
    ds = cfg.get("_ds") or {}
    dens = ((ds.get("theming") or {}).get("density") or {})
    roles = (ds.get("tokens") or {}).get("roles") or {}
    toks = css_tokens(cfg) if roles.get("duration") or roles.get("easing") else {}

    def with_prefix(role):
        prefix = roles.get(role)
        return sorted(n for n in toks if n.startswith(prefix)) if prefix else []
    return {"density": [str(v) for v in (dens.get("values") or []) if str(v).strip()] if isinstance(dens, dict) else [],
            "layout": ds_pattern_ids(cfg), "motion": with_prefix("duration"), "easing": with_prefix("easing")}


AXIS_SOURCE = {"density": "ds.json > theming.density.values", "layout": "catalogue page patterns",
               "motion": "tokens.roles.duration", "easing": "tokens.roles.easing"}


def axis_offered(opts, ax):
    """True when the DS offers values for the axis (motion: duration or easing tokens)."""
    return bool(opts.get(ax)) or (ax == "motion" and bool(opts.get("easing")))


def axis_keys(opts, axes):
    """The value keys one direction carries in "axes": one per axis, except motion, which is "motion" (a duration
    token) when the DS has duration tokens and "easing" (an easing token) when it has easing tokens."""
    keys = []
    for ax in axes:
        if ax == "motion":
            keys += [k for k, o in (("motion", opts.get("motion")), ("easing", opts.get("easing"))) if o]
        else:
            keys.append(ax)
    return keys


def axis_errors(options, axes, direction):
    """ERROR messages for the axis values of one direction: an axis outside density/layout/motion, an empty value,
    a density or motion axis the DS offers no values for, a density, duration or easing value the DS does not offer.
    A layout value outside the catalogue patterns is not an error (check_errors warns about it). The easing value of
    the motion axis is optional next to a duration token (older files have none), required when the DS has no
    duration tokens."""
    i = direction.get("id", "?")
    vals = direction.get("axes") if isinstance(direction.get("axes"), dict) else {}
    errs = []
    for ax in axes:
        if ax not in AXES:
            errs.append("direction %s: unknown axis %r (axes: %s)" % (i, ax, ", ".join(AXES)))
            continue
        opts = options.get(ax) or []
        if ax in ("density", "motion") and not axis_offered(options, ax):
            src = AXIS_SOURCE[ax] if ax == "density" else "tokens.roles.duration and tokens.roles.easing"
            errs.append("direction %s: axis %s has no DS values (%s is empty or missing); drop the axis" % (i, ax, src))
            continue
        v = str(vals.get(ax) or "").strip()
        if ax == "motion":
            eopts = options.get("easing") or []
            if opts and not v:
                errs.append("direction %s: axis motion is empty (choose from: %s)" % (i, ", ".join(opts)))
            elif v and v not in opts:
                errs.append("direction %s: motion %r is not a DS duration token (%s: %s)"
                            % (i, v, AXIS_SOURCE["motion"], ", ".join(opts) or "none"))
            e = str(vals.get("easing") or "").strip()
            if not opts and not e:
                errs.append("direction %s: axis motion is empty (choose an easing from: %s)" % (i, ", ".join(eopts)))
            elif e and e not in eopts:
                errs.append("direction %s: easing %r is not a DS easing token (%s: %s)"
                            % (i, e, AXIS_SOURCE["easing"], ", ".join(eopts) or "none"))
            continue
        if not v:
            errs.append("direction %s: axis %s is empty (choose from: %s)" % (i, ax, ", ".join(opts) or "a page pattern"))
        elif ax == "density" and v not in opts:
            errs.append("direction %s: %s %r is not a DS value (%s: %s)" % (i, ax, v, AXIS_SOURCE[ax], ", ".join(opts)))
    return errs


def parse_axes(text):
    """--axes "density,layout" -> ["density", "layout"] (order kept, duplicates dropped); an unknown axis stops."""
    out = []
    for ax in (x.strip().lower() for x in (text or "").split(",")):
        if not ax:
            continue
        if ax not in AXES:
            die("unknown axis %r in --axes (choose from %s)" % (ax, ", ".join(AXES)))
        if ax not in out:
            out.append(ax)
    if not out:
        die("--axes is empty (choose from %s)" % ", ".join(AXES))
    return out


# ---------- init ----------

def direction_page(cfg, title, letter, css):
    meta = version_meta(cfg)
    meta_tag = '<meta name="%s" content="%s">' % (E(meta[0]), E(meta[1])) if meta else ""
    label = E(meta[2]) if meta else ""
    lang = cfg.get("language", "en")
    banner = E(t(cfg, "explore.banner", letter=letter.upper()))
    return """<!doctype html>
<html lang="{lang}"{attrs}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
{meta}
<meta name="kit-exploration" content="{letter}">
<title>{letter_up} · {title}</title>
<style>{css}</style>
<style>
/* Exploration page. Build this direction with DS classes and tokens only (catalog.md, rules.md).
   No raw colours, no CSS over DS components. Keep it light: enough to judge the idea, not a finished prototype. */
.kit-explore-banner {{ position: sticky; top: 0; z-index: 10; padding: 6px 12px; font: 600 12px/1.4 system-ui, sans-serif;
  background: var(--muted, #f4f4f5); color: var(--muted-foreground, #52525b); border-bottom: 1px solid var(--border, #e4e4e7); }}
</style>
</head>
<body>
<div class="kit-explore-banner" data-kit-banner>{banner}</div>
<main id="main">
  <!-- Direction {letter_up}: build the screens of this direction here. -->
</main>
<footer><span class="app-version">{label}</span></footer>
</body>
</html>
""".format(lang=E(lang), attrs=html_attrs(cfg), meta=meta_tag, letter=letter, letter_up=letter.upper(),
           title=E(title), css=wrap_css(cfg, css), banner=banner, label=label)


# ---------- canvas (Claude Design) ----------

def ds_folder(cfg):
    """Folder name of the DS on the canvas: ds.json > name as [a-z0-9-]."""
    return re.sub(r"[^a-z0-9]+", "-", str(cfg["_ds"].get("name") or "").lower()).strip("-")[:64] or "ds"


def css_link(cfg):
    return '<link rel="stylesheet" href="ds/%s/ds.css">' % ds_folder(cfg)


def artboard(cfg, title, letter, screen):
    meta = version_meta(cfg)
    w, h = SCREENS[screen]
    size = "min-height: %dpx" % h if screen == "desktop" else "width: %dpx; height: %dpx; overflow: hidden" % (w, h)
    return """<!doctype html>
<html lang="{lang}"{attrs}>
<head>
<meta charset="utf-8">
<title>{letter} · {title}</title>
{support}
{link}
{meta}
</head>
<body>
<x-dc>
<helmet>
<style>
body{{margin:0}}
</style>
</helmet>
<div{attrs} style="{size}; box-sizing: border-box; display: flex; flex-direction: column">
<!-- Direction {letter}: DS classes and tokens only, written as plain markup so it can be edited on the canvas. -->
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":{w},"height":{h}}}}}'>
class Component extends DCLogic {{
  renderVals() {{ return {{}}; }}
}}
</script>
</body>
</html>
""".format(lang=E(cfg.get("language", "en")), attrs=html_attrs(cfg), letter=letter.upper(), title=E(title), support=SUPPORT,
           link=css_link(cfg), meta='<meta name="%s" content="%s">' % (E(meta[0]), E(meta[1])) if meta else "",
           size=size, w=w, h=h)


def canvas_index(cfg, data, now):
    """project/canvas.json: one frame per direction in a row, and a note under each with its trade-offs."""
    w, h = SCREENS[data["canvas"]["screen"]]
    step = max(w, 420) + 80
    boards, notes, order = {}, {}, []
    for n, x in enumerate(data["directions"]):
        name = page_path(data, x["id"]).name
        order.append(name)
        boards[name] = {"x": n * step, "y": 0, "w": w, "h": h, "title": "%s · %s" % (x["id"].upper(), x["name"])}
        if data["canvas"]["screen"] == "desktop":
            boards[name]["expand"] = "fill"
        lines = [x["summary"]]
        for k in ("pros", "cons", "risks"):
            vals = [str(v) for v in x.get(k) or [] if str(v).strip()]
            if vals:
                lines += ["", t(cfg, "explore." + k)] + ["- " + v for v in vals]
        notes["note-" + x["id"]] = {"x": n * step, "y": h + 120, "w": min(max(w, 420), 800), "size": 28, "text": "\n".join(lines)}
    return {"v": 3, "createdOnFiles": {"v": 1, "at": now}, "title": data["title"], "launch": {"view": "canvas"}, "pages": [],
            "boards": boards, "order": order, "notes": notes, "designSystems": []}


def cmd_board(cfg, a):
    d = folder(cfg, a.slug)
    data = read_json(d)
    if not data.get("canvas"):
        die("%s has HTML pages, not a canvas (init --canvas makes one)" % a.slug)
    if a.url:
        if not CANVAS_URL.match(a.url):
            die("--url must be the canvas link: https://claude.ai/artifact/<id>")
        data["canvas"]["url"] = a.url
        write_json(d, data)
        print("Recorded the canvas: %s" % a.url)
        return
    if not a.out:
        die("give --out <folder> or --url <canvas link>")
    if data["canvas"].get("url"):
        die("the canvas exists and may hold the user's edits: %s\nRead it and change it there (references/canvas.md)." % data["canvas"]["url"])
    errs, warns = check_errors(cfg, d, data)
    for m in ["WARN: " + w for w in warns] + ["ERROR: " + e for e in errs]:
        print(m)
    if errs:
        die("fix the exploration first")
    out = Path(a.out).resolve()
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        die("--out must be a new or empty folder: %s" % out)
    if Path(cfg["_root"]).resolve() in [out] + list(out.parents):
        die("--out must be outside the repository: the DS CSS copy is not committed")
    css = ds_css(cfg)
    if not css:
        die("no DS CSS bundle found (ds.json > css.bundle)")
    ds_out = out / "project" / "ds" / ds_folder(cfg)
    ds_out.mkdir(parents=True)
    (ds_out / "ds.css").write_text(css + "\n", encoding="utf-8")
    src = Path(ds_path(cfg, cfg["_ds"]["css"]["bundle"])).resolve().parent
    for ref in sorted(set(re.findall(r"""url\(\s*["']?([^"')\s]+)""", css))):
        rel = re.split(r"[?#]", ref)[0]
        if not rel or rel.startswith("/") or re.match(r"[a-z][a-z0-9+.-]*:", rel, re.I):
            continue
        f = (src / rel).resolve()
        if src not in f.parents or not f.is_file():
            print("WARN: not copied, the DS CSS names it: %s" % ref)
            continue
        target = ds_out / f.relative_to(src)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, target)
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    (out / "project" / "canvas.json").write_text(json.dumps(canvas_index(cfg, data, now), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for x in data["directions"]:
        p = page_path(data, x["id"])
        shutil.copyfile(d / p, out / "project" / p.name)
    print(json.dumps([{"as": f.relative_to(out).as_posix(), "path": str(f)} for f in sorted(out.rglob("*")) if f.is_file()], ensure_ascii=False))
    print("Next: create the canvas and send these files (references/canvas.md), then: board %s --url <canvas link>" % a.slug)


def cmd_init(cfg, a):
    d = folder(cfg, a.slug, must_exist=False)
    if d.exists():
        die("folder exists, nothing written: %s" % d)
    n = a.directions
    if not 2 <= n <= 4:
        die("--directions must be 2, 3 or 4")
    axes = parse_axes(a.axes) if getattr(a, "axes", None) is not None else []
    css = ds_css(cfg)
    if not css:
        die("no DS CSS bundle found (ds.json > css.bundle). Link a DS profile first (kickoff or adopt).")
    if axes:
        opts = axis_options(cfg)
        for ax in axes:
            if ax in ("density", "motion") and not axis_offered(opts, ax):
                src = AXIS_SOURCE[ax] if ax == "density" else "tokens.roles.duration and tokens.roles.easing"
                die("the DS offers no %s values (%s is empty or missing): leave %s out of --axes" % (ax, src, ax))
    d.mkdir(parents=True)
    data = {
        "slug": a.slug, "title": a.title, "question": a.question or "", "app": a.app or "",
        "created": today(), "status": "exploring",
        "directions": [{"id": LETTERS[i], "name": "", "summary": "", "bestFor": "", "pros": [], "cons": [], "risks": [],
                        "dsFit": {"available": [], "missing": []}, "effort": "", "status": "draft"} for i in range(n)],
        "decision": None,
    }
    if getattr(a, "canvas", False):
        data["canvas"] = {"screen": a.screen, "url": ""}
    if axes:
        data = dict(list(data.items())[:6] + [("axes", axes)] + list(data.items())[6:])
        for x in data["directions"]:
            x["axes"] = {k: "" for k in axis_keys(opts, axes)}
    write_json(d, data)
    for i in range(n):
        page = d / page_path(data, LETTERS[i])
        page.parent.mkdir(exist_ok=True)
        page.write_text(artboard(cfg, a.title, LETTERS[i], a.screen) if data.get("canvas") else direction_page(cfg, a.title, LETTERS[i], css),
                        encoding="utf-8")
    axes_line = t(cfg, "explore.briefAxes", axes=", ".join(t(cfg, "explore.axis." + k) for k in axis_keys(opts, axes))) if axes else ""
    (d / "brief.md").write_text(t(cfg, "explore.briefTemplate", title=a.title, question=a.question or "…",
                                  date=today(), app=a.app or "…", axes=axes_line), encoding="utf-8")
    print("Created %s with %d directions: %s" % (d.relative_to(cfg["_root"]), n, ", ".join(LETTERS[:n])))
    print("Next: fill brief.md and directions.json, build each direction page, then check, %s, and ask the user to choose."
          % ("board" if data.get("canvas") else "compare"))


# ---------- check ----------

def artboard_errors(cfg, i, text, css):
    """(errors, raw colours, is empty) of one canvas artboard. css = the DS bundle text, for token names it defines."""
    errs = ["direction %s: %s missing" % (i, label) for needle, label in (
        (SUPPORT, "the support.js line"), (css_link(cfg), "the DS stylesheet link (%s)" % css_link(cfg)),
        ("<x-dc>", "<x-dc>"), ("data-dc-script", "the data-dc-script block")) if needle not in text]
    prefix = (cfg["_ds"].get("tokens") or {}).get("prefix")
    if prefix and css:   # a misspelt token renders as the inherited value, which nobody notices on a canvas
        known = set(re.findall(r"(--[A-Za-z0-9_-]+)\s*:", css + text))
        unknown = sorted(n for n in set(re.findall(r"var\(\s*(--[A-Za-z0-9_-]+)", text)) if n.startswith(prefix) and n not in known)
        if unknown:
            errs.append("direction %s: not a DS token: %s" % (i, ", ".join(unknown)))
    raw = RAW_COLOUR.findall(re.sub(r"""href="#[^"]*"|url\(\s*["']?#[^)]*\)""", "", text))
    body = re.sub(r"<!--.*?-->|<helmet>.*?</helmet>", "", text.split("<x-dc>", 1)[-1].split("</x-dc>", 1)[0], flags=re.S)
    return errs, raw, len(re.findall(r"<[a-z]", body)) < 2


def check_errors(cfg, d, data):
    errs, warns = [], []
    ids = [x.get("id") for x in data.get("directions", [])]
    if not 2 <= len(ids) <= 4:
        errs.append("an exploration needs 2 to 4 directions (found %d)" % len(ids))
    if len(set(ids)) != len(ids):
        errs.append("direction ids must be unique")
    marker = cfg["_ds"]["css"]["marker"] if cfg.get("_ds") else {"begin": "@ds:begin", "end": "@ds:end"}
    meta = version_meta(cfg)
    names = set()
    css = ds_css(cfg) if data.get("canvas") else ""
    for x in data.get("directions", []):
        i = x.get("id", "?")
        for k in ("name", "summary", "effort"):
            if not str(x.get(k) or "").strip():
                errs.append("direction %s: %s is empty" % (i, k))
        for k in ("pros", "cons"):
            if not [v for v in x.get(k) or [] if str(v).strip()]:
                errs.append("direction %s: list at least one item in %s" % (i, k))
        if x.get("effort") and x["effort"] not in ("S", "M", "L"):
            errs.append("direction %s: effort must be S, M or L" % i)
        if x.get("status") not in STATUSES:
            errs.append("direction %s: status must be one of %s" % (i, ", ".join(STATUSES)))
        if x.get("name"):
            if x["name"].strip().lower() in names:
                errs.append("direction %s: two directions share the name %r" % (i, x["name"]))
            names.add(x["name"].strip().lower())
        page = d / page_path(data, i)
        if not page.is_file():
            errs.append("direction %s: %s missing" % (i, page.relative_to(d)))
            continue
        text = page.read_text(encoding="utf-8")
        if data.get("canvas"):
            board_errs, raw, empty = artboard_errors(cfg, i, text, css)
            errs.extend(board_errs)
            if raw:   # once the canvas exists, a colour can be the user's own edit: prototype maps it to a token
                (warns if data["canvas"].get("url") else errs).append(
                    "direction %s: %d raw colour value(s), e.g. %s" % (i, len(raw), raw[0]))
            if empty:
                warns.append("direction %s: the artboard is still empty" % i)
            continue
        if marker["begin"] not in text or marker["end"] not in text:
            errs.append("direction %s: DS CSS markers missing (%s … %s)" % (i, marker["begin"], marker["end"]))
        if meta and ('name="%s"' % meta[0]) not in text:
            errs.append("direction %s: version <meta name=\"%s\"> missing" % (i, meta[0]))
        outside = re.sub(r"/\*\s*%s.*?%s[^*]*\*/" % (re.escape(marker["begin"]), re.escape(marker["end"])), "", text, flags=re.S)
        outside = re.sub(r"\.kit-explore-banner\s*\{[^}]*\}", "", outside)
        raw = RAW_COLOUR.findall(outside)
        if raw:
            errs.append("direction %s: %d raw colour value(s) outside the DS block, e.g. %s" % (i, len(raw), raw[0]))
        body = re.sub(r"<!--.*?-->", "", text.split("<main", 1)[-1].split("</main>", 1)[0], flags=re.S)
        if not re.search(r"<[a-z]", body.split(">", 1)[-1]):
            warns.append("direction %s: <main> is still empty" % i)
    axes = data.get("axes")
    if axes is not None:
        if not isinstance(axes, list):
            errs.append("axes must be a list of axis names (%s)" % ", ".join(AXES))
        elif axes:
            opts = axis_options(cfg)
            for x in data.get("directions", []):
                errs.extend(axis_errors(opts, axes, x))
                v = str(((x.get("axes") if isinstance(x.get("axes"), dict) else {}) or {}).get("layout") or "").strip()
                if "layout" in axes and v and v not in opts["layout"]:
                    warns.append("direction %s: layout %r is not a page pattern of the DS catalogue (%s)"
                                 % (x.get("id", "?"), v, ", ".join(opts["layout"]) or "none listed"))
    dec = data.get("decision")
    chosen = [x["id"] for x in data.get("directions", []) if x.get("status") == "chosen"]
    if dec:
        if chosen != [dec.get("chosen")]:
            errs.append("decision says %r but chosen direction(s) are %s" % (dec.get("chosen"), chosen or "none"))
        if not str(dec.get("reason") or "").strip():
            errs.append("decision has no reason")
    elif chosen:
        errs.append("direction %s is chosen but no decision is recorded (use choose)" % chosen[0])
    return errs, warns


def cmd_check(cfg, a):
    d = folder(cfg, a.slug)
    errs, warns = check_errors(cfg, d, read_json(d))
    for w in warns:
        print("WARN:", w)
    for e in errs:
        print("ERROR:", e)
    print("Exploration OK" if not errs else "%d error(s)" % len(errs))
    sys.exit(1 if errs else 0)


# ---------- compare ----------

def ul(items):
    items = [i for i in items or [] if str(i).strip()]
    return "<ul>%s</ul>" % "".join("<li>%s</li>" % E(str(i)) for i in items) if items else '<p class="none">—</p>'


def axes_block(cfg, data, x):
    """'axis: value' lines of one direction for compare.html, "" when the exploration has no axes."""
    axes = [ax for ax in data.get("axes") or [] if ax in AXES] if isinstance(data.get("axes"), list) else []
    if not axes:
        return ""
    vals = x.get("axes") if isinstance(x.get("axes"), dict) else {}
    keys = []
    for ax in axes:
        if ax == "motion" and "easing" in vals:   # an easing value, with or without a duration token
            keys += (["motion"] if "motion" in vals else []) + ["easing"]
        else:
            keys.append(ax)
    lines = "".join("<p>%s: %s</p>" % (E(t(cfg, "explore.axis." + k)), E(str(vals.get(k) or "").strip() or "—")) for k in keys)
    return '\n    <dt>%s</dt><dd class="axes">%s</dd>' % (E(t(cfg, "explore.axes")), lines)


def compare_page(cfg, data):
    T = lambda k, **kw: E(t(cfg, "explore." + k, **kw))
    cols = []
    for x in data["directions"]:
        st = x.get("status", "draft")
        fit = x.get("dsFit") or {}
        cols.append("""<article class="dir dir--{st}" data-dir="{id}">
  <header><span class="letter">{ID}</span><h2>{name}</h2><span class="badge">{badge}</span></header>
  <div class="frame"><div class="screen"><iframe src="{id}/index.html" title="{ID} · {name}" loading="lazy"></iframe></div></div>
  <p class="summary">{summary}</p>
  <dl>{axes}
    <dt>{l_best}</dt><dd>{best}</dd>
    <dt>{l_pros}</dt><dd>{pros}</dd>
    <dt>{l_cons}</dt><dd>{cons}</dd>
    <dt>{l_risks}</dt><dd>{risks}</dd>
    <dt>{l_fit}</dt><dd><p>{l_avail}: {avail}</p><p>{l_missing}: {missing}</p></dd>
    <dt>{l_effort}</dt><dd>{effort}</dd>
  </dl>
  <a class="open" href="{id}/index.html" target="_blank" rel="noopener">{l_open}</a>
</article>""".format(
            st=E(st), id=E(x["id"]), ID=E(x["id"].upper()), name=E(x.get("name") or "—"), axes=axes_block(cfg, data, x),
            badge=T("status." + st), summary=E(x.get("summary") or ""),
            l_best=T("bestFor"), best=E(x.get("bestFor") or "—"),
            l_pros=T("pros"), pros=ul(x.get("pros")), l_cons=T("cons"), cons=ul(x.get("cons")),
            l_risks=T("risks"), risks=ul(x.get("risks")), l_fit=T("dsFit"),
            l_avail=T("available"), avail=E(", ".join(fit.get("available") or []) or "—"),
            l_missing=T("missing"), missing=E(", ".join(fit.get("missing") or []) or "—"),
            l_effort=T("effort"), effort=E(x.get("effort") or "—"), l_open=T("open")))
    dec = data.get("decision")
    decision = ""
    if dec:
        merged = "".join("<li>%s</li>" % E(m) for m in dec.get("merge") or [])
        decision = '<section class="decision"><h2>{h}</h2><p>{chosen}</p><p>{reason}</p>{merged}<p class="meta">{meta}</p></section>'.format(
            h=T("decisionTitle"), chosen=T("decisionChosen", id=dec["chosen"].upper(),
                                            name=next((x.get("name") or "" for x in data["directions"] if x["id"] == dec["chosen"]), "")),
            reason=E(dec.get("reason") or ""), merged=("<ul>%s</ul>" % merged) if merged else "",
            meta=T("decisionMeta", by=dec.get("by") or "—", on=dec.get("on") or ""))
    return """<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · {l_compare}</title>
<style>
:root {{ --kit-bg: #f6f6f7; --kit-panel: #fff; --kit-fg: #18181b; --kit-muted: #52525b; --kit-line: #e4e4e7; --kit-accent: #1d4ed8; --kit-ok: #047857; --kit-off: #a1a1aa; color-scheme: light; }}
@media (prefers-color-scheme: dark) {{ :root {{ --kit-bg: #0b0b0d; --kit-panel: #16161a; --kit-fg: #f4f4f5; --kit-muted: #a1a1aa; --kit-line: #2a2a30; --kit-accent: #93b4ff; --kit-ok: #34d399; --kit-off: #71717a; color-scheme: dark; }} }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: var(--kit-bg); color: var(--kit-fg); font: 15px/1.5 system-ui, -apple-system, "Segoe UI", sans-serif; }}
.top {{ padding: 24px 24px 8px; max-width: 1600px; margin: 0 auto; }}
h1 {{ margin: 0 0 4px; font-size: 22px; }}
.question {{ margin: 0; color: var(--kit-muted); max-width: 70ch; }}
.bar {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 16px 0 0; }}
.bar button {{ font: inherit; font-size: 13px; padding: 6px 12px; border-radius: 999px; border: 1px solid var(--kit-line); background: var(--kit-panel); color: var(--kit-fg); cursor: pointer; }}
.bar button[aria-pressed="true"] {{ background: var(--kit-fg); color: var(--kit-bg); }}
.grid {{ display: grid; grid-template-columns: repeat({n}, minmax(0, 1fr)); gap: 16px; padding: 16px 24px 32px; max-width: 1600px; margin: 0 auto; }}
.grid.one {{ grid-template-columns: minmax(0, 1fr); }}
.grid.one .dir:not(.is-shown) {{ display: none; }}
.dir {{ background: var(--kit-panel); border: 1px solid var(--kit-line); border-radius: 12px; padding: 14px; min-width: 0; }}
.dir--chosen {{ border-color: var(--kit-ok); box-shadow: 0 0 0 2px var(--kit-ok); }}
.dir--rejected {{ opacity: .72; }}
.dir header {{ display: flex; align-items: center; gap: 8px; }}
.letter {{ width: 26px; height: 26px; border-radius: 50%; display: grid; place-items: center; font-weight: 700; font-size: 13px; background: var(--kit-fg); color: var(--kit-bg); flex: none; }}
.dir h2 {{ margin: 0; font-size: 16px; flex: 1; min-width: 0; }}
.badge {{ font-size: 12px; padding: 2px 8px; border-radius: 999px; border: 1px solid var(--kit-line); color: var(--kit-muted); white-space: nowrap; }}
.dir--chosen .badge {{ color: var(--kit-ok); border-color: var(--kit-ok); }}
.frame {{ margin: 12px 0; border: 1px solid var(--kit-line); border-radius: 8px; overflow: hidden; background: var(--kit-bg); }}
.screen {{ position: relative; width: 100%; }}
.screen iframe {{ position: absolute; top: 0; left: 0; border: 0; background: #fff; transform-origin: 0 0; }}
.summary {{ margin: 0 0 8px; }}
dl {{ margin: 0; font-size: 13px; }}
dt {{ font-weight: 600; margin-top: 8px; }}
dd {{ margin: 2px 0 0; color: var(--kit-muted); }}
dd ul {{ margin: 0; padding-left: 18px; }}
dd p {{ margin: 0; }}
.none {{ margin: 0; }}
.open {{ display: inline-block; margin-top: 12px; font-size: 13px; color: var(--kit-accent); }}
.decision {{ max-width: 1600px; margin: 0 auto 32px; padding: 0 24px; }}
.decision h2 {{ font-size: 16px; margin: 0 0 4px; }}
.decision p {{ margin: 0 0 4px; }}
.decision .meta {{ color: var(--kit-muted); font-size: 13px; }}
@media (max-width: 900px) {{ .grid {{ grid-template-columns: minmax(0, 1fr); }} }}
</style>
</head>
<body>
<div class="top">
  <h1>{title}</h1>
  <p class="question">{question}</p>
  <div class="bar" role="toolbar" aria-label="{l_view}">
    <button type="button" data-vp="390" aria-pressed="false">{l_phone}</button>
    <button type="button" data-vp="768" aria-pressed="false">{l_tablet}</button>
    <button type="button" data-vp="1280" aria-pressed="true">{l_desktop}</button>
    <button type="button" data-layout="side" aria-pressed="true">{l_side}</button>
    {one}
  </div>
</div>
{decision}
<div class="grid" id="grid">
{cols}
</div>
<script>
(function () {{
  var vp = 1280, grid = document.getElementById('grid');
  var ratio = {{390: 844, 768: 1024, 1280: 800}};
  function fit() {{
    document.querySelectorAll('.screen').forEach(function (s) {{
      var w = s.clientWidth, scale = w / vp, f = s.querySelector('iframe');
      f.style.width = vp + 'px'; f.style.height = ratio[vp] + 'px'; f.style.transform = 'scale(' + scale + ')';
      s.style.height = Math.round(ratio[vp] * scale) + 'px';
    }});
  }}
  document.querySelectorAll('[data-vp]').forEach(function (b) {{
    b.addEventListener('click', function () {{
      vp = +b.getAttribute('data-vp');
      document.querySelectorAll('[data-vp]').forEach(function (x) {{ x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); }});
      fit();
    }});
  }});
  document.querySelectorAll('[data-layout], [data-show]').forEach(function (b) {{
    b.addEventListener('click', function () {{
      var show = b.getAttribute('data-show');
      grid.classList.toggle('one', !!show);
      document.querySelectorAll('.dir').forEach(function (d) {{ d.classList.toggle('is-shown', d.getAttribute('data-dir') === show); }});
      document.querySelectorAll('[data-layout], [data-show]').forEach(function (x) {{ x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); }});
      fit();
    }});
  }});
  window.addEventListener('resize', fit);
  fit();
}})();
</script>
</body>
</html>
""".format(lang=E(cfg.get("language", "en")), title=E(data.get("title") or data["slug"]), l_compare=T("compareTitle"),
           question=E(data.get("question") or ""), n=len(data["directions"]), l_view=T("view"),
           l_phone=T("phone"), l_tablet=T("tablet"), l_desktop=T("desktop"), l_side=T("sideBySide"),
           one="".join('<button type="button" data-show="%s" aria-pressed="false">%s</button>' % (E(x["id"]), T("only", id=x["id"].upper()))
                       for x in data["directions"]),
           decision=decision, cols="\n".join(cols))


def cmd_compare(cfg, a):
    d = folder(cfg, a.slug)
    if read_json(d).get("canvas"):
        die("the canvas is the comparison page: use board")
    (d / "compare.html").write_text(compare_page(cfg, read_json(d)), encoding="utf-8")
    print("Wrote %s" % (d / "compare.html").relative_to(cfg["_root"]))


# ---------- choose ----------

def cmd_choose(cfg, a):
    d = folder(cfg, a.slug)
    data = read_json(d)
    ids = [x["id"] for x in data["directions"]]
    if a.id not in ids:
        die("unknown direction %r (have %s)" % (a.id, ", ".join(ids)))
    if not a.reason.strip():
        die("--reason is required: write why the user chose this direction")
    ctx_dir = Path(cfg["_root"]) / cfg["paths"]["context"]
    if ctx_dir.is_dir() and not (a.by or "").strip():
        die("--by is required: the project keeps a decision log (%s) and an approved decision names who decided" % cfg["paths"]["context"])
    errs, _ = check_errors(cfg, d, data)
    errs = [e for e in errs if "decision" not in e and "chosen" not in e]
    if errs:
        for e in errs:
            print("ERROR:", e)
        die("fix the exploration before recording a decision")
    merged_ids = {m.split(":", 1)[0].strip().lower() for m in a.merge or []}
    for x in data["directions"]:
        x["status"] = "chosen" if x["id"] == a.id else ("merged" if x["id"] in merged_ids else "rejected")
    data["decision"] = {"chosen": a.id, "reason": a.reason.strip(), "by": a.by or "", "on": today(), "merge": a.merge or []}
    data["status"] = "decided"
    write_json(d, data)
    chosen = next(x for x in data["directions"] if x["id"] == a.id)
    lines = [t(cfg, "explore.decisionMdTitle", title=data.get("title") or a.slug), "",
             t(cfg, "explore.decisionMdChosen", id=a.id.upper(), name=chosen.get("name") or ""), "",
             t(cfg, "explore.decisionMdReason", reason=a.reason.strip()), ""]
    if a.merge:
        lines += [t(cfg, "explore.decisionMdMerge"), ""] + ["- " + m for m in a.merge] + [""]
    lines += [t(cfg, "explore.decisionMdRejected"), ""]
    lines += ["- %s · %s" % (x["id"].upper(), x.get("name") or "") for x in data["directions"] if x["status"] == "rejected"] or ["- —"]
    lines += ["", t(cfg, "explore.decisionMdMeta", by=a.by or "—", on=today()), ""]
    (d / "decision.md").write_text("\n".join(lines), encoding="utf-8")
    if not data.get("canvas"):
        (d / "compare.html").write_text(compare_page(cfg, data), encoding="utf-8")
    print("Recorded: %s chose %s (%s). Wrote decision.md%s." % (a.by or "user", a.id.upper(), chosen.get("name") or "",
                                                                "" if data.get("canvas") else " and compare.html"))
    if ctx_dir.is_dir():
        sys.path.insert(0, str(KIT / "skills" / "context" / "scripts"))
        import decisions  # noqa: E402
        others = ["%s · %s: %s" % (x["id"].upper(), x.get("name") or "", x["status"]) for x in data["directions"] if x["id"] != a.id]
        did, path = decisions.add_decision(
            cfg, "%s: %s" % (data.get("title") or a.slug, chosen.get("name") or a.id.upper()), status="approved",
            scope=",".join(v for v in [data.get("app") or "", "exploration:" + a.slug] if v),
            source=str((d / "decision.md").relative_to(cfg["_root"])), context=data.get("question") or "",
            decision=(chosen.get("summary") or "") + "\n\n" + a.reason.strip()
                     + ("".join("\n- " + m for m in a.merge) if a.merge else ""),
            alternatives="\n".join("- " + o for o in others), by=a.by.strip())
        print("Decision log: %s (approved) %s" % (did, path.relative_to(cfg["_root"])))
    print("Next: prototype, with %s as the approved direction." % (d.relative_to(cfg["_root"]) / page_path(data, a.id)).as_posix())


def cmd_list(cfg, a):
    base = Path(cfg["_root"]) / cfg["paths"]["explorations"]
    rows = []
    for f in sorted(base.glob("*/directions.json")) if base.is_dir() else []:
        data = json.loads(f.read_text(encoding="utf-8"))
        dec = data.get("decision") or {}
        rows.append("%-28s %-10s %-3s %s" % (data.get("slug"), data.get("status", "?"), (dec.get("chosen") or "-").upper(), data.get("title") or ""))
    print("\n".join(rows) if rows else "No explorations in %s" % cfg["paths"]["explorations"])


# ---------- selftest ----------

def _quiet(fn, *a):
    """(exit code or None, printed text) of fn(*a) with stdout captured; die() is caught."""
    import contextlib, io
    buf, code = io.StringIO(), None
    with contextlib.redirect_stdout(buf):
        try:
            fn(*a)
        except SystemExit as e:
            code = e.code
    return code, buf.getvalue()


def _fixture(duration=True, easing=False):
    import tempfile
    d = Path(tempfile.mkdtemp(prefix="explore-selftest-"))
    (d / "ds" / "acme" / "dist").mkdir(parents=True)
    roles = {"bg": "--a-bg-"}
    css = ":root{--a-bg-page:#fff;--a-space-4:16px"
    if duration:
        roles["duration"] = "--a-duration-"
        css += ";--a-duration-fast:120ms;--a-duration-slow:300ms"
    if easing:
        roles["easing"] = "--a-ease-"
        css += ";--a-ease-out:cubic-bezier(0,0,.2,1);--a-ease-standard:cubic-bezier(.4,0,.2,1)"
    (d / "ds" / "acme" / "dist" / "acme.css").write_text(css + "}\n.a-btn{padding:8px}\n", encoding="utf-8")
    (d / "ds" / "acme" / "ds.json").write_text(json.dumps({
        "name": "acme", "label": "Acme DS", "version": "1.0.0", "css": {"bundle": "dist/acme.css"},
        "tokens": {"prefix": "--a-", "roles": roles},
        "theming": {"density": {"attr": "data-density", "values": ["comfortable", "compact"], "default": "comfortable"}}}),
        encoding="utf-8")
    (d / "ds" / "acme" / "catalog.md").write_text(
        "# Catalogue\n\n## Components\n\n### Button\n\n- Class: `.a-btn`\n\n## Patterns\n\n### Master detail\n\n"
        "- Class: `.a-split`\n\n### App shell\n\n- Class: `.a-app`\n", encoding="utf-8")
    (d / "kit.config.json").write_text(json.dumps({"ds": "ds/acme", "language": "en"}), encoding="utf-8")
    return d, load(d)


def _ns(slug, axes=None, n=2):
    return argparse.Namespace(slug=slug, title="Triage", question="How should a team triage tasks?", directions=n,
                              app="acme-web", axes=axes, canvas=False, screen="desktop")


def _fill(d, axes):
    data = read_json(d)
    for x, name in zip(data["directions"], ("Grouped list", "Board")):
        x.update(name=name, summary="One idea.", pros=["fast"], cons=["dense"], effort="S")
        if "axes" in x:
            x["axes"].update(axes.get(x["id"], {}))
    write_json(d, data)
    return data


def canvas_selftest():
    import tempfile
    d, cfg = _fixture()
    dist = d / "ds" / "acme" / "dist"
    (dist / "fonts").mkdir()
    (dist / "fonts" / "a.woff2").write_bytes(b"font")
    with (dist / "acme.css").open("a", encoding="utf-8") as f:
        f.write("@font-face{font-family:A;src:url('fonts/a.woff2?v=1')}.i{background:url(data:image/png;base64,AA)}.o{background:url(../ds.json)}\n")
    ns = _ns("cv", n=3)
    ns.canvas = True
    code, out = _quiet(cmd_init, cfg, ns)
    assert code is None and "board" in out, out
    x = folder(cfg, "cv")
    assert sorted(p.name for p in (x / "board").iterdir()) == ["B.dc.html", "C.dc.html", "Main.dc.html"] and not (x / "a").exists()
    assert max(p.stat().st_size for p in (x / "board").iterdir()) < 2000 and "--a-bg-page" not in (x / "board/B.dc.html").read_text()
    data = read_json(x)
    for v, name in zip(data["directions"], ("List", "Board", "Focus")):
        v.update(name=name, summary="One idea.", pros=["fast"], cons=["dense"], effort="S")
    write_json(x, data)
    errs, warns = check_errors(cfg, x, data)
    assert errs == [] and len([w for w in warns if "empty" in w]) == 3, (errs, warns)
    b = x / "board" / "B.dc.html"
    base = b.read_text(encoding="utf-8").replace("</div>\n</x-dc>", '<a class="a-btn" href="#add">Go</a></div>\n</x-dc>')
    b.write_text(base.replace('class="a-btn"', 'class="a-btn" style="color: #ff0000"'), encoding="utf-8")
    assert any("raw colour" in e and "direction b" in e for e in check_errors(cfg, x, data)[0])
    b.write_text(base.replace('class="a-btn"', 'class="a-btn" style="gap: var(--a-space-4); padding: var(--a-space-5)"'), encoding="utf-8")
    assert [e for e in check_errors(cfg, x, data)[0] if "token" in e] == ["direction b: not a DS token: --a-space-5"]
    b.write_text(base.replace(SUPPORT, ""), encoding="utf-8")
    assert any("support.js" in e for e in check_errors(cfg, x, data)[0])
    b.write_text(base, encoding="utf-8")
    errs, warns = check_errors(cfg, x, data)
    assert errs == [] and not any("direction b" in w for w in warns), (errs, warns)
    tmp = Path(tempfile.mkdtemp(prefix="explore-board-"))
    B = lambda **k: argparse.Namespace(slug="cv", out=k.get("out"), url=k.get("url"))
    code, out = _quiet(cmd_board, cfg, B(out=str(x / "out")))
    assert code == 1 and "outside the repository" in out and not (x / "out").exists(), out
    code, out = _quiet(cmd_board, cfg, B(out=str(tmp / "o")))
    assert code is None and "ds.json" in out, out   # a file outside the bundle folder is named, not copied
    files = json.loads(next(line for line in out.splitlines() if line.startswith("[")))
    assert [f["as"] for f in files] == ["project/B.dc.html", "project/C.dc.html", "project/Main.dc.html", "project/canvas.json",
                                        "project/ds/acme/ds.css", "project/ds/acme/fonts/a.woff2"], files
    idx = json.loads((tmp / "o/project/canvas.json").read_text(encoding="utf-8"))
    assert idx["order"] == ["Main.dc.html", "B.dc.html", "C.dc.html"] and idx["boards"]["B.dc.html"]["title"] == "B · Board"
    assert idx["boards"]["B.dc.html"]["x"] >= idx["boards"]["Main.dc.html"]["w"] + 80 and "- fast" in idx["notes"]["note-a"]["text"]
    code, out = _quiet(cmd_board, cfg, B(out=str(tmp / "o")))
    assert code == 1 and "empty folder" in out, out
    assert _quiet(cmd_board, cfg, B(url="https://example.com/artifact/x"))[0] == 1
    assert _quiet(cmd_board, cfg, B(url="https://claude.ai/artifact/Ab1"))[0] is None
    code, out = _quiet(cmd_board, cfg, B(out=str(tmp / "p")))
    assert code == 1 and "user's edits" in out, "an existing canvas is never rebuilt from the repo copy"
    b.write_text(base.replace('class="a-btn"', 'class="a-btn" style="color: #ff0000"'), encoding="utf-8")
    errs, warns = check_errors(cfg, x, read_json(x))
    assert errs == [] and any("raw colour" in w for w in warns), "a colour the user picked on the canvas does not block the decision"
    assert _quiet(cmd_compare, cfg, B())[0] == 1
    code, out = _quiet(cmd_choose, cfg, argparse.Namespace(slug="cv", id="b", reason="Clear", by="", merge=None))
    assert code is None and "board/B.dc.html" in out and (x / "decision.md").is_file() and not (x / "compare.html").exists(), out
    shutil.rmtree(tmp)
    shutil.rmtree(d)


def selftest():
    canvas_selftest()
    d, cfg = _fixture()
    opts = axis_options(cfg)
    assert opts == {"density": ["comfortable", "compact"], "layout": ["master-detail", "app-shell"],
                    "motion": ["--a-duration-fast", "--a-duration-slow"], "easing": []}, opts
    # axis_errors: a density value the DS does not offer, an empty value, a valid set, layout outside the patterns
    e = axis_errors(opts, ["density"], {"id": "a", "axes": {"density": "roomy"}})
    assert len(e) == 1 and e[0].startswith("direction a:") and "roomy" in e[0] and "compact" in e[0], e
    e = axis_errors(opts, ["layout"], {"id": "b", "axes": {"layout": "  "}})
    assert len(e) == 1 and "empty" in e[0] and "layout" in e[0], e
    assert axis_errors(opts, ["density"], {"id": "a"}) and axis_errors(opts, ["density"], {"id": "a", "axes": {}})
    ok = {"id": "a", "axes": {"density": "compact", "layout": "master-detail", "motion": "--a-duration-fast"}}
    assert axis_errors(opts, ["density", "layout", "motion"], ok) == []
    assert axis_errors(opts, ["layout"], {"id": "a", "axes": {"layout": "kanban"}}) == [], "layout outside: WARN, not ERROR"
    e = axis_errors(opts, ["colour"], {"id": "a", "axes": {"colour": "blue"}})
    assert len(e) == 1 and "colour" in e[0], "an axis outside density, layout, motion is an error"
    # motion on a DS with no duration role: no options, so the axis is an error whatever the value
    d2, cfg2 = _fixture(duration=False)
    opts2 = axis_options(cfg2)
    assert opts2["motion"] == [] and opts2["density"] == ["comfortable", "compact"], opts2
    e = axis_errors(opts2, ["motion"], {"id": "a", "axes": {"motion": "--a-duration-fast"}})
    assert len(e) == 1 and "tokens.roles.duration" in e[0] and "tokens.roles.easing" in e[0], e
    assert opts["easing"] == [], "a duration-only DS has no easing options"
    # motion axis, duration-only DS: one value per direction, exactly as before easing existed
    code, out = _quiet(cmd_init, cfg, _ns("dur", "motion"))
    assert code is None, out
    dd = folder(cfg, "dur")
    ddata = read_json(dd)
    assert all(x["axes"] == {"motion": ""} for x in ddata["directions"]), ddata["directions"]
    assert t(cfg, "explore.briefAxes", axes="Motion") in (dd / "brief.md").read_text(encoding="utf-8")
    ddata = _fill(dd, {"a": {"motion": "--a-duration-fast"}, "b": {"motion": "--a-duration-slow"}})
    assert check_errors(cfg, dd, ddata)[0] == []
    ddata = _fill(dd, {"b": {"easing": "--a-ease-out"}})   # a DS without an easing role: no easing value
    errs = check_errors(cfg, dd, ddata)[0]
    assert len(errs) == 1 and "easing '--a-ease-out' is not a DS easing token" in errs[0] and "none" in errs[0], errs
    # motion axis, DS with duration and easing tokens: both values, easing optional, both validated
    d3, cfg3 = _fixture(easing=True)
    opts3 = axis_options(cfg3)
    assert opts3["motion"] == ["--a-duration-fast", "--a-duration-slow"] and opts3["easing"] == ["--a-ease-out", "--a-ease-standard"], opts3
    code, out = _quiet(cmd_init, cfg3, _ns("both", "density,motion"))
    assert code is None, out
    bd = folder(cfg3, "both")
    bdata = read_json(bd)
    assert bdata["axes"] == ["density", "motion"], bdata["axes"]
    assert all(x["axes"] == {"density": "", "motion": "", "easing": ""} for x in bdata["directions"]), bdata["directions"]
    assert t(cfg3, "explore.briefAxes", axes="Density, Motion, Easing") in (bd / "brief.md").read_text(encoding="utf-8")
    bdata = _fill(bd, {"a": {"density": "compact", "motion": "--a-duration-fast", "easing": "--a-ease-out"},
                       "b": {"density": "compact", "motion": "--a-duration-slow", "easing": ""}})
    assert check_errors(cfg3, bd, bdata)[0] == [], "easing is optional next to a duration token"
    bdata = _fill(bd, {"b": {"easing": "ease-in"}})
    errs = check_errors(cfg3, bd, bdata)[0]
    assert errs == ["direction b: easing 'ease-in' is not a DS easing token (tokens.roles.easing: --a-ease-out, --a-ease-standard)"], errs
    bdata = _fill(bd, {"b": {"easing": "--a-ease-standard"}})
    assert check_errors(cfg3, bd, bdata)[0] == []
    page = compare_page(cfg3, bdata)
    assert "Motion: --a-duration-fast" in page and "Easing: --a-ease-out" in page and "Easing: --a-ease-standard" in page, page[-2500:]
    old = json.loads(json.dumps(bdata))   # an older directions.json: no easing key at all
    for x in old["directions"]:
        x["axes"].pop("easing")
    assert check_errors(cfg3, bd, old)[0] == [], "a file without the easing key still passes"
    assert "Easing" not in compare_page(cfg3, old)
    # motion axis, easing-only DS: the easing value alone
    d4, cfg4 = _fixture(duration=False, easing=True)
    opts4 = axis_options(cfg4)
    assert opts4["motion"] == [] and opts4["easing"] == ["--a-ease-out", "--a-ease-standard"], opts4
    code, out = _quiet(cmd_init, cfg4, _ns("ease", "motion"))
    assert code is None, out
    ed = folder(cfg4, "ease")
    edata = read_json(ed)
    assert all(x["axes"] == {"easing": ""} for x in edata["directions"]), edata["directions"]
    assert t(cfg4, "explore.briefAxes", axes="Easing") in (ed / "brief.md").read_text(encoding="utf-8")
    errs = check_errors(cfg4, ed, edata)[0]
    assert any("axis motion is empty (choose an easing from" in x for x in errs), errs
    edata = _fill(ed, {"a": {"easing": "--a-ease-out"}, "b": {"easing": "--a-ease-standard"}})
    assert check_errors(cfg4, ed, edata)[0] == []
    page = compare_page(cfg4, edata)
    assert "Easing: --a-ease-out" in page and "Motion:" not in page, page[-2500:]
    edata = _fill(ed, {"b": {"easing": "--a-duration-fast"}})
    assert check_errors(cfg4, ed, edata)[0], "a duration token is not an easing token"
    edata["directions"][0]["axes"]["motion"] = "--a-duration-fast"   # no duration role: a duration value is no value
    assert any("not a DS duration token" in x for x in check_errors(cfg4, ed, edata)[0])
    # init --axes: an unknown axis stops with ERROR naming it, nothing written
    code, out = _quiet(cmd_init, cfg, _ns("bad", "density,bogus"))
    assert code == 1 and out.startswith("ERROR:") and "bogus" in out, out
    assert not folder(cfg, "bad", must_exist=False).exists()
    code, out = _quiet(cmd_init, cfg2, _ns("nomotion", "motion"))
    assert code == 1 and out.startswith("ERROR:") and "tokens.roles.duration" in out and "tokens.roles.easing" in out, out
    assert not folder(cfg2, "nomotion", must_exist=False).exists()
    # init --axes density,layout: top-level axes, one empty value per direction, a brief line naming the axes
    code, out = _quiet(cmd_init, cfg, _ns("ax", " density , layout,density"))
    assert code is None, out
    ax = folder(cfg, "ax")
    data = read_json(ax)
    assert data["axes"] == ["density", "layout"], data["axes"]
    assert all(x["axes"] == {"density": "", "layout": ""} for x in data["directions"]), data["directions"]
    brief = (ax / "brief.md").read_text(encoding="utf-8")
    assert t(cfg, "explore.briefAxes", axes="Density, Layout") in brief, brief
    errs, _ = check_errors(cfg, ax, data)
    assert any("axis density is empty" in x for x in errs), errs
    data = _fill(ax, {"a": {"density": "compact", "layout": "master-detail"}, "b": {"density": "roomy", "layout": "kanban"}})
    errs, warns = check_errors(cfg, ax, data)
    assert errs == ["direction b: density 'roomy' is not a DS value (ds.json > theming.density.values: comfortable, compact)"], errs
    assert any(w.startswith("direction b: layout 'kanban'") for w in warns), warns
    data = _fill(ax, {"b": {"density": "comfortable", "layout": "app-shell"}})
    errs, warns = check_errors(cfg, ax, data)
    assert errs == [] and not [w for w in warns if "layout" in w], (errs, warns)
    # compare prints "axis: value" under each direction
    page = compare_page(cfg, data)
    assert "Density: compact" in page and "Layout: master-detail" in page and "Density: comfortable" in page, page[-3000:]
    assert page.count('class="axes"') == 2
    # no --axes: no axes key, no brief line, no axes block (earlier output unchanged)
    code, out = _quiet(cmd_init, cfg, _ns("plain"))
    pl = folder(cfg, "plain")
    pdata = read_json(pl)
    assert "axes" not in pdata and all("axes" not in x for x in pdata["directions"]), pdata
    pbrief = (pl / "brief.md").read_text(encoding="utf-8")
    assert pbrief == t(cfg, "explore.briefTemplate", title="Triage", question="How should a team triage tasks?",
                       date=today(), app="acme-web", axes=""), pbrief
    assert "{axes}" not in pbrief and "axes" not in pbrief.lower()
    pdata = _fill(pl, {})
    assert check_errors(cfg, pl, pdata)[0] == [] and 'class="axes"' not in compare_page(cfg, pdata)
    # locales: same keys in en and vi, the axis texts really translated
    en = json.loads((KIT / "locales" / "en" / "explore.json").read_text(encoding="utf-8"))
    vi = json.loads((KIT / "locales" / "vi" / "explore.json").read_text(encoding="utf-8"))
    assert set(en) == set(vi), set(en) ^ set(vi)
    for k in ("explore.axes", "explore.briefAxes", "explore.axis.density", "explore.axis.layout", "explore.axis.motion",
              "explore.axis.easing"):
        assert k in en and en[k] != vi[k], k
    assert "{axes}" in en["explore.briefTemplate"] and "{axes}" in vi["explore.briefTemplate"]
    shutil.rmtree(d, ignore_errors=True)
    for x in (d2, d3, d4):
        shutil.rmtree(x, ignore_errors=True)
    print("explore.py selftest OK")


def main():
    if "--selftest" in sys.argv:
        selftest()
        return
    ap = argparse.ArgumentParser(description="Design explorations: directions, comparison page, decision.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init", help="create an exploration folder")
    p.add_argument("slug"); p.add_argument("--title", required=True); p.add_argument("--question")
    p.add_argument("--directions", type=int, default=3); p.add_argument("--app")
    p.add_argument("--axes", help="named axes of difference, any of: %s (comma-separated)" % ", ".join(AXES))
    p.add_argument("--canvas", action="store_true", help="artboards for a Claude Design canvas instead of HTML pages")
    p.add_argument("--screen", choices=sorted(SCREENS), default="desktop", help="artboard size with --canvas")
    p = sub.add_parser("board", help="write the files of a Claude Design canvas, or record its link")
    p.add_argument("slug"); p.add_argument("--out", help="new folder outside the repository"); p.add_argument("--url", help="link of the canvas")
    p = sub.add_parser("check", help="validate an exploration"); p.add_argument("slug")
    p = sub.add_parser("compare", help="write compare.html"); p.add_argument("slug")
    p = sub.add_parser("choose", help="record the user's choice")
    p.add_argument("slug"); p.add_argument("id"); p.add_argument("--reason", required=True)
    p.add_argument("--by"); p.add_argument("--merge", action="append", help='"<id>: part to keep", repeatable')
    sub.add_parser("list", help="list explorations")
    a = ap.parse_args()
    cfg = load()
    app_id = getattr(a, "app", None)  # the app's own DS profile (apps[].ds): markers and version meta
    slug = getattr(a, "slug", None)
    if not app_id and slug and SLUG.match(slug) and (folder(cfg, slug, False) / "directions.json").is_file():
        app_id = read_json(folder(cfg, slug)).get("app")
    cfg = for_app(cfg, app_id)
    {"init": cmd_init, "check": cmd_check, "compare": cmd_compare, "board": cmd_board, "choose": cmd_choose, "list": cmd_list}[a.cmd](cfg, a)


if __name__ == "__main__":
    main()
