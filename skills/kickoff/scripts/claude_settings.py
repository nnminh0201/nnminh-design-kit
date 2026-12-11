#!/usr/bin/env python3
"""Write the default effort level of a project into .claude/settings.json.

Usage:
  claude_settings.py effort <low|medium|high|xhigh> [--root <dir>]

What it does:
  - sets "effortLevel" in <root>/.claude/settings.json (root: --root, else the folder of kit.config.json)
  - creates .claude/ and the file when they are missing
  - changes only that member: the rest of an existing file (other keys, order, indentation, inline arrays, line
    endings) stays as written; an existing effortLevel keeps its place and only its value changes
  - a file-system problem (for example .claude is a file) prints ERROR: and exits 1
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
import shutil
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


def _members(text):
    """Top-level members of a JSON object text: ([(key, value_start, value_end)], index of the closing brace)."""
    dec = json.JSONDecoder()
    ws = re.compile(r"\s*")
    i = ws.match(text, 0).end() + 1          # past the opening brace
    members = []
    while True:
        i = ws.match(text, i).end()
        if text[i] == "}":
            return members, i
        key, i = dec.raw_decode(text, i)
        i = ws.match(text, i).end() + 1      # past the colon
        i = ws.match(text, i).end()
        _, end = dec.raw_decode(text, i)
        members.append((key, i, end))
        i = ws.match(text, end).end()
        if text[i] == ",":
            i += 1


def _edit(text, level):
    """text with only effortLevel changed: its value replaced in place, or one member added before the last brace."""
    members, close = _members(text)
    value = json.dumps(level)
    found = [m for m in members if m[0] == "effortLevel"]
    nl = "\r\n" if "\r\n" in text else "\n"
    if found:
        _, a, b = found[-1]
        out = text[:a] + value + text[b:]
    elif not members:
        out = text[:text.index("{") + 1] + nl + "  " + '"effortLevel": ' + value + nl + text[close:]
    else:
        first = members[0]
        gap = text[text.index("{") + 1:text.index(json.dumps(first[0], ensure_ascii=False), text.index("{"))]
        last_end = members[-1][2]
        if "\n" in gap:
            sep = "," + nl + gap.rsplit("\n", 1)[1]
        else:
            sep = ", "
        out = text[:last_end] + sep + '"effortLevel": ' + value + text[last_end:]
    return out if out.endswith("\n") else out + nl


def set_effort(root, level):
    """Write effortLevel into <root>/.claude/settings.json and return that path (ValueError when refused).

    Only that member changes: the rest of an existing file stays byte for byte (comments excepted: a file with
    comments is refused). Should the textual edit not parse back to the same data, the file is re-serialised."""
    if level not in LEVELS:
        raise ValueError("effort level must be one of %s, got %r" % (", ".join(LEVELS), level))
    root = Path(root)
    if not root.is_dir():
        raise ValueError("root folder not found: %s" % root)
    path = root / ".claude" / "settings.json"
    try:
        if path.exists():
            try:
                text = path.read_bytes().decode("utf-8")
                data = json.loads(text)
            except ValueError as e:
                raise ValueError("%s is not valid JSON (%s); fix it first" % (path, e))
            if not isinstance(data, dict):
                raise ValueError("%s must hold a JSON object at the top level" % path)
            want = dict(data, effortLevel=level)
            try:
                out = _edit(text, level)
                if json.loads(out) != want:
                    raise ValueError("edit does not round-trip")
            except (ValueError, IndexError):
                out = json.dumps(want, indent=_indent(text), ensure_ascii=False) + "\n"
        else:
            out = json.dumps({"effortLevel": level}, indent=2) + "\n"
            path.parent.mkdir(exist_ok=True)
        path.write_bytes(out.encode("utf-8"))
    except OSError as e:
        raise ValueError("cannot write %s: %s" % (path, e))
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
        # only effortLevel changes: inline arrays, CRLF, compact files and the rest of the bytes stay
        f.write_bytes(b'{\n  "permissions": {"allow": ["Bash(ls)"]},\n  "x": 1\n}\n')
        set_effort(root, "low")
        assert read(f) == b'{\n  "permissions": {"allow": ["Bash(ls)"]},\n  "x": 1,\n  "effortLevel": "low"\n}\n', read(f)
        f.write_bytes(b'{\r\n  "a": 1\r\n}\r\n')
        set_effort(root, "low")
        assert read(f) == b'{\r\n  "a": 1,\r\n  "effortLevel": "low"\r\n}\r\n', read(f)
        f.write_bytes(b'{"effortLevel":"low","b":[1,2]}')
        set_effort(root, "high")
        assert read(f) == b'{"effortLevel":"high","b":[1,2]}\n', read(f)
        f.write_bytes(b'{"a":1}\n')
        set_effort(root, "low")
        assert json.loads(read(f)) == {"a": 1, "effortLevel": "low"} and read(f).startswith(b'{"a":1'), read(f)
        f.write_bytes(b"{}\n")
        set_effort(root, "low")
        assert json.loads(read(f)) == {"effortLevel": "low"}
        # a file-system problem is a refusal, not a traceback
        shutil.rmtree(root / ".claude")
        (root / ".claude").write_text("not a folder")
        assert refuses(root, "low"), ".claude as a file accepted"
        (root / ".claude").unlink()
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
