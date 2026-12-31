"""phase6_check.py: is the translation phase done? Exit 0 only when every part below passed.

    python -X utf8 tools/phase6_check.py

- batches.py lint: every script row has English that passes the box, code and glossary checks;
- reviews.py: every row's English of today was read by the independent review or the story pass, and docs/reviews.tsv
  settles every Critical and Important finding for that English;
- qa_gate.py: a current story-pass verdict for every chapter, against the chapters as the script gives them now;
- gfx.py draw: every row of gfx/text.tsv draws, and nothing outside its area changes;
- gfx.py coverage: every sprite of every texture container is drawn by a row or listed, seen by eye, in gfx/kept.tsv;
- every graphics row in docs/re/graphics.md (G01..) is drawn by a group of that table or marked "kept";
- qa_gate.py: a current art verdict (tools/review_run.py gfx) for every before/after sheet as drawn now."""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import gfx
from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
GATE = f"{SKILL}/scripts/qa_gate.py"


def run(*args):
    done = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, stdin=subprocess.DEVNULL,
                          capture_output=True, encoding="utf-8", errors="replace")
    return done.returncode == 0, (done.stdout + done.stderr).strip()


def script():
    return run("tools/batches.py", "lint")


def reviews():
    return run("tools/reviews.py", "check")


def gate(name, sheets, pattern, *make):
    """Redraw the sheets, let the manifest take new hashes, then ask for verdicts."""
    ok, out = run(*make)
    if not ok:
        return ok, out
    ok, out = run(GATE, "init", f"{name}/manifest.tsv", sheets, "--glob", pattern)
    return run(GATE, "check", f"{name}/manifest.tsv", f"{name}/verdicts") if ok else (ok, out)


def story():
    return gate("work/qa/story", "work/qa/story/chapters", "*[a-z].txt", "tools/batches.py", "chapters")


def art():
    old = {p: p.stat().st_mtime for p in (ROOT / "work/gfx/out").glob("*.png")}
    ok, out = gate("work/gfx", "work/gfx/out", "*.png", "tools/gfx.py", "draw")
    left = [p.name for p, t in old.items() if p.stat().st_mtime == t]
    return (False, f"sheets no row draws any more, delete them: {left}") if left else (ok, out)


def survey():
    groups = {r["group"] for r in gfx.rows()} | {"logo", "hud_names"}  # these two are drawn by code of their own
    bad, count = [], 0
    for line in (ROOT / "docs/re/graphics.md").read_text(encoding="utf-8").splitlines():
        if m := re.match(r"\| `(G\d+)` \|.*\| ([^|]*) \|$", line):
            count += 1
            named = re.findall(r"`gfx:(\w+)`", m[2])
            if not (named and set(named) <= groups) and not m[2].startswith("kept"):
                bad.append(m[1])
    return count >= 15 and not bad, f"{count} graphics rows, neither redrawn nor kept: {bad or 'none'}"


def sprites():
    return run("tools/gfx.py", "coverage")


def main():
    parts = {f.__name__: f for f in (script, story, art, survey)}
    with ThreadPoolExecutor(len(parts)) as pool:
        results = dict(zip(parts, pool.map(lambda f: f(), parts.values())))
    results["sprites"] = sprites()  # alone: beside art()'s six processes it ran out of memory
    results["reviews"] = reviews()  # reads the story manifest, so after story() has renewed it
    for name, (ok, out) in results.items():
        print(f"ok   {name}: {out.splitlines()[-1] if out else ''}" if ok else f"FAIL {name}\n{out[-1500:]}")
    return 0 if all(ok for ok, _ in results.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
