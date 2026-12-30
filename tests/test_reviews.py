"""The gate over the independent batch reviews (tools/reviews.py)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import batches
import reviews

KNOWN = {k: {"en": f"text of {k}"} for k in ("lobby_02f5e8", "lobby_02f5d0", "browser_0581", "1732222_032", "1732222_033")}
REPORT = """### Issues
#### Critical
None.
#### Important
- `lobby_02f5e8 / 02f5d0` - the card - see also browser_0581
- 1732222_032-033 - the pun
#### Minor
- browser_0581 - wording
### Assessment
Needs fixes
"""


@pytest.fixture
def folder(tmp_path):
    (tmp_path / "b1.txt").write_text("pairs", encoding="utf-8")
    (tmp_path / "b1.report.md").write_text(REPORT, encoding="utf-8")
    reviews.stamp(tmp_path / "b1.txt", reviews.file_sha1(tmp_path / "b1.txt"))
    return tmp_path


def table(**changes):
    ids = ("lobby_02f5e8", "lobby_02f5d0", "1732222_032", "1732222_033")
    return {("b1", i): ["b1", i, "important", "fixed", batches.digest(KNOWN[i]["en"]), "why"] for i in ids}


def test_findings_name_rows_in_short_forms_and_skip_minor_ones():
    assert [(lv, i) for lv, i, _ in reviews.findings(REPORT, KNOWN)] == [
        ("important", i) for i in ("lobby_02f5e8", "lobby_02f5d0", "1732222_032", "1732222_033")]
    assert reviews.findings("#### Critical\n- all of it is wrong\n", KNOWN)[0][1] is None


def test_settled_findings_pass(folder):
    assert reviews.problems(KNOWN, table(), folder) == []


def test_a_pairs_file_without_a_report_of_its_text_fails(folder):
    (folder / "b1.txt").write_text("other pairs", encoding="utf-8")
    assert len(reviews.problems(KNOWN, table(), folder)) == 1
    (folder / "b2.txt").write_text("never sent", encoding="utf-8")
    assert len(reviews.problems(KNOWN, table(), folder)) == 2
    (folder / "b2.report.md").write_text("", encoding="utf-8")  # a run that died: no stamp
    assert len(reviews.problems(KNOWN, table(), folder)) == 2


def test_a_finding_without_a_ruling_fails(folder):
    rows = table()
    del rows["b1", "1732222_033"]
    assert "1732222_033 has no ruling" in reviews.problems(KNOWN, rows, folder)[0]


def test_an_edit_voids_the_ruling(folder):
    rows = table()
    changed = KNOWN | {"lobby_02f5d0": {"en": "edited later"}}
    assert reviews.problems(changed, rows, folder) == ["b1: lobby_02f5d0 was edited after its ruling"]


def test_settle_writes_the_hash_of_today_and_replaces_the_old_line(folder):
    path = folder / "rulings.tsv"
    reviews.settle("b1", "fixed", "one", ["1732222_032", "1732222_033"], KNOWN, folder, path)
    reviews.settle("b1", "exception", "D0", ["1732222_033"], KNOWN, folder, path)
    lines = path.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 3 and lines[2].split("\t") == [
        "b1", "1732222_033", "important", "exception", batches.digest("text of 1732222_033"), "D0"]
    with pytest.raises(SystemExit):
        reviews.settle("b1", "fixed", "no such finding", ["browser_0581"], KNOWN, folder, path)


def test_every_committed_ruling_is_for_the_english_of_today():
    known = batches.index()
    stale = [k for k, row in reviews.rulings().items() if row[4] != batches.digest(known[k[1]]["en"])]
    assert not stale
