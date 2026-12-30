"""Phase 0 check: the skill's doctor with --guard, and a smoke boot of the original dump to the title, side by side.

    python -X utf8 tools/doctor_check.py     # exit 0 when both pass

No "$(...)" in the command, so a harness without a POSIX shell can run it. The skill's doctor reads the whole dump
into memory for its rom.sha1 check, which fails with MemoryError on this 3.7 GB image when RAM is short: the same
comparison is made here by tools/check_rom.py, which hashes in a stream."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import check_rom
from skill import SCRIPTS

sys.path.append(SCRIPTS)
import doctor

REPO = Path(__file__).resolve().parents[1]
ROM = "rom/Twinkle Star Sprites - La Petite Princesse (Japan).iso"


def rom_sha1(repo):
    try:
        check_rom.check(repo / "rom.sha1")
    except SystemExit as e:
        return False, str(e)
    return True, "dump matches rom.sha1"


def smoke():
    # stdin=DEVNULL: a harness may start this without a valid stdin handle, which breaks emu.py's Popen.
    return subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", ROM, "--out", "work/qa/smoke",
                           "--route", "tools/routes/boot.txt", "--smoke"], cwd=REPO, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")


if __name__ == "__main__":
    doctor.rom_sha1 = rom_sha1
    with ThreadPoolExecutor(1) as pool:
        boot = pool.submit(smoke)
        failed = doctor.doctor(REPO, use_guard=True)
        done = boot.result()
    print(done.stdout.rstrip())
    print(f"{'FAIL' if done.returncode else 'PASS'}  smoke           exit {done.returncode}")
    sys.exit(1 if failed or done.returncode else 0)
