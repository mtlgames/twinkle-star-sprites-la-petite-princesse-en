"""The writers of insert.py that need no disc."""
from pathlib import Path
import struct
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from extract import NF_MARK, nf_swap
from insert import browser_string, encode, icon_sys, message_ini, save_title
from verify_build import decode


def test_pack_strings_read_back():
    text = "{color9}{scale13}Hi{speed3}..{br}{speed0}you"
    data = encode(text)
    words = struct.unpack(f"<{len(data)//2}H", data)
    assert words[-1] == 0x4000 and decode(words[:-1]) == text
    with pytest.raises(ValueError):
        encode("é")


def rows(ini, *payloads):
    return [dict(id=p, offset=ini.index(p.encode()), size=len(p)) for p in payloads]


def test_message_ini_keeps_its_size_and_everything_outside_the_quotes():
    ini = b'1,"aaaaaaaa" ;x\n2,"bb"\n3,"keep"\n'
    new = message_ini(ini, rows(ini, "aaaaaaaa", "bb"), ["A", r'b \"b\"'])
    assert new == b'1,"A" ;x\n2,"b \\"b\\""\n3,"keep"\n\n\n'
    assert len(new) == len(ini)
    with pytest.raises(ValueError, match="quote"):
        message_ini(ini, rows(ini, "bb"), ['a"b'])
    with pytest.raises(ValueError, match="too long"):
        message_ini(ini, rows(ini, "bb"), ["b" * 99])


def test_browser_page_keeps_its_tags_and_its_hidden_half():
    page = b"<P>\x82\xa0" + NF_MARK + nf_swap(NF_MARK + b'x">\x82\xa2\x82\xa4</a>')[len(NF_MARK):]
    raw = page.ljust(40, b"\0")
    parts = [dict(id="a", string=100, offset=103, size=2), dict(id="b", string=100, offset=105+len(NF_MARK)+3, size=4)]
    new = browser_string(raw, parts, ["Hi", "you"])
    assert len(new) == 40 and nf_swap(new.rstrip(b"\0")) == b"<P>Hi" + NF_MARK + b'x">you</a>'
    assert b"you" not in new
    with pytest.raises(ValueError, match="slot holds 39"):
        browser_string(raw, parts, ["Hi", "you" * 9])


def test_icon_title_breaks_after_thirteen_letters():
    new = icon_sys(b"PS2D\4\0\x20\0" + bytes(956), "Your Network Configuration")
    assert new[6:8] == b"\x1a\0" and new[192+26:192+30].decode("cp932") == "Ｃｏ" and len(new) == 964


def test_save_title_is_two_bytes_a_letter():
    title = save_title("Twinkle Star Sprites Data")
    assert len(title) == 68 and title[:4].decode("cp932") == "Ｔｗ" and title[50:] == bytes(18)
    assert title[:26].decode("cp932")[-1] == "\u3000"  # the browser's break falls after "Twinkle Star "
    with pytest.raises(ValueError):
        save_title("x" * 34)
