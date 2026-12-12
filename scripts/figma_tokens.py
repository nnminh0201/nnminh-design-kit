#!/usr/bin/env python3
"""Name mapping between Figma variables and DS tokens, in both directions. By name, never by value.

  figma_tokens.py to-token --defs <file> [--ds <profile folder>]
        <file>: the JSON object of get_variable_defs, or lines "name: value". Prints a table
        "Figma variable | CSS token | status" and a last line "N variable(s) · M mapped · K no token".
  figma_tokens.py to-variable <css token>...
        Prints "<token> → <variable>" or "<token> → no variable" per token.
  figma_tokens.py --selftest

The first segment of a variable name picks the role (ds.json > tokens.roles, then tokens.scale; case, spaces, dashes and
underscores ignored: "Font size/Body" is fontSize). The other segments become the rest of the token name. A name is
"mapped" only when the DS CSS bundle defines the token; otherwise it is "no token" and no token name is printed.
Values from Figma (hex, px, fonts) are dropped when the file is read: they are never printed, returned or written.
Runs from a project (kit.config.json > ds) or with --ds <profile folder>. Never calls Figma, commits or sends anything.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kitconf import load, css_tokens, DS_DEFAULTS, _merge  # noqa: E402


def die(msg):
    print("ERROR: " + msg)
    sys.exit(1)


def _json_names(text):
    """Names of a JSON document (object keys, or a list of strings / {"name": ...}); None when it is not JSON."""
    try:
        data = json.loads(text)
    except ValueError:
        return None
    if isinstance(data, dict):
        return [k for k in data if isinstance(k, str)]
    if isinstance(data, list):
        return [x if isinstance(x, str) else x.get("name") for x in data
                if isinstance(x, str) or (isinstance(x, dict) and isinstance(x.get("name"), str))]
    return []


def read_names(text):
    """Variable names only, in order, no duplicates. The input is the JSON object of get_variable_defs, or lines
    'name: value'. Values are dropped here and never returned."""
    names = _json_names(text)
    if names is None:
        names = []
        for line in text.splitlines():
            m = re.match(r"^\s*(?:[-*]\s+)?[\"']?([^:\"']+?)[\"']?\s*:\s*\S", line)
            if m:
                names.append(m.group(1))
    out = []
    for n in (x.strip() for x in names):
        if n and n not in out:
            out.append(n)
    return out


def _norm(s):
    """Role key compared without case, spaces, dashes and underscores: 'font size', 'font-size', 'fontSize'."""
    return re.sub(r"[\s_-]+", "", s).lower()


def _prefixes(ds):
    """[(role key as written, prefix)]: tokens.roles first, then tokens.scale."""
    t = (ds or {}).get("tokens") or {}
    return [(k, v) for part in ("roles", "scale") for k, v in (t.get(part) or {}).items() if isinstance(v, str) and v]


def to_token(ds, tokens, name):
    """(css token or None, "mapped" | "no token"). The first segment picks the role; the token is mapped only when
    `tokens` (kitconf.css_tokens) defines it. tokens == {} (CSS bundle unreadable): judged by prefix only."""
    segs = [s for s in str(name).split("/") if s.strip()]
    if len(segs) < 2:
        return None, "no token"
    rest = "-".join(re.sub(r"[\s_.]+", "-", s.strip().lower()) for s in segs[1:])
    cands = [pre + rest for key, pre in _prefixes(ds) if _norm(key) == _norm(segs[0])]
    if not cands:
        return None, "no token"
    if not tokens:
        return cands[0], "mapped"
    for c in cands:
        if c in tokens:
            return c, "mapped"
    return None, "no token"


def to_variable(ds, token):
    """<role key as written in ds.json>/<rest> for the longest role or scale prefix that starts the token, else None."""
    best = None
    for key, pre in _prefixes(ds):
        if token.startswith(pre) and len(token) > len(pre) and (best is None or len(pre) > len(best[1])):
            best = (key, pre)
    if best is None:
        return None
    return best[0] + "/" + token[len(best[1]):]


def selftest():
    import contextlib
    import io
    import tempfile
    ds = {"tokens": {"roles": {"text": "--acme-text-", "bg": "--acme-bg-", "fontSize": "--acme-font-size-"},
                     "scale": {"spacing": "--acme-space-"}}}
    tokens = {"--acme-text-secondary": {"value": "x"}, "--acme-font-size-body": {"value": "x"},
              "--acme-space-4": {"value": "x"}, "--acme-text-on-primary": {"value": "x"}}
    assert to_token(ds, tokens, "text/secondary") == ("--acme-text-secondary", "mapped")
    assert to_token(ds, tokens, "Text/Secondary") == ("--acme-text-secondary", "mapped")
    assert to_token(ds, tokens, "font size/Body") == ("--acme-font-size-body", "mapped")
    assert to_token(ds, tokens, "font-size/body")[0] == "--acme-font-size-body"
    assert to_token(ds, tokens, "FONT_SIZE/body")[0] == "--acme-font-size-body"
    assert to_token(ds, tokens, "spacing/4") == ("--acme-space-4", "mapped"), "tokens.scale"
    assert to_token(ds, tokens, "Text/On Primary") == ("--acme-text-on-primary", "mapped"), "several levels"
    assert to_token(ds, tokens, "text/on_primary") == ("--acme-text-on-primary", "mapped")
    assert to_token(ds, tokens, "text/tertiary") == (None, "no token"), "role matches, token not defined"
    assert to_token(ds, tokens, "brand/primary") == (None, "no token"), "no role"
    assert to_token(ds, tokens, "text") == (None, "no token") and to_token(ds, tokens, "") == (None, "no token")
    assert to_token(ds, {}, "text/whatever") == ("--acme-text-whatever", "mapped"), "no CSS bundle: prefix only"
    assert to_token(ds, {}, "brand/primary") == (None, "no token")
    assert read_names('{"text/secondary": "#6b7280"}') == ["text/secondary"]
    assert read_names("text/secondary: #6b7280") == ["text/secondary"]
    assert read_names('{"a/b": "1", "c": "2"}\n') == ["a/b", "c"]
    assert read_names("a/b: 1\nA b/c: 2px\na/b: 3\n\n") == ["a/b", "A b/c"], "in order, no duplicates"
    assert read_names("") == [] and read_names("   \n") == [] and read_names("[]") == [] and read_names("{}") == []
    assert read_names("not json and no pairs") == []
    assert to_variable(ds, "--acme-text-secondary") == "text/secondary"
    assert to_variable(ds, "--acme-font-size-body") == "fontSize/body"
    assert to_variable(ds, "--acme-space-4") == "spacing/4"
    assert to_variable(ds, "--acme-nothing") is None and to_variable(ds, "--other-text-x") is None
    assert to_variable(ds, "--acme-text-") is None
    d = Path(tempfile.mkdtemp(prefix="figma-tokens-selftest-"))
    cfg = {"_ds": ds}

    def run_cli(argv, tokens_):
        buf = io.StringIO()
        code = 0
        old = globals()["css_tokens"]
        globals()["css_tokens"] = lambda c: tokens_
        try:
            with contextlib.redirect_stdout(buf):
                try:
                    run(argv, cfg)
                except SystemExit as e:
                    code = e.code
        finally:
            globals()["css_tokens"] = old
        return buf.getvalue(), code
    f = d / "defs.json"
    f.write_text('{"brand/primary": "#ff0000", "Text/Secondary": "#6b7280", "font size/Body": "16px"}')
    out, code = run_cli(["to-token", "--defs", str(f)], tokens)
    assert code == 0 and "ff0000" not in out.lower() and "6b7280" not in out and "16px" not in out, out
    assert "Text/Secondary" in out and "--acme-text-secondary" in out and "brand/primary" in out, out
    assert out.strip().splitlines()[-1] == "3 variable(s) · 2 mapped · 1 no token", out
    row = [ln for ln in out.splitlines() if "brand/primary" in ln][0]
    assert "—" in row and "no token" in row and "--" not in row, row
    out, code = run_cli(["to-token", "--defs", str(f)], {})
    assert "NOTE:" in out and out.count("NOTE:") == 1 and "ff0000" not in out.lower(), out
    assert out.strip().splitlines()[-1] == "3 variable(s) · 2 mapped · 1 no token", out
    for bad in ("", "just some words", "[]"):
        f.write_text(bad)
        out, code = run_cli(["to-token", "--defs", str(f)], tokens)
        assert code == 1 and out.startswith("ERROR:"), (bad, out, code)
    out, code = run_cli(["to-token", "--defs", str(d / "missing.json")], tokens)
    assert code == 1 and out.startswith("ERROR:"), out
    out, code = run_cli(["to-variable", "--acme-text-secondary", "--acme-nothing"], tokens)
    assert out.splitlines() == ["--acme-text-secondary → text/secondary", "--acme-nothing → no variable"], out
    print("figma_tokens.py selftest OK")


def _profile(ds_dir):
    if ds_dir:
        d = Path(ds_dir).resolve()
        f = d / "ds.json"
        if not f.is_file():
            die("ds.json not found in %s" % d)
        try:
            ds = _merge(DS_DEFAULTS, json.loads(f.read_text(encoding="utf-8")))
        except ValueError as e:
            die("ds.json in %s is not valid JSON: %s" % (d, e))
        return {"_ds": ds, "_ds_dir": str(d), "_root": str(d)}
    cfg = load()
    if not cfg["_ds"]:
        die("no DS profile linked (kit.config.json > ds)")
    return cfg


def cmd_to_token(cfg, a):
    f = Path(a.defs)
    if not f.is_file():
        die("defs file not found: %s" % f)
    names = read_names(f.read_text(encoding="utf-8", errors="replace"))
    if not names:
        die("no variable names in %s (expected the JSON object of get_variable_defs or lines 'name: value')" % f)
    ds, tokens = cfg["_ds"], css_tokens(cfg)
    if not tokens:
        print("NOTE: the DS CSS bundle could not be read; names are judged by prefix only.")
    rows = [(n,) + to_token(ds, tokens, n) for n in names]
    w = max([len("Figma variable")] + [len(r[0]) for r in rows])
    w2 = max([len("CSS token")] + [len(r[1] or "—") for r in rows])
    print("%s | %s | status" % ("Figma variable".ljust(w), "CSS token".ljust(w2)))
    print("%s-|-%s-|-------" % ("-" * w, "-" * w2))
    for n, tok, st in rows:
        print("%s | %s | %s" % (n.ljust(w), (tok or "—").ljust(w2), st))
    m = sum(1 for r in rows if r[2] == "mapped")
    print("%d variable(s) · %d mapped · %d no token" % (len(rows), m, len(rows) - m))


def cmd_to_variable(cfg, a):
    for t in a.tokens:
        print("%s → %s" % (t, to_variable(cfg["_ds"], t) or "no variable"))


def run(argv, cfg=None):
    ap = argparse.ArgumentParser(description="Name mapping between Figma variables and DS tokens (never by value).",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("to-token", help="Figma variable names (get_variable_defs output) to CSS tokens")
    p.add_argument("--defs", required=True, help="file with the JSON object of get_variable_defs, or lines 'name: value'")
    p.add_argument("--ds", help="DS profile folder (default: kit.config.json > ds)")
    p = sub.add_parser("to-variable", help="CSS tokens to Figma variable names")
    p.add_argument("--ds", help="DS profile folder (default: kit.config.json > ds)")
    p.add_argument("tokens", nargs="*", help="CSS tokens, e.g. --acme-text-secondary")
    argv, toks = list(argv), []
    if argv[:1] == ["to-variable"]:   # tokens start with "--": take them out before argparse sees them
        rest, i = [], 1
        while i < len(argv):
            x = argv[i]
            if x == "--ds" and i + 1 < len(argv):
                rest += argv[i:i + 2]
                i += 2
                continue
            if x in ("-h", "--help") or x.startswith("--ds="):
                rest.append(x)
            elif x != "--":
                toks.append(x)
            i += 1
        argv = ["to-variable"] + rest
    a = ap.parse_args(argv)
    if a.cmd == "to-variable":
        a.tokens = toks
        if not toks:
            die("to-variable needs at least one CSS token")
    cfg = cfg if cfg is not None and not getattr(a, "ds", None) else _profile(getattr(a, "ds", None))
    {"to-token": cmd_to_token, "to-variable": cmd_to_variable}[a.cmd](cfg, a)


def main():
    if "--selftest" in sys.argv:
        selftest()
        return
    run(sys.argv[1:])


if __name__ == "__main__":
    main()
