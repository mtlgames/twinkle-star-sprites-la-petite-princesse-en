"""Independent translation reviews through the skill's review_agent.py, several at once.

    python -X utf8 tools/review_run.py pairs work/review/b001.txt ...           per-batch review (docs/reviewer-brief.md)
    python -X utf8 tools/review_run.py story work/qa/story/chapters/01_x.txt ...  story pass (docs/story-reviewer-brief.md)

Each report goes beside its input as NAME.report.md. The reviewer can't open files, so the prompt carries the brief,
glossary, style sheet, synopsis and the text. --agent picks another reviewer (default: docs/decisions.md D8), --jobs how
many run at once. Exit 1 if any report is missing."""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
BRIEF = {"pairs": "docs/reviewer-brief.md", "story": "docs/story-reviewer-brief.md"}


def review(kind, path, agent):
    parts = [f"You are a read-only reviewer. Everything you need is below; do not run commands.\n\n{read(BRIEF[kind])}"]
    parts += [f"\n\n===== {name} =====\n{read(name)}" for name in
              ("glossary.md", "docs/style-reference.md", "docs/synopsis.md")]
    parts.append(f"\n\n===== TEXT TO REVIEW: {path.name} =====\n{path.read_text(encoding='utf-8')}")
    out = path.with_suffix(".report.md")
    done = subprocess.run([sys.executable, "-X", "utf8", f"{SKILL}/scripts/review_agent.py", agent, "--out", str(out)],
                          input="".join(parts), encoding="utf-8", capture_output=True, cwd=ROOT)
    ok = done.returncode == 0 and out.exists()
    print(f"{'ok  ' if ok else 'FAIL'} {path.name}" + ("" if ok else f"\n{done.stderr[-800:]}"), flush=True)
    return ok


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=BRIEF)
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--agent", default="codex")
    ap.add_argument("--jobs", type=int, default=4)
    args = ap.parse_args()
    with ThreadPoolExecutor(args.jobs) as pool:
        return 0 if all(list(pool.map(lambda p: review(args.kind, p.resolve(), args.agent), args.files))) else 1


if __name__ == "__main__":
    sys.exit(main())
