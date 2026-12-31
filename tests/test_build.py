"""Codec, FILECTRL, pointer and whole-disc regression tests."""
from io import BytesIO
from pathlib import Path
import random
import struct
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import build  # noqa: E402
import disc  # noqa: E402
import lzss  # noqa: E402


@pytest.mark.slow
@pytest.mark.skipif(not build.ROM.exists(), reason="no dump in rom/")
def test_identity():
    build.build(identity=True)


@pytest.mark.parametrize("param", lzss.PARAMS)
def test_roundtrip(param):
    rng = random.Random(42)
    noise = rng.randbytes(1 << (param & 255))
    for raw in (b"", b"a", b"aba", b"x" * 400, b"banana" * 50,
                noise + noise[:80], rng.randbytes(35000)):
        packed = lzss.compress(raw, param)
        assert len(packed) % 8 == 0
        assert lzss.decompress(packed, param, len(raw)) == raw


def test_cross_qword_literal():
    # Literal 15's flag is at bit 126. Its top bit fills the second
    # qword, and the low seven bits start the third qword.
    raw = bytes(range(14)) + b"\x92"
    bits = sum((1 | (b << 1)) << (9 * i) for i, b in enumerate(raw[:14]))
    packed = (bits | (3 << 126) | (0x12 << 128)).to_bytes(24, "little")
    assert lzss.compress(raw, 0x040C) == packed
    assert lzss.decompress(packed, 0x040C, 15) == raw


def test_overlap_and_tail_tie():
    # A literal, a 17-byte overlapping run and a 3-byte run. Distance
    # four is valid for the last run, but is never valid at offset one.
    raw = b"A" * 21
    expected = struct.pack("<Q", 0x83 | (15 << 22) | (3 << 27) | (1 << 39))
    hints = {}
    assert lzss.decompress(expected, 0x040C, len(raw), tail_distances=hints) == raw
    assert hints == {18: 4}
    assert lzss.compress(raw, 0x040C, tail_distances=hints) == expected
    assert lzss.compress(raw, 0x040C, tail_distances={18: 19}) == lzss.compress(raw, 0x040C)


@pytest.mark.parametrize(("payload", "size", "reason"), [
    (b"x", 1, "partial"), (b"", 1, "truncated"), (bytes(8), 2, "before start"),
    (bytes(8), 0, "unused"), (struct.pack("<Q", 1), 2, "overrun"),
])
def test_invalid_stream(payload, size, reason):
    with pytest.raises(ValueError, match=reason):
        lzss.decompress(payload, 0x040C, size)


def test_header_stride_wrap_and_incomplete_block():
    raw = struct.pack("<I12sI12sQ", 0xFFFFFFFF, b"ignored", 3, b"ignored", 42)
    entry = disc.Entry(0, len(raw), 8, 1700000, len(raw))
    rebuilt, stored = entry.pack(raw)
    assert rebuilt == entry
    assert stored == struct.pack("<4I", 2, 0xFFFFFFFD, 0, 0) + raw
    assert entry.unpack(stored) == raw
    with pytest.raises(ValueError, match="FILECTRL"):
        entry.unpack(stored[:16] + bytes(len(raw)))


def test_duplicate_references_and_sizes():
    entry = disc.Entry(0x040C, 64, 9, 1700000, 24)
    table = bytearray(32)
    for offset in (0, 16):
        entry.write(table, offset)
    index = disc.Disc.__new__(disc.Disc)
    index.entries, index.references = {}, {}
    index._index(table, [(0, 2)])
    changed, stored = entry.pack(b"abc" * 50)
    index.update(changed)
    assert changed.disk_size == len(stored) - 16
    assert changed.size == 150
    assert list(disc.table_entries(table, [(0, 2)])) == [(0, changed), (16, changed)]


def test_sector_tails_and_overlap():
    original = random.Random(123).randbytes(disc.SECTOR * 4)
    target = BytesIO()
    build.write_image(BytesIO(original), target, {3: b"last", 1: b"first"})
    expected = bytearray(original)
    expected[2048:2053] = b"first"
    expected[6144:6148] = b"last"
    assert target.getvalue() == expected
    with pytest.raises(ValueError, match="overlap"):
        build.write_image(BytesIO(original), BytesIO(), {1: bytes(2049), 2: b"x"})


def test_image_comparison_detects_differences(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.write_bytes(b"abc")
    for changed in (b"ab", b"abcd", b"abc!"):
        b.write_bytes(changed)
        with pytest.raises(ValueError, match="differs"):
            build.compare(a, b)


@pytest.mark.parametrize("param", lzss.PARAMS)
def test_compress_aligned_preserves_unchanged_suffix(param):
    rng = random.Random(7)
    suffix = rng.randbytes(40000)
    orig = b"HEADER" * 400 + suffix
    modified = b"EDITED!" * 380 + suffix
    orig_packed = lzss.compress(orig, param)
    aligned = lzss.compress_aligned(modified, param, orig, orig_packed)
    assert len(aligned) % 8 == 0
    assert lzss.decompress(aligned, param, len(modified)) == modified
    # Trailing qwords of the unchanged suffix must match verbatim so binary patches carry no original art.
    assert aligned[-8000:] == orig_packed[-8000:]
