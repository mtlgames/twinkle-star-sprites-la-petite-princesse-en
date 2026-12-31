"""Box limits and the batches.py adapter for this game's codes."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import batches
import textfit


def row(jp, **extra):
    return {"id": "1730928_004", "jp": jp, "en": "", "ptr": 0, "size": 40, "prefix": "", "box": "speech", **extra}


def test_scale_changes_the_advance_and_survives_a_break():
    assert textfit.line_widths("ab{scale5}cd{br}e{scale0}f", "speech") == [2*10 + 2*15, 15 + 10]
    assert len(textfit.ADVANCE) == len(textfit.SCALES) == 20


def test_speech_box_limits():
    jp = row("{color4}あ")
    assert not batches.problems(jp, "{color4}" + "a" * 49, [])
    assert batches.problems(jp, "{color4}" + "a" * 50, [])
    assert batches.problems(jp, "{color4}a{br}b{br}c{br}d", [])
    assert batches.problems(jp, "a", [])  # colour code dropped


def test_win_quote_bubble_holds_three_rows():
    jp = row("{scale12}あ{br}あ", box="win")
    full = "a" * 32
    assert not batches.problems(jp, "{scale12}" + "{br}".join([full] * 3), [])
    assert batches.problems(jp, "{scale12}" + "{br}".join([full] * 4), [])
    assert batches.problems(jp, "{scale12}" + full + "a", [])


def test_setup_prompt_keeps_its_fields():
    jp = row("確認\\nはい\\nいいえ\\n保存しますか？", id="setup_1", box="prompt", size=200)
    del jp["ptr"]
    assert not batches.problems(jp, "Confirm\\nYes\\nNo\\nSave?", [])
    assert batches.problems(jp, "Confirm\\nYes\\nNo", [])
    assert batches.problems(jp, "Confirmation\\nYes\\nNo\\nSave?", [])
    assert [textfit.fields(t) for t in ("エラー\nOK\nx", "エラー\nはい\nいいえ\nx", "保存中\nx", "DHCP用ホスト名は現在\n%s\nx")
            ] == [2, 3, 1, 0]


def test_setup_roles_follow_the_code_not_the_japanese():
    def box(i, jp):
        return textfit.box_of("setup", i, {"id": "setup_x", "jp": jp})
    assert box(39, "IPアドレスを自動設定しますか？（DHCPを使用）") == "setup"  # long, but a static body line
    assert box(36, 'DHCP用ホスト名は現在"\n%s\n"と設定されています。') == "ticker"  # breaks, but scrolls
    assert box(136, "保存中\nx") == "prompt"
    ticker = row('a\n%s\nb', id="setup_x", box="ticker", size=200)
    del ticker["ptr"]
    assert not textfit.problems("setup", "ticker", ticker, "a\n%s\nb")
    assert textfit.problems("setup", "ticker", ticker, "a\n%s\nb\nc")


def test_limits_match_the_measured_boxes():
    table = Path(__file__).resolve().parents[1] / "docs/boxes.tsv"
    measured = {line.split("\t")[0]: int(line.split("\t")[2]) for line in table.read_text(encoding="utf-8").splitlines()[1:]}
    for box, (limit, _) in textfit.CHARS.items():
        if box not in ("ticker", "icon"):  # a scrolling line, and a title of two 13-letter halves
            assert limit == measured[box], box


def test_padded_key_counts_as_its_drawn_name():
    assert textfit.line_widths("<HOST_NAME" + " " * 100 + ">?", "browser") == [25]


def test_every_row_fits_and_newlines_survive_a_save(tmp_path, monkeypatch):
    for path, doc, entries in batches.docs():
        copy = tmp_path / path.name
        batches.write_doc(copy, doc)
        if entries and "speaker" in entries[0] or path.stem in ("setup", "browser"):
            assert copy.read_text(encoding="utf-8") == path.read_text(encoding="utf-8")
