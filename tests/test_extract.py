"""Text coverage, pointer boundaries and preservation of translators' edits."""
import json
from pathlib import Path
import struct
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import extract
import font
import text_survey
from tbl import Table


def test_cell_addressing():
    # The first 15 PSMT4 pages in a PSMCT32 upload, before the CLUT.
    assert len({font.nibble(x, y) for x in range(640) for y in range(384)}) == 640 * 384
    for index in (0, 31, 32, 201, 381):
        left, right = font.cell(index*2), font.cell(index*2+1)
        assert font.cell(index | 0x8000) == tuple(
            pos for i in range(0, 180, 10) for pos in left[i:i+10] + right[i:i+10])


def test_coverage():
    t = Table.load(extract.TABLES / "controls.tbl")
    raw = struct.pack("<HHII6H", 2, 0, 12, 18, 0x4002, 0x4001, 0x4000, 0x4003, 0x4000, 0)
    ptrs = (12, 18)
    assert list(extract.streams(raw, ptrs, t)) == [(" {br}", 6), ("　", 4)]
    for bad in ((12, 16), (12, 20), (14, 18)):
        with pytest.raises(ValueError, match="pointer"):
            list(extract.streams(raw, bad, t))
    with pytest.raises(ValueError, match="gap"):
        list(extract.streams(raw + b"\x01", ptrs, t))
    with pytest.raises(ValueError, match="unmapped"):
        list(extract.streams(raw[:12] + b"\x04\x40" + raw[14:], ptrs, t))


def test_plain():
    raw = b"\x0b27" + "あ".encode("cp932") + b"\0\0\0" + bytes(8)
    prompt, empty = extract.plain_rows(raw, [(0, 16)], "lobby")
    assert prompt["prefix"] == "0b3237" and prompt["jp"] == "あ"
    assert empty["status"] == "data" and empty["offset"] == 8
    with pytest.raises(ValueError, match="padding"):
        list(extract.cstrings(raw[:7] + b"!", [(0, 8)], "cp932"))


def test_survey_distinguishes_gif_pixels():
    name = "タイム".encode("cp932")
    image = bytes.fromhex("53" + "00"*7 + "0180" + "00"*5 + "08" + "00"*8)
    data = image + name.ljust(16, b"\0") + name
    assert text_survey.scan(data)[1]["cp932"] == [40]


def test_dump(tmp_path):
    banks = {"scene": [extract.record("1_004", "かな", "dialog")]}
    extract.scripts(banks, tmp_path, "en", False)
    path = tmp_path / "scene.json"
    rows = json.loads(path.read_text(encoding="utf8"))
    rows[0].update(en="Kana", status="done")
    edited = json.dumps(rows)
    path.write_text(edited, encoding="utf8")
    extract.scripts(banks, tmp_path, "en", False)
    assert path.read_text(encoding="utf8") == edited
    rows[0]["jp"] = "か"
    path.write_text(json.dumps(rows), encoding="utf8")
    with pytest.raises(ValueError, match="changed jp"):
        extract.scripts(banks, tmp_path, "en", True)
    path.write_text("[]", encoding="utf8")
    with pytest.raises(ValueError, match="records"):
        extract.scripts(banks, tmp_path, "en", True)


@pytest.mark.slow
@pytest.mark.skipif(not extract.ROM.exists(), reason="no dump in rom/")
def test_original():
    with extract.ROM.open("rb") as iso:
        banks = extract.extract(iso)
    extract.scripts(banks, extract.ROOT / "script", "en", True)
    assert sum(len(r["slots"]) for r in banks["setup"]) == 332
    assert sum(len(r.get("slots", [])) for r in banks["lobby"]) == 195
    assert banks["credits"][-1]["jp"] == "ＰＲＥＳＥＮＴＥＤ ＢＹ ＳＮＫ ＰＬＡＹＭＯＲＥ"
    assert "願い星“ティンクルスター”" in banks["prologue"][5]["jp"]
    assert all(r["status"] == "data" for r in banks["mode_select"])
