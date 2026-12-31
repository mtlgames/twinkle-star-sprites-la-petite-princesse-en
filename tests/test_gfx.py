"""Texture codec (gstex.py) and the English lettering drawn with it (gfx.py)."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import gfx
import gstex

needs_files = pytest.mark.skipif(not (gstex.FILES / "lba_1744029.bin").exists(), reason="no extracted files")


def test_swizzle_tables_use_every_place_of_a_page_once():
    for table, size in zip(gstex.tables(), (8192 // 4, 8192, 16384)):
        assert len(np.unique(table)) == table.size == size


@needs_files
@pytest.mark.parametrize("lba", [1744029, 1747970, 1715655, 1729679])
def test_untouched_slots_write_back_the_same_bytes(lba):
    box = gstex.Container(lba)
    before = bytes(box.data)
    for i in box.spans:
        slot = box.slot(i)
        if slot:
            slot.patch(box.data)
    assert bytes(box.data) == before


@needs_files
@pytest.mark.parametrize("lba, slot, key", [(1744029, 3, (8960, 6, gstex.T4)), (1747970, 1, (8960, 6, gstex.T8))])
def test_put_changes_only_its_rectangle(lba, slot, key):
    box = gstex.Container(lba)
    one = box.slot(slot)
    old = one.indices(*key).copy()
    new = np.arange(37 * 11).reshape(11, 37) % 16
    one.put(*key, 21, 13, new)
    one.patch(box.data)
    want = old.copy()
    want[13:24, 21:58] = new
    assert np.array_equal(gstex.Container(lba, box.data).slot(slot).indices(*key), want)


def test_table_rows_are_complete():
    rows = gfx.rows()
    assert len({(r["lba"], r["sprite"], r["part"], tuple(r["slots"])) for r in rows}) == len(rows)
    for r in rows:
        assert r["jp"] and all(ord(c) < 127 or c == "®" for c in r["text"]), r


def test_text_that_cannot_fit_is_an_error():
    style = gfx.DEFAULT | dict(rings=(2,))
    with pytest.raises(ValueError):
        gfx.draw("far too long for this", style, (60, 24), (0, 0, 60, 24), [(255,) * 3, (0,) * 3])
    drawn = gfx.draw("Yes", style, (60, 24), (0, 0, 60, 24), [(255,) * 3, (0,) * 3])[..., 3]
    assert drawn.max() == 255 and not drawn[[0, -1]].any() and not drawn[:, [0, -1]].any()


def test_small_outlined_letters_have_solid_strokes_in_a_soft_outline():
    fill, ring = (255, 0, 0), (0, 0, 255)
    drawn = gfx.draw("Clear", gfx.DEFAULT | gfx.STYLES["keycap"], (75, 13), (0, 0, 75, 13), [fill, ring])
    red = drawn[..., 0]
    assert set(np.unique(red)) == {0, 255} and (red == 255).sum() > 60
    assert ((drawn[..., 3] > 0) & (drawn[..., 3] < 255)).any()


@needs_files
def test_tutorial_sprites_are_each_drawn_or_kept():
    """All 77 sprites of the how-to-play sheet, by slot: a skipped line of Freesia and Buber once went unnoticed."""
    rows = [r for r in gfx.rows() if r["lba"] == 1730641]
    drawn = {(r["slots"][0], r["sprite"]) for r in rows}
    assert len(rows) == len(drawn) == 52
    lines = [sum(slot == k and style == "lesson" for slot, style in ((r["slots"][0], r["style"]) for r in rows))
             for k in range(1, 7)]
    assert lines == [13, 2, 3, 12, 8, 0]  # 38 lines; the 5 CHU! tags and 9 bubble labels are the rest
    left = gfx.left(1730641)  # redraws the container: slow, so once
    kept = {(i, s) for i, sprites in left.items() for s in sprites}
    assert not drawn & kept and sorted(s for _, s in drawn | kept) == list(range(77))
    listed = [line.split("\t")[1:3] for line in gfx.KEPT.read_text(encoding="utf-8").splitlines() if line.startswith("1730641")]
    assert sorted(listed) == sorted([str(i), gfx.spans(s)] for i, s in left.items())


@needs_files
def test_a_sprite_belongs_to_the_slot_that_holds_its_palette():
    # 1733731 loads several slots to one address: the oracle's lines are in slot 32, the SHOCK! sticker in slot 6
    sheet = gfx.Sheet(1733731)
    box = sheet.box
    for i, sprite in ((32, 41), (6, 37)):
        s = sheet.table[sprite]
        assert box.slot(i).is_palette(s.cbp, s.psm) and s.key in box.fitting(i)
    assert sheet.table[41].key not in box.fitting(6)


@needs_files
def test_name_plates_of_the_battle_display():
    from insert import ENGINE, OVL_BATTLE
    words = [w for name, off, *w in ENGINE if name == OVL_BATTLE and 0x5ec68 <= off < 0x5ec78]
    old, new = (b"".join(w[k].to_bytes(4, "little") for w in words) for k in (0, 1))
    assert gfx.hud_shifts(old[:15]) == new[:15] and old[15] == new[15] == 0
    assert gstex.tail_table(gstex.Container(gfx.HUD).data) and not gfx.edited(gfx.HUD)[0].strays()


@needs_files
def test_tips_of_the_continue_screen_do_not_run_into_their_copies():
    """The strip repeats a tip every 266 pixels (the first one, line 142: every 410)."""
    shots = [(row, pairs) for row, pairs in gfx.work(1749984)[1] if row["text"]]
    assert len(shots) == 5
    for row, pairs in shots:
        for _, after in pairs:
            ink = np.flatnonzero((after[..., 3] > 0).any(0))
            assert ink[-1] < (380 if row["text"].startswith("Aim") else 250), row["text"]


@needs_files
@pytest.mark.parametrize("lba", [1748091, 1793442])
def test_rank_tags_keep_their_icons(lba):
    """Only the lettering changes: no pixel of a star, and none of the purple wings beside "Supernova"."""
    tags = [(row, pairs) for row, pairs in gfx.work(lba)[1] if row.get("style", "").startswith("rank") and row["part"]]
    assert len(tags) >= 25
    for row, pairs in tags:
        for before, after in pairs:
            red, blue = before[..., 0].astype(int), before[..., 2].astype(int)
            icon = (before[..., 3] > 60) & ((red > blue + 30) | (red > 120) & (blue > 180) & (red > before[..., 1] + 40))
            assert (before[icon] == after[icon]).all(), row["text"]


@needs_files
def test_strays_reports_a_change_outside_the_edits():
    sheet = gfx.Sheet(1744029)
    row = next(r for r in gfx.rows() if r["lba"] == 1744029 and r["sprite"] == 3)
    sheet.redraw(row)
    assert not sheet.strays()
    s = sheet.table[2]
    sheet.slot(3).put(s.tbp, s.tbw, s.psm, s.x + 50, s.y + 8, np.full((2, 2), 9))
    assert sheet.strays()
