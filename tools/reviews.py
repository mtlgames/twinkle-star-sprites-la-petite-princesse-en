"""reviews.py: are the independent batch reviews of the script (work/review/) complete and settled?

    python -X utf8 tools/reviews.py check    exit 0 only when the three conditions below hold
    python -X utf8 tools/reviews.py list     every Critical and Important finding, its row's English today, its ruling
    python -X utf8 tools/reviews.py settle REPORT fixed|rejected|exception "NOTE" ID ..    write rulings, after looking

1. Every pairs file (NAME.txt) has a report, made from the file as it is now: review_run.py writes NAME.txt.reviewed, the
   sha1 of the text it sent. A pairs file alone proves nothing.
2. Every row a report names under Critical or Important has a line in docs/reviews.tsv that settles it for the English of
   today: edit the row again and the line is void.
3. No row's English of today is outside those reviewed files and the story chapters with a current verdict.

docs/reviews.tsv: report, id, severity, ruling, hash, note. ruling: fixed (the row was changed), rejected (the finding is
wrong: the note says why) or exception (right, but it can't be done: the note names the decision). hash: batches.digest()
of the row's English when it was settled."""
import hashlib
import re
import sys
from pathlib import Path

import batches

ROOT = Path(__file__).resolve().parents[1]
DIR = ROOT / "work/review"
TABLE = ROOT / "docs/reviews.tsv"
RULINGS = ("fixed", "rejected", "exception")


def file_sha1(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()


def stamp(path, sha1):
    """Record which text (its file's sha1) the report beside a pairs file was made from."""
    path.with_name(path.name + ".reviewed").write_text(sha1 + "\n", encoding="utf-8", newline="\n")


def is_reviewed(path):
    mark = path.with_name(path.name + ".reviewed")
    return path.with_suffix(".report.md").exists() and mark.exists() and mark.read_text().strip() == file_sha1(path)


def named(text, known):
    """Row ids in a text, also shortened after a full one: lobby_02f5e8 / 02f5d0, 1732222_032-033, `_015`."""
    out, prefix = [], ""
    for word in re.findall(r"[A-Za-z0-9_]+", text):
        if word in known:
            prefix = word.rpartition("_")[0]
        else:
            word = f"{prefix}_{word.lstrip('_')}"
        if word in known and word not in out:
            out.append(word)
    return out


def findings(text, known):
    """[(severity, id or None, line)] of a report's Critical and Important sections; None: a finding that names no row."""
    out, level = [], None
    for line in text.splitlines():
        if m := re.match(r"\s*(?:#+\s*|\*\*)(critical|important|minor|assessment|issues)\b", line, re.I):
            level = m[1].lower()
        elif level in ("critical", "important") and line.strip():
            # the rows a finding is about come first; ids after the dash or the quote are only mentioned
            head = re.split(r"\s[-–—]\s|「", line.strip().lstrip("-* "), maxsplit=1)[0]
            ids = named(head, known) or named(line, known)
            if ids:
                out += [(level, i, line.strip()) for i in ids]
            elif re.match(r"\s*(?:[-*]|\d+\.)\s", line) and not re.match(r"\s*[-*]?\s*\W*none\b", line, re.I):
                out.append((level, None, line.strip()))
    return out


def rulings():
    out = {}
    for n, line in enumerate(TABLE.read_text(encoding="utf-8").splitlines()[1:], 2):
        cells = line.split("\t")
        assert len(cells) == 6 and cells[3] in RULINGS and cells[5], f"docs/reviews.tsv:{n}: {line!r}"
        out[cells[0], cells[1]] = cells
    return out


def problems(known=None, table=None, folder=None):
    known, table = known or batches.index(), rulings() if table is None else table
    files = sorted((folder or DIR).glob("*.txt"))
    bad = [] if files else ["no pairs files in work/review"]
    for path in files:
        if not is_reviewed(path):
            bad.append(f"{path.name}: no report of the file as it is now (tools/review_run.py pairs)")
            continue
        name = path.stem
        for level, key, line in findings(path.with_suffix(".report.md").read_text(encoding="utf-8"), known):
            if key is None:
                bad.append(f"{name}: {level} finding without a row id: {line[:120]}")
            elif not (row := table.get((name, key))):
                bad.append(f"{name}: {level} finding on {key} has no ruling in docs/reviews.tsv")
            elif row[4] != batches.digest(known[key].get("en") or ""):
                bad.append(f"{name}: {key} was edited after its ruling")
    return bad


def settle(name, ruling, note, ids, known, folder=None, table_file=None):
    """Write the ruling on these rows of one report, against their English of today; earlier lines for them go."""
    path = table_file or TABLE
    assert ruling in RULINGS and note.strip() and "\t" not in note, "a ruling needs one of RULINGS and a note"
    level = {}
    for lv, key, _ in findings(((folder or DIR) / f"{name}.report.md").read_text(encoding="utf-8"), known):
        level.setdefault(key, lv)
    if lost := [i for i in ids if i not in level]:
        raise SystemExit(f"{name}: no Critical or Important finding on {lost}")
    head = "report\tid\tseverity\truling\thash\tnote"
    lines = path.read_text(encoding="utf-8").splitlines()[1:] if path.exists() else []
    lines = [line for line in lines if not (line.split("\t")[0] == name and line.split("\t")[1] in ids)]
    lines += ["\t".join((name, i, level[i], ruling, batches.digest(known[i].get("en") or ""), note)) for i in ids]
    path.write_text("\n".join([head, *sorted(lines)]) + "\n", encoding="utf-8", newline="\n")


def main():
    known = batches.index()
    if sys.argv[1:2] == ["settle"]:
        name, ruling, note, *ids = sys.argv[2:]
        settle(name, ruling, note, ids, known)
        return 0
    if sys.argv[1:] == ["list"]:
        table = rulings() if TABLE.exists() else {}
        for path in sorted(DIR.glob("*.report.md")):
            name = path.name[:-len(".report.md")]
            for level, key, line in findings(path.read_text(encoding="utf-8"), known):
                en = known[key].get("en") if key else None
                print(f"{name} | {level} | {line}\n    now {batches.digest(en or '')}: {en!r}\n"
                      f"    ruling: {' | '.join(table[name, key][3:]) if (name, key) in table else 'none'}")
        return 0
    bad = problems(known)
    left = batches.unseen()
    bad += [f"in no reviewed file: {k}" for k in sorted(left)]
    print("\n".join([*bad, f"{len(bad)} problems, {len(list(DIR.glob('*.txt')))} reviewed files"]))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
