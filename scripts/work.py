#!/usr/bin/env python3
"""One open pull request per work item (rule PRC-903): find it and continue on its branch, from any session.

A work item is a PBI ("836132", "PBI 836132") or, when it has no code, the name of the task ("Slide: grey tag").

Commands:
  work.py list                  open pull requests, newest first: latest commit, conflicts with the base
  work.py find <PBI or name>    the open pull request of one work item
  work.py start <PBI or name>   find it, then check its branch out at the latest pushed commit; nothing open: says so
                                and leaves the checkout as it is

A code matches in the title or the branch; a name matches when every word of it is in the title or the branch (case and
diacritics ignored). A title that starts with the key wins over one that only mentions it.
Exit codes: 0 found, 3 several match (ask which one), 4 no open pull request, 1 error.

Reads GitHub through `gh api` (REST only). Never commits, pushes, opens or merges anything.
"""
import argparse
import json
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from kitconf import load  # noqa: E402


def die(msg, code=1):
    print("ERROR: " + msg)
    sys.exit(code)


def sh(*cmd, cwd=None, ok=False):
    """stdout of a command; ok=True returns None instead of stopping when it fails."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    except OSError as e:
        r = subprocess.CompletedProcess(cmd, 1, "", str(e))
    if r.returncode:
        if ok:
            return None
        die("%s: %s" % (" ".join(cmd[:3]), (r.stderr or r.stdout).strip()[-400:]))
    return r.stdout.strip()


def api(path):
    return json.loads(sh("gh", "api", path))


def repo_of(url):
    m = re.search(r"([^/:]+/[^/]+?)(?:\.git)?/?$", url)
    return m.group(1) if m else die("cannot read owner/repo from the origin URL")


# ---------- matching ----------

def slug(text):
    text = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    text = "".join(c for c in text if unicodedata.category(c) != "Mn").lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def code_of(key):
    """The PBI code of a key, or None when the key is a task name."""
    m = re.fullmatch(r"(?:pbi)?[\s_-]*(\d{3,})", key.strip(), re.I)
    return m.group(1) if m else None


def match(key, prs):
    """Pull requests of one work item. A title that starts with the key wins over a mention."""
    code = code_of(key)
    if code:
        first = [p for p in prs if re.match(r"(?:pbi-)?%s(?!\d)" % code, slug(p["title"]))]
        some = [p for p in prs if re.search(r"(?<!\d)%s(?!\d)" % code, slug(p["title"]) + " " + slug(p["head"]["ref"]))]
    else:
        want = slug(key)
        if not want:
            return []
        first = [p for p in prs if (slug(p["title"]) + "-").startswith(want + "-")]
        some = [p for p in prs if set(want.split("-")) <= set((slug(p["title"]) + "-" + slug(p["head"]["ref"])).split("-"))]
    return first or some


# ---------- GitHub and git ----------

def open_prs(repo):
    """Open pull requests whose branch is in this repository (a fork's branch cannot be continued)."""
    out, page = [], 1
    while True:
        got = api("repos/%s/pulls?state=open&sort=updated&direction=desc&per_page=100&page=%d" % (repo, page))
        out += got
        if len(got) < 100:
            break
        page += 1
    return [p for p in out if ((p["head"].get("repo") or {}).get("full_name") or "").lower() == repo.lower()]


def describe(repo, pr):
    c = api("repos/%s/commits/%s" % (repo, pr["head"]["sha"]))["commit"]
    merge = api("repos/%s/pulls/%d" % (repo, pr["number"])).get("mergeable")
    print("#%d %s%s" % (pr["number"], pr["title"], " [draft]" if pr.get("draft") else ""))
    print("  %s" % pr["html_url"])
    print("  branch %s · base %s" % (pr["head"]["ref"], pr["base"]["ref"]))
    print("  latest %s · %s · %s" % (pr["head"]["sha"][:8], c["committer"]["date"], c["message"].split("\n")[0]))
    if merge is False:
        print("  CONFLICT with %s: merge it into the branch before new work" % pr["base"]["ref"])


def pick(repo, key):
    found = match(key, open_prs(repo))
    if len(found) > 1:
        print("%d open pull requests match %r. Ask which one, then close or fold the other:" % (len(found), key))
        for p in found:
            describe(repo, p)
        sys.exit(3)
    return found[0] if found else None


def checkout(root, branch):
    """Put the checkout on the latest pushed commit of a branch; never drops local work."""
    if sh("git", "status", "--porcelain", "--untracked-files=no", cwd=root):
        die("uncommitted changes here: commit them first, then start again and cherry-pick that commit onto the branch")
    sh("git", "fetch", "origin", "+refs/heads/%s:refs/remotes/origin/%s" % (branch, branch), cwd=root)
    if sh("git", "rev-parse", "--verify", "-q", "refs/heads/" + branch, cwd=root, ok=True) is None:
        sh("git", "checkout", "-b", branch, "refs/remotes/origin/" + branch, cwd=root)
        return
    sh("git", "checkout", branch, "--", cwd=root)
    if sh("git", "merge", "--ff-only", "refs/remotes/origin/" + branch, cwd=root, ok=True) is None:
        die("local %s and origin/%s have diverged: `git merge origin/%s`, never force-push" % (branch, branch, branch))


# ---------- commands ----------

def cmd_list(repo, root, a):
    prs = open_prs(repo)
    for p in prs:
        describe(repo, p)
    print("%d open pull request(s)" % len(prs))


def cmd_find(repo, root, a):
    pr = pick(repo, a.key)
    if pr is None:
        print("No open pull request for %r." % a.key)
        code = code_of(a.key)
        refs = sh("git", "ls-remote", "--heads", "origin", cwd=root, ok=True) or ""
        left = [b for b in re.findall(r"refs/heads/(\S+)", refs) if code and re.search(r"(?<!\d)%s(?!\d)" % code, b)]
        if left:
            print("NOTE: branches that name it, without an open pull request (merged or left over): " + ", ".join(left))
        print("New work: start from the latest default branch; the first push opens the one pull request of this item.")
        sys.exit(4)
    describe(repo, pr)
    return pr


def cmd_start(repo, root, a):
    pr = cmd_find(repo, root, a)
    checkout(root, pr["head"]["ref"])
    print("Ready on %s. Push to this branch; do not open another pull request." % pr["head"]["ref"])
    code = code_of(a.key)
    if code:
        f = Path(root) / load()["paths"]["context"] / "pbi" / code / "pbi.md"
        if f.is_file():
            print("Read first: %s" % f.relative_to(root))


# ---------- selftest ----------

def selftest():
    import contextlib
    import io
    import shutil
    import tempfile
    assert repo_of("https://github.com/acme/proto.git") == repo_of("git@github.com:acme/proto") == "acme/proto"
    assert code_of("PBI 1234") == code_of("1234") == code_of("pbi-1234") == "1234" and code_of("Slide: tag 2") is None

    def pr(n, title, ref):
        return {"number": n, "title": title, "head": {"ref": ref}}
    prs = [pr(1, "PBI 1234 · Gửi hoá đơn", "feat/web-gui"), pr(2, "Sửa lỗi sau PBI 1234", "fix/web-x"),
           pr(3, "Slide: sửa Tag xám", "claude/abc"), pr(4, "Đổi màu", "feat/web-pbi5678-mau"), pr(5, "PBI 12345 · Khác", "feat/y")]
    nums = lambda key: [p["number"] for p in match(key, prs)]
    assert nums("1234") == [1], "a title that starts with the code wins"
    assert nums("PBI 5678") == [4], "code in the branch"
    assert nums("12345") == [5] and nums("234") == [] and nums("9999") == []
    assert nums("slide sua tag xam") == [3] and nums("tag xám") == [3] and nums("tag đỏ") == [] and nums("··") == []
    assert [p["number"] for p in match("1234", prs[1:2] + [pr(6, "Bù PBI 1234", "z")])] == [2, 6], "several mentions"

    d = Path(tempfile.mkdtemp(prefix="work-selftest-"))
    try:
        g = lambda where, *c: sh("git", "-c", "user.name=t", "-c", "user.email=t@example.com", "-c",
                                 "commit.gpgsign=false", *c, cwd=d / where)
        sh("git", "init", "-q", "--bare", "-b", "main", str(d / "o.git"))
        for who in ("a", "b"):
            sh("git", "clone", "-q", str(d / "o.git"), str(d / who))

        def commit(who, name):
            (d / who / name).write_text(name)
            g(who, "add", name)
            g(who, "commit", "-q", "-m", name)
        g("a", "checkout", "-q", "-B", "main")
        commit("a", "one")
        g("a", "push", "-q", "origin", "main")
        g("a", "checkout", "-q", "-b", "feat/x")
        commit("a", "two")
        g("a", "push", "-q", "origin", "feat/x")
        # a second session continues on the branch, pushes, and the first one picks that up
        g("b", "fetch", "-q", "origin", "main")
        g("b", "checkout", "-q", "-B", "main", "origin/main")
        checkout(d / "b", "feat/x")
        assert (d / "b/two").is_file()
        commit("b", "three")
        g("b", "push", "-q", "origin", "feat/x")
        checkout(d / "a", "feat/x")
        assert (d / "a/three").is_file()

        def refused(who):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                try:
                    checkout(d / who, "feat/x")
                except SystemExit:
                    return buf.getvalue()
            return ""
        (d / "a/one").write_text("edited")
        assert "uncommitted" in refused("a") and (d / "a/one").read_text() == "edited"
        g("a", "checkout", "-q", "--", "one")
        commit("a", "mine")
        commit("b", "theirs")
        g("b", "push", "-q", "origin", "feat/x")
        assert "diverged" in refused("a") and (d / "a/mine").is_file(), "local commits are kept"
    finally:
        shutil.rmtree(d, ignore_errors=True)
    print("work.py selftest OK")


def main():
    if "--selftest" in sys.argv:
        selftest()
        return
    ap = argparse.ArgumentParser(description="One open pull request per work item.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="open pull requests")
    for name, text in (("find", "the open pull request of a work item"), ("start", "continue on its branch")):
        sub.add_parser(name, help=text).add_argument("key", help="PBI code or task name")
    a = ap.parse_args()
    root = sh("git", "rev-parse", "--show-toplevel")
    repo = repo_of(sh("git", "remote", "get-url", "origin", cwd=root))
    {"list": cmd_list, "find": cmd_find, "start": cmd_start}[a.cmd](repo, root, a)


if __name__ == "__main__":
    main()
