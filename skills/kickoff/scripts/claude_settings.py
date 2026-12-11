#!/usr/bin/env python3
"""Write the default effort level of a project into .claude/settings.json.

Usage:
  claude_settings.py effort <low|medium|high|xhigh> [--root <dir>]

What it does:
  - sets "effortLevel" in <root>/.claude/settings.json (root: --root, else the folder of kit.config.json)
  - creates .claude/ and the file when they are missing
  - keeps every other key, the key order and the file's indentation; an existing effortLevel keeps its place
  - refuses any level outside low, medium, high, xhigh (max is not a persistent level), a file that is not
    valid JSON (comments and trailing commas included) and a JSON top level that is not an object;
    it writes nothing in those cases

Claude Code ignores effortLevel in user-level settings for the newest models; use /effort there.
It never commits, pushes or touches any other file.
  claude_settings.py --selftest   checks on temporary folders
"""
import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

KIT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(KIT / "scripts"))

LEVELS = ("low", "medium", "high", "xhigh")


def _indent(text):
    """Indent of the first indented line: a tab, or its count of spaces; 2 when there is none."""
    m = re.search(r"^([ \t]+)\S", text, re.M)
    if not m:
        return 2
    return "\t" if m.group(1).startswith("\t") else len(m.group(1))


def set_effort(root, level):
    """Write effortLevel into <root>/.claude/settings.json and return that path (ValueError when refused)."""
    if level not in LEVELS:
        raise ValueError("effort level must be one of %s, got %r" % (", ".join(LEVELS), level))
    root = Path(root)
    if not root.is_dir():
        raise ValueError("root folder not found: %s" % root)
    path = root / ".claude" / "settings.json"
    data, indent = {}, 2
    if path.exists():
        text = path.read_text(encoding="utf-8")
        try:
            data = json.loads(text)
        except json.JSONDecodeError as e:
            raise ValueError("%s is not valid JSON (%s); fix it first" % (path, e))
        if not isinstance(data, dict):
            raise ValueError("%s must hold a JSON object at the top level" % path)
        indent = _indent(text)
    data["effortLevel"] = level
    out = json.dumps(data, indent=indent, ensure_ascii=False) + "\n"
    path.parent.mkdir(exist_ok=True)
    path.write_text(out, encoding="utf-8")
    return path


def selftest():
    def read(p):
        return p.read_bytes()

    def refuses(root, level):
        before = read(f) if f.exists() else None
        try:
            set_effort(root, level)
        except ValueError:
            assert (read(f) if f.exists() else None) == before, "file changed on refusal"
            return True
        return False

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        f = root / ".claude" / "settings.json"
        # create
        assert set_effort(root, "medium") == f
        assert json.loads(f.read_text()) == {"effortLevel": "medium"} and f.read_text().endswith("\n")
        # merge: order, values, 4-space indent
        base = {"enabledPlugins": {"kit@nnminh-design-kit": True}, "permissions": {"allow": ["Bash(ls)"]}}
        f.write_text(json.dumps(base, indent=4) + "\n")
        set_effort(root, "low")
        got = json.loads(f.read_text())
        assert list(got) == ["enabledPlugins", "permissions", "effortLevel"], list(got)
        assert got["enabledPlugins"] == base["enabledPlugins"] and got["permissions"] == base["permissions"]
        assert re.search(r"^ {4}\"enabledPlugins\"", f.read_text(), re.M), "indent lost"
        # repeat keeps position
        set_effort(root, "high")
        got = json.loads(f.read_text())
        assert got["effortLevel"] == "high" and list(got)[-1] == "effortLevel" and len(got) == 3
        # tab indent
        f.write_text('{\n\t"a": 1\n}\n')
        set_effort(root, "xhigh")
        assert re.search(r'^\t"a"', f.read_text(), re.M) and json.loads(f.read_text())["effortLevel"] == "xhigh"
        # refusals leave bytes alone
        for bad in ("max", "ultra", ""):
            assert refuses(root, bad), "level accepted: %r" % bad
        for text in ('{"a": 1,}', "// note\n{}", "[1, 2]"):
            f.write_text(text)
            assert refuses(root, "low"), "accepted file: %r" % text
        # missing root creates nothing
        nope = root / "nope"
        try:
            set_effort(nope, "low")
            raise AssertionError("missing root accepted")
        except ValueError:
            assert not nope.exists()
    print("claude_settings.py selftest OK")


def main():
    if "--selftest" in sys.argv:
        return selftest()
    ap = argparse.ArgumentParser(description="Write the default effort level of a project into .claude/settings.json.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("effort", help="set effortLevel (%s)" % ", ".join(LEVELS))
    e.add_argument("level", help="one of: " + ", ".join(LEVELS))
    e.add_argument("--root", help="project folder (default: the folder of kit.config.json)")
    a = ap.parse_args()
    root = a.root
    if not root:
        from kitconf import find_root
        found = find_root()
        if not found:
            print("ERROR: kit.config.json not found: pass --root", file=sys.stderr)
            return 1
        root = found
    try:
        path = set_effort(root, a.level)
    except ValueError as err:
        print("ERROR: %s" % err, file=sys.stderr)
        return 1
    print("effortLevel %s written to %s. User-level settings ignore effortLevel for newer models; use /effort there."
          % (a.level, path))
    return 0


if __name__ == "__main__":
    sys.exit(main())
