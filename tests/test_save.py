"""Tests for tools/debug/save.py (PS2 memory card save editor, CRC-32 & Hamming ECC)."""
from pathlib import Path
import sys
import zlib

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools/debug"))
import save as save_mod  # noqa: E402


def test_rank_name_roundtrip():
    for name in ("TIM", "FRS", "WWW", "A  ", "XYZ"):
        enc = save_mod.encode_rank_name(name)
        assert len(enc) == 3
        assert save_mod.decode_rank_name(enc) == name


def test_ps2_ecc_matches_game_written_card():
    card_path = ROOT / "work/saves/base.ps2"
    if not card_path.exists():
        pytest.skip("no base.ps2 fixture in work/saves/")
    raw = card_path.read_bytes()
    checked = 0
    for p in range(len(raw) // save_mod.PAGE_RAW):
        page = raw[p * save_mod.PAGE_RAW : (p + 1) * save_mod.PAGE_RAW]
        data, spare = page[: save_mod.PAGE_DATA], page[save_mod.PAGE_DATA :]
        if spare == b"\xff" * 16:
            continue
        assert save_mod.ps2_page_ecc(data) == spare, f"ECC mismatch on page {p}"
        checked += 1
    assert checked > 100


def test_save_edit_roundtrip(tmp_path):
    card_path = ROOT / "work/saves/base.ps2"
    if not card_path.exists():
        pytest.skip("no base.ps2 fixture in work/saves/")
    out = tmp_path / "edited.ps2"
    assert save_mod.main(["edit", str(card_path), str(out), "--unlock-all", "--stress-ranks", "--difficulty", "4"]) == 0
    mc = save_mod.Ps2MemCard.load(out)
    crc, valid, payload = mc.read_save_payload()
    assert valid == 1
    assert crc == (zlib.crc32(payload) & 0xFFFFFFFF)
    assert payload[0x54] == 0xBF
    assert payload[0x55] == 0x07
    assert payload[0x400] == 4
    assert save_mod.decode_rank_name(payload[4:7]) == "WWW"
