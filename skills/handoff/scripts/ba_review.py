#!/usr/bin/env python3
"""BA review of the wireflow board, between `wireflow` and the zip (kit.config.json > handoff.baReview).

  ba_review.py request --config pkg.json --shots shots [--ask "..."]... [--fixed "..."]... [--due "..."]
                       [--screens S01,S02] [--flows flows.json] [--out message.txt]
      Print the chat message for BA (plain text, project language) and record in ba-review.json that BA was asked
      about the screens as they are in <shots>. First request: the board. After "changes" or in a later version: only
      the screens that are new or differ from what BA was asked about before, each with its Figma link.
      --ask      a point BA must settle (repeat)
      --fixed    what was changed since the last review (repeat)
      --due      when an answer is needed, as it should read in the message
      --screens  names the screens to look at instead of the computed list (a board delivered before this gate existed:
                 the new and changed screens of <shots>/changed.json)
      Nothing is sent: the user pastes the message, or sends it with a tool of the project.

  ba_review.py approve --config pkg.json [--by BA] [--note "..."]
  ba_review.py changes --config pkg.json [--by BA] [--note "..."]
      Record BA's answer. Only on the user's word. --by is a role, not a person's name.

  ba_review.py status  [--config pkg.json [--shots shots]]
      One work item: exit 0 when the package may be zipped, 1 when not (and why). Without --config: every work item in
      handoff.dir that waits for BA or has changes to make.

  ba_review.py --selftest

State: ba-review.json next to pkg.json (written only here): {"status": "waiting|changes|approved", "version", "round",
"kind": "first|again|version", "date", "asked": [screens BA was pointed at], "images": {screen id: small fingerprint of its
image}, "by", "note", "waived": {"version", "date", "reason"}}. waived: a package was zipped without the review
(`pkg.py finalize --without-ba-review "<reason>"`).
`pkg.py finalize` and `relink` call enforce(): approval holds while every screen looks the way it did when BA was asked. A
later version with the same screens needs no new review; one changed or new screen does. The fingerprint is the image in
blocks of 48 px, so a second capture in another session passes and a changed label does not. A screen caught in the
middle of an animation, or one that shows today's date, can count as changed: look at it, then ask BA or use the waiver.
"""
import argparse, base64, datetime, json, re, sys, tempfile, zlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
KIT = HERE.parents[2]
for p in (HERE, KIT / "scripts"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
import pkg as P  # noqa: E402   (pkg.py imports this module only inside functions, so this is no cycle)
from kitconf import load, t  # noqa: E402

MAX_LINES = 10      # screens listed with a link in one chat message; the rest are named


def today():
    return datetime.date.today().isoformat()


def state_file(config):
    return Path(config).resolve().parent / "ba-review.json"


def read_state(config):
    f = state_file(config)
    return P.read_json(f) if f.is_file() else {}


def save(config, r):
    state_file(config).write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


BLOCK, STEP = 48, 4     # px per block of the fingerprint, colour step


def fingerprint(path):
    from PIL import Image
    im = Image.open(path).convert("RGB")
    s = im.resize([max(1, round(x / BLOCK)) for x in im.size], Image.BOX).point(lambda v: v // STEP * STEP)
    return "%dx%d:%s" % (*im.size, base64.b85encode(zlib.compress(s.tobytes(), 9)).decode())


def looks_same(a, b):
    """Two fingerprints of one screen; one colour step apart is rendering noise."""
    if a == b:
        return True
    if not a or not b or a.split(":", 1)[0] != b.split(":", 1)[0]:
        return False
    x, y = (zlib.decompress(base64.b85decode(v.split(":", 1)[1])) for v in (a, b))
    return len(x) == len(y) and max(abs(i - j) for i, j in zip(x, y)) <= STEP


def natural(sid):
    m = re.match(r"S(\d+)(.*)", sid)
    return (int(m.group(1)), m.group(2)) if m else (10 ** 6, sid)


def images_of(shots):
    """({screen id: fingerprint of its image}, [ids without an image], {id: name}) of a capture folder."""
    shots = Path(shots)
    out, missing, names = {}, [], {}
    for s in P.read_json(shots / "screens.json"):
        names[s["id"]] = s.get("name", "")
        f = next((shots / (s["id"] + e) for e in P.IMG_EXT if (shots / (s["id"] + e)).is_file()), None)
        if f:
            out[s["id"]] = fingerprint(f)
        else:
            missing.append(s["id"])
    return out, missing, names


def differing(now, seen):
    """Screens BA has not seen as they are now: new ones and ones that look different."""
    return sorted((k for k, v in now.items() if not looks_same(seen.get(k), v)), key=natural)


def gate(pc, r, now=None, ids=None):
    """(may the package be zipped, text). now: images_of()[0]; without it only the screen ids are compared (relink)."""
    if not r.get("status"):
        return False, "BA has not been asked to review the board"
    if r.get("status") == "waiting":
        return False, f"waiting for BA since {r.get('date')} (v{r.get('version')}, round {r.get('round')})"
    if r.get("status") != "approved":
        return False, f"BA asked for changes on {r.get('date')}" + (f": {r['note']}" if r.get("note") else "") \
            + ". Make them, update the board, then ba_review.py request again"
    seen = r.get("images") or {}
    diff = differing(now, seen) if now is not None else sorted((i for i in ids or [] if i not in seen), key=natural)
    if diff:
        return False, f"{len(diff)} screen(s) differ from what BA approved in v{r.get('version')}: {', '.join(diff[:12])}" \
            + (" …" if len(diff) > 12 else "") + ". Update the board, then ba_review.py request"
    same = "" if r.get("version") == pc.get("version") else f"; v{pc.get('version')} has the same screens"
    return True, f"approved by {r.get('by') or 'BA'} on {r.get('date')} (v{r.get('version')}{same})"


def enforce(cfg, pc, config, shots=None, ids=None, waive=""):
    """The gate inside pkg.py finalize / relink: stops, warns or records the waiver."""
    mode = cfg["handoff"].get("baReview") or "off"
    if mode == "off":
        return
    now, missing = (images_of(shots)[:2]) if shots else (None, [])
    r = read_state(config)
    ok, why = gate(pc, r, now, ids)
    if ok and missing:
        ok, why = False, "no image to compare for " + ", ".join(missing[:12]) + ": run pkg.py capture"
    if ok:
        print("BA review: " + why)
    elif waive:
        r["waived"] = {"version": pc.get("version", ""), "date": today(), "reason": waive}
        save(config, r)
        print(f"NOTE BA review skipped ({why}). Reason recorded in {state_file(config).name}: {waive}")
    elif mode == "warn":
        print("NOTE BA review: " + why)
    else:
        P.die(f"BA review of the Figma board comes before the zip: {why}. Without it, only when the user says so: "
              "--without-ba-review \"<reason>\".")


def flow_count(config, given):
    f = Path(given) if given else Path(config).parent / "requirements" / "flows.json"
    if not f.is_file():
        if given:
            P.die(f"file not found: {f}")
        return 0
    return len(P.read_json(f).get("flows") or [])


def message(cfg, pc, kind, asked, names, total, flows=0, old="", rnd=1, ask=(), fixed=(), due=""):
    """The chat message. kind: first (whole board), again (after changes), version (a later version)."""
    app = next((a.get("name") or a["id"] for a in cfg.get("apps") or [] if a.get("id") == pc.get("app")), pc.get("app") or "")
    item = (cfg["handoff"].get("itemLabel") or "") + str(pc.get("pbi", ""))
    kw = dict(item=item, title=pc.get("title", ""), app=app, version=pc.get("version", ""), n=len(asked), old=old, round=rnd - 1)
    out = [t(cfg, "handoff.ba.open." + kind, **kw), "", t(cfg, "handoff.ba.board", url=P.board_url(pc))]
    if kind == "first":
        out.append(t(cfg, "handoff.ba.scopeFlows" if flows else "handoff.ba.scope", n=total, flows=flows))
    if asked and (kind != "first" or len(asked) < total):
        out += ["", t(cfg, "handoff.ba.screens", n=len(asked))]
        out += [f"- {i}" + (f" · {names[i]}" if names.get(i) else "") + f": {P.figma_url(pc, i)}" for i in asked[:MAX_LINES]]
        if len(asked) > MAX_LINES:
            out.append("- " + t(cfg, "handoff.ba.more", ids=", ".join(asked[MAX_LINES:])))
        if len(asked) < total:
            out.append(t(cfg, "handoff.ba.unchanged", n=total - len(asked)))
    for key, rows in (("handoff.ba.fixed", fixed), ("handoff.ba.ask", ask)):
        if rows:
            out += ["", t(cfg, key)] + ["%d. %s" % (i, x) for i, x in enumerate(rows, 1)]
    out += ["", t(cfg, "handoff.ba.how"), t(cfg, "handoff.ba.reply", item=item)]
    if due:
        out.append(t(cfg, "handoff.ba.due", due=due))
    return "\n".join(out) + "\n"


def request(cfg, pc, r, shots, only=None, flows=0, ask=(), fixed=(), due=""):
    """(message, record). Raises ValueError with the reason when BA cannot be asked yet."""
    now, missing, names = images_of(shots)
    if missing:
        raise ValueError("no image for " + ", ".join(missing[:12]) + ": run pkg.py capture first")
    off = [i for i in now if not P.figma_url(pc, i)]
    if off or not P.board_url(pc):
        raise ValueError(("not on the Figma board: " + ", ".join(off[:12]) if off else "pkg.json has no figma_board")
                         + ". Build or update the board with the wireflow skill (setmap) first")
    seen, status = r.get("images") or {}, r.get("status") if r.get("images") else None
    ids, diff = sorted(now, key=natural), differing(now, seen)
    if status is None:
        kind, rnd, since, asked = "first", 1, "", ids
    elif status == "waiting":   # BA may not have looked yet: what was asked and not answered stays in the list
        kind, rnd, since = r["kind"], r["round"], r.get("since", "")
        asked = [i for i in ids if i in diff or i in r["asked"]]
    elif status == "changes":
        kind, rnd, since, asked = "again", r["round"] + 1, r.get("since", ""), diff
    else:                       # approved before; screens differ now
        kind, rnd, since, asked = "version", 1, r.get("version", ""), diff
    asked = sorted(only, key=natural) if only else asked
    bad = [i for i in asked if i not in now]
    if bad:
        raise ValueError("unknown screen(s): " + ", ".join(bad))
    if not asked and not (ask or fixed):
        raise ValueError(f"no screen differs from what BA was asked about in v{r.get('version')} (status {status}): nothing to review")
    msg = message(cfg, pc, kind, asked, names, len(ids), flows, since, rnd, ask, fixed, due)
    rec = {"status": "waiting", "version": pc.get("version", ""), "round": rnd, "kind": kind, "date": today(), "asked": asked, "images": now}
    if since:
        rec["since"] = since
    return msg, rec


def answer(r, status, by="BA", note=""):
    if not r.get("images"):
        raise ValueError("BA was not asked yet: run ba_review.py request first")
    r = {k: v for k, v in r.items() if k not in ("note", "waived")}
    if status == "approved":
        r.pop("since", None)
    r.update(status=status, date=today(), by=by)
    if note:
        r["note"] = note
    return r


def cmd_request(a):
    pc = P.read_json(a.config)
    cfg = load(app=pc.get("app") or None)
    only = [x.strip() for x in a.screens.split(",") if x.strip()]
    try:
        msg, rec = request(cfg, pc, read_state(a.config), a.shots, only, flow_count(a.config, a.flows), a.ask, a.fixed, a.due)
    except ValueError as e:
        P.die(str(e))
    save(a.config, rec)
    if a.out:
        Path(a.out).write_text(msg, encoding="utf-8")
    print(msg)
    print(f"--- not sent. Recorded: waiting for BA, v{rec['version']}, round {rec['round']}, {len(rec['asked'])} screen(s) to look at"
          + (f"; message in {a.out}" if a.out else ""))


def cmd_answer(a):
    P.read_json(a.config)
    try:
        r = answer(read_state(a.config), {"approve": "approved", "changes": "changes"}[a.cmd], a.by, a.note)
    except ValueError as e:
        P.die(str(e))
    save(a.config, r)
    print(f"Recorded: {r['status']} by {r['by']} on {r['date']} (v{r['version']}, round {r['round']})")


def cmd_status(a):
    if a.config:
        pc = P.read_json(a.config)
        ok, why = gate(pc, read_state(a.config), images_of(a.shots)[0] if a.shots else None)
        print(why)
        sys.exit(0 if ok else 1)
    cfg = load()
    rows = []
    for f in sorted((Path(cfg["_root"]) / cfg["handoff"]["dir"]).glob("*/ba-review.json")):
        pc, r = P.read_json(f.parent / "pkg.json"), P.read_json(f)
        if r.get("status") in ("waiting", "changes"):
            rows.append((r.get("date", ""), f"{pc.get('pbi')} · {pc.get('title')} v{r.get('version')}: {gate(pc, r)[1]}"))
    print("\n".join(x for _, x in sorted(rows)) or "No work item waits for BA.")


def selftest():
    from PIL import Image, ImageDraw, ImageFilter
    d = Path(tempfile.mkdtemp(prefix="ba-review-selftest-"))
    sh = d / "shots"
    sh.mkdir()

    def shoot(**imgs):
        for f in sh.glob("*.png"):
            f.unlink()
        for k, v in imgs.items():
            im = Image.new("RGB", (960, 480), "white")
            ImageDraw.Draw(im).rectangle((100, 100, 100 + 14 * len(v), 118), fill=(60, 60, 60))   # a label that long
            im.save(sh / (k + ".png"))
        (sh / "screens.json").write_text(json.dumps([{"id": k, "name": "Screen " + k} for k in imgs]))
        return images_of(sh)[0]

    cfg = {"language": "en", "apps": [{"id": "acme-web", "name": "Acme Web"}], "handoff": {"itemLabel": "PBI ", "baReview": "require"}}
    pc = {"pbi": "1234", "title": "Tasks", "version": "1.0.0", "app": "acme-web", "figma_board": "1:1",
          "figma_file": "https://www.figma.com/design/KEY/x", "figma": {"S01": "1:2", "S02": "1:3", "S10": "1:4"}}

    def fails(fn, text):
        try:
            fn()
        except ValueError as e:
            assert text in str(e), e
            return
        raise AssertionError("expected: " + text)

    now = shoot(S10="a", S02="bb", S01="ccc")
    r = {}
    assert gate(pc, r, now) == (False, "BA has not been asked to review the board")
    fails(lambda: request(cfg, dict(pc, figma={"S01": "1:2"}), {}, sh), "not on the Figma board: S10, S02")
    fails(lambda: request(cfg, dict(pc, figma_board=""), {}, sh), "no figma_board")
    fails(lambda: answer({}, "approved"), "not asked yet")
    # first request: the whole board, no screen list
    msg, r = request(cfg, pc, r, sh, flows=2, ask=["Which label?"], due="Friday")
    assert "node-id=1-1" in msg and "3 screens, 2 flows" in msg and "1. Which label?" in msg and "Friday" in msg and "node-id=1-2" not in msg, msg
    assert r["asked"] == ["S01", "S02", "S10"] and r["round"] == 1
    assert not gate(pc, r, now)[0] and "waiting for BA" in gate(pc, r, now)[1]
    # changes, fix S02: round 2 names S02 only
    r = answer(r, "changes", note="label")
    assert "asked for changes" in gate(pc, r, now)[1] and "label" in gate(pc, r, now)[1]
    fails(lambda: request(cfg, pc, r, sh), "nothing to review")
    now = shoot(S01="ccc", S02="bbbb", S10="a")
    msg, r = request(cfg, pc, r, sh, fixed=["New label"])
    assert r["asked"] == ["S02"] and r["round"] == 2 and "S02 · Screen S02: " in msg \
        and "node-id=1-3" in msg and "S10" not in msg and "1. New label" in msg, msg
    # another change while BA still has S02 to look at: both stay in the list, same round
    now = shoot(S01="cccccc", S02="bbbb", S10="a")
    msg, r = request(cfg, pc, r, sh)
    assert r["asked"] == ["S01", "S02"] and r["round"] == 2, r
    r = answer(r, "approved")
    assert gate(pc, r, now)[0]
    # a later version with the same screens passes; a changed, then a new screen does not; a dropped one passes
    pc["version"] = "1.1.0"
    assert gate(pc, r, now)[0] and "same screens" in gate(pc, r, now)[1]
    assert gate(pc, r, {k: v for k, v in now.items() if k != "S10"})[0]
    assert gate(pc, r, dict(now, S03="1x1:x"))[1].startswith("1 screen(s) differ") and gate(pc, r, ids=["S01", "S03"])[0] is False
    assert gate(pc, r, ids=["S01"])[0]
    now = shoot(S01="cccccc", S02="bbbb", S10="aa")
    assert "S10" in gate(pc, r, now)[1]
    msg, r = request(cfg, pc, r, sh)
    assert "1.0.0" in msg and "1.1.0" in msg and r["asked"] == ["S10"] and r["round"] == 1 \
        and r["since"] == "1.0.0", msg
    r = answer(r, "changes")
    now = shoot(S01="cccccc", S02="bbbb", S10="aaaa")
    msg, r = request(cfg, pc, r, sh)
    assert r["round"] == 2 and "after your comments" in msg, msg
    r = answer(r, "approved")
    assert gate(pc, r, now)[0] and "since" not in r
    # a second capture of the same screens (another session, softer edges) is the same; the stored fingerprint is small
    for f in sh.glob("*.png"):
        im = Image.open(f)
        Image.blend(im, im.filter(ImageFilter.GaussianBlur(0.7)), 0.5).save(f)
    assert gate(pc, r, images_of(sh)[0])[0] and all(len(v) < 1500 for v in r["images"].values())
    assert not looks_same("10x10:x", "10x12:x") and not looks_same(None, "10x10:x")
    # enforce: stop, warn, off, waiver
    cf = d / "item" / "pkg.json"
    cf.parent.mkdir()
    try:
        enforce(cfg, pc, cf, sh)
        raise AssertionError("must stop")
    except SystemExit:
        pass
    enforce({"handoff": {"baReview": "warn"}}, pc, cf, sh)
    enforce({"handoff": {}}, pc, cf, sh)
    assert not state_file(cf).exists()
    enforce(cfg, pc, cf, sh, waive="BA is away")
    assert read_state(cf)["waived"]["reason"] == "BA is away" and not gate(pc, read_state(cf))[0], "a waiver is for one zip"
    save(cf, r)
    enforce(cfg, pc, cf, sh)
    # --screens on a board delivered before the gate; more screens than one message lists
    msg, rec = request(cfg, pc, {}, sh, only=["S02"])
    assert rec["asked"] == ["S02"] and set(rec["images"]) == {"S01", "S02", "S10"} and "node-id=1-3" in msg and "other 2" in msg, msg
    ids = ["S%02d" % i for i in range(1, 14)]
    msg = message(cfg, dict(pc, figma={i: "2:%s" % i[1:] for i in ids}), "again", ids, {}, 20, rnd=2)
    assert msg.count("node-id=2-") == MAX_LINES and "S11, S12, S13" in msg, msg
    for lang in ("en", "vi"):
        for kind in ("first", "again", "version"):
            m = message(dict(cfg, language=lang), pc, kind, ["S01"], {}, 3, 2, "1.0.0", 2, ["q"], ["f"], "x")
            assert "handoff.ba" not in m and "{" not in m, m
    import shutil
    shutil.rmtree(d, ignore_errors=True)
    print("ba_review.py selftest OK")


def main():
    if "--selftest" in sys.argv:
        return selftest()
    ap = argparse.ArgumentParser(description="BA review of the wireflow board before the zip.",
                                 formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True, metavar="{request,approve,changes,status}")
    q = sub.add_parser("request", help="print the message for BA and record that BA was asked")
    q.add_argument("--config", required=True)
    q.add_argument("--shots", required=True)
    q.add_argument("--ask", action="append", default=[], help="a point BA must settle (repeat)")
    q.add_argument("--fixed", action="append", default=[], help="what was changed since the last review (repeat)")
    q.add_argument("--due", default="", help="when an answer is needed, as it should read in the message")
    q.add_argument("--screens", default="", help="screens to look at instead of the computed list")
    q.add_argument("--flows", default="", help="flows.json (default: requirements/flows.json next to pkg.json)")
    q.add_argument("--out", default="", help="also write the message to this file")
    for n, h in (("approve", "record that BA approved"), ("changes", "record that BA asked for changes")):
        x = sub.add_parser(n, help=h + " (only on the user's word)")
        x.add_argument("--config", required=True)
        x.add_argument("--by", default="BA", help="role, not a person's name")
        x.add_argument("--note", default="")
    s = sub.add_parser("status", help="may the package be zipped; without --config every work item that waits")
    s.add_argument("--config", default="")
    s.add_argument("--shots", default="")
    a = ap.parse_args()
    {"request": cmd_request, "approve": cmd_answer, "changes": cmd_answer, "status": cmd_status}[a.cmd](a)


if __name__ == "__main__":
    main()
