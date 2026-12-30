"""Phase 5 text/texture regression tests, independent of PCSX2."""
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from font import ASCII_BASE, english, glyph, put_glyph
from markers import FORMAT, TORTURE, encode, scripts


def test_ascii_atlas():
    atlas = english()
    assert len(set(atlas.values())) == 94
    image = bytearray(576*64*4)
    for code, bitmap in atlas.items():
        assert len(bitmap) == 180 and 0 < max(bitmap) <= 7
        put_glyph(image, code, bitmap)
    for code, bitmap in atlas.items():
        assert glyph(image, code) == bitmap
    data = encode(TORTURE)
    assert struct.unpack("<99H", data) == (
        0x4002, *range(ASCII_BASE, ASCII_BASE+94), 0x4002, 0x4002, ASCII_BASE+32, 0x4000)


def test_probe_coverage_and_special_fields():
    total = 0
    for name, rows, probes in scripts():
        for r, text in zip(rows, probes, strict=True):
            if r["status"] == "data":
                assert text is None
                continue
            assert text and text.isascii()
            assert FORMAT.findall(text) == FORMAT.findall(r["jp"])
            if "ptr" in r:
                assert text.count("{br}") == r["jp"].count("{br}")
                assert encode(text).endswith(b"\0@")
            elif name == "browser":
                assert len(text) <= r["size"]
                assert text.count("<BR>") == r["jp"].count("<BR>")
            elif name == "save_title":
                assert len(text) == 26
            else:
                assert text.count("\n") == r["jp"].count("\n")
                assert len(text)+len(bytes.fromhex(r["prefix"])) < (r["size"]+7)//8*8
            total += 1
    assert total == 1888
