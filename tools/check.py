"""check.py: the repo's one-command check. The pre-commit hook runs it.

    python -X utf8 tools/check.py            # every test file, the text lint and the box gate,
                                             # side by side (ROM tests skip when rom/ is absent)
    python -X utf8 tools/check.py --slow     # also tests marked slow (full ISO rebuilds, emulator runs), one at a time

Exit code: 0 when every part passed, else 1; the output of each failed part is printed."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JOBS = 4
NO_TESTS = 5  # pytest's exit code when "-m" left nothing to run


def run(args):
    # stdin=DEVNULL: a harness may start this without a valid stdin handle, which breaks Popen here and in the children.
    done = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
    ok = done.returncode == 0 or (done.returncode == NO_TESTS and "pytest" in args)
    last = (done.stdout.strip().splitlines() or [""])[-1]
    print(f"ok   {args[-1]}: {last}" if ok else f"FAIL {' '.join(args)}\n{done.stdout}", flush=True)
    return ok


def main():
    files = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "tests").glob("test_*.py"))
    parts = [["-m", "pytest", "-q", "-m", "not slow", f] for f in files]
    if (ROOT / "tools/batches.py").exists():
        parts.append(["tools/batches.py", "lint"])
    parts.append(["tools/boxes_en.py"])
    with ThreadPoolExecutor(JOBS) as pool:
        passed = list(pool.map(run, parts))
    if "--slow" in sys.argv and all(passed):
        passed += [run(["-m", "pytest", "-q", "-m", "slow", f]) for f in files]
    return 0 if passed and all(passed) else 1


if __name__ == "__main__":
    sys.exit(main())
