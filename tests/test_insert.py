"""The writers of insert.py that need no disc."""
from pathlib import Path
import struct
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from insert import encode, message_ini, save_title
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


def test_save_title_is_two_bytes_a_letter():
    title = save_title("Twinkle Star Sprites Data")
    assert len(title) == 68 and title[:4].decode("cp932") == "Ｔｗ" and title[50:] == bytes(18)
    assert title[:26].decode("cp932")[-1] == "\u3000"  # the browser's break falls after "Twinkle Star "
    with pytest.raises(ValueError):
        save_title("x" * 34)
