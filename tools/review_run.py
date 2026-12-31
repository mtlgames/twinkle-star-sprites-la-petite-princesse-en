"""Independent translation reviews through the skill's review_agent.py, several at once.

    python -X utf8 tools/review_run.py pairs work/review/b001.txt ...           per-batch review (docs/reviewer-brief.md)
    python -X utf8 tools/review_run.py story work/qa/story/chapters/01_x.txt ...  story pass (docs/story-reviewer-brief.md)
    python -X utf8 tools/review_run.py gfx work/gfx/out/*.png                     redrawn lettering -> work/gfx/review/

Each report goes beside its input as NAME.report.md. The reviewer can't open files, so the prompt carries the brief,
glossary, style sheet, synopsis and the text. --agent picks another reviewer (default: docs/decisions.md D16), --jobs how
many run at once. Exit 1 if any report is missing."""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import reviews
from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
BRIEF = {"pairs": "docs/reviewer-brief.md", "story": "docs/story-reviewer-brief.md", "gfx": "docs/graphics-reviewer-brief.md"}


def review(kind, path, agent):
    parts = [f"You are a read-only reviewer. Everything you need is below; do not run commands.\n\n{read(BRIEF[kind])}"]
    parts += [f"\n\n===== {name} =====\n{read(name)}" for name in
              ("glossary.md", "docs/style-reference.md", "docs/synopsis.md")]
    sent = reviews.file_sha1(path)
    parts.append(f"\n\n===== TEXT TO REVIEW: {path.name} =====\n{path.read_text(encoding='utf-8')}")
    out = path.with_suffix(".report.md")
    done = subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/review_agent.py", agent, "--out", str(out)],
                          input="".join(parts), encoding="utf-8", capture_output=True, cwd=ROOT)
    ok = done.returncode == 0 and out.exists()
    if ok and kind == "pairs":
        reviews.stamp(path, sent)
    print(f"{'ok  ' if ok else 'FAIL'} {path.name}" + ("" if ok else f"\n{done.stderr[-800:]}"), flush=True)
    return ok


def review_art(name, images, agent):
    """Before/after sheets of tools/gfx.py with their table rows."""
    out = ROOT / f"work/gfx/review/{name}.report.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    table = read("gfx/text.tsv").splitlines()
    groups = {p.name.split("_")[0] for p in images}
    lines = [f"line {n}: {line}" for n, line in enumerate(table, 1) if line.split("\t")[0] in groups or n == 1]
    prompt = "\n\n".join([f"You are a read-only reviewer. Everything you need is attached or below; do not run commands.\n\n"
                          f"{read(BRIEF['gfx'])}", f"===== glossary.md =====\n{read('glossary.md')}",
                          f"===== style reference =====\n{read('docs/style-reference.md')}",
                          "===== gfx/text.tsv, the rows on these sheets =====\n" + "\n".join(lines),
                          "Sheets attached, in order: " + ", ".join(p.name for p in images)])
    cmd = [sys.executable, "-X", "utf8", f"{SKILL}/scripts/review_agent.py", agent, "--out", str(out)]
    for p in images:
        cmd += ["--image", str(p)]
    done = subprocess.run(cmd, input=prompt, encoding="utf-8", capture_output=True, cwd=ROOT)
    ok = done.returncode == 0 and out.exists()
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else f"\n{done.stderr[-800:]}"), flush=True)
    return ok


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=BRIEF)
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--agent", default="antigravity:gemini-4-neon-high")
    ap.add_argument("--tag", default="", help="gfx: GROUP_TAG_1.report.md, so a later round keeps the earlier reports")
    ap.add_argument("--jobs", type=int, default=4)
    args = ap.parse_args()
    with ThreadPoolExecutor(args.jobs) as pool:
        if args.kind == "gfx":  # up to 4 sheets of one group in a review
            sets = {}
            for p in sorted(p.resolve() for p in args.files):
                sets.setdefault(p.name.split("_")[0], []).append(p)
            tag = args.tag and args.tag + "_"
            jobs = [(f"{g}_{tag}{k // 4 + 1}", ps[k:k + 4]) for g, ps in sets.items() for k in range(0, len(ps), 4)]
            return 0 if all(list(pool.map(lambda j: review_art(*j, args.agent), jobs))) else 1
        return 0 if all(list(pool.map(lambda p: review(args.kind, p.resolve(), args.agent), args.files))) else 1


if __name__ == "__main__":
    sys.exit(main())
