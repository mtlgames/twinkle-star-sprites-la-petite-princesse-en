"""Repo wiring: the dump pin and the emulator routes are well formed."""
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BUTTONS = set("cross circle square triangle l1 r1 l2 r2 l3 r3 start select up down left right".split())


def test_rom_sha1_pins_one_dump():
    lines = [l for l in (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")]
    assert len(lines) == 1
    assert re.fullmatch(r"[0-9a-f]{40}  rom/.+\.iso", lines[0])


def test_rom_is_the_expected_disc():
    name = (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines()[-1].split(None, 1)[1]
    iso = ROOT / name
    if not iso.exists():
        pytest.skip("no dump in rom/")
    assert iso.stat().st_size == 3698458624
    with open(iso, "rb") as f:
        f.seek(467 * 2048)  # SYSTEM.CNF
        assert b"SLPS_255.34" in f.read(77)


@pytest.mark.parametrize("route", sorted((ROOT / "tools/routes").glob("*.txt")), ids=lambda p: p.name)
def test_route_steps_parse(route):
    steps = [l.split("#")[0].split() for l in route.read_text(encoding="utf-8").splitlines()]
    steps = [s for s in steps if s]
    assert steps
    for frames, spec in steps:
        assert int(frames) > 0
        assert spec == "-" or set(spec.split("+")) <= BUTTONS
