"""QA tour (phase 8): every text and every redrawn texture on screen, from cold boots of the English and the Japanese disc.

    python -X utf8 tools/tour.py [CASE ..]     run the cases that are not current (a prefix picks several), then the sheets
    python -X utf8 tools/tour.py --sheets      only rebuild the sheets, the coverage logs and build/strings.tsv
    python -X utf8 tools/tour.py --check       exit 1 unless every row of gfx/text.tsv was drawn (or is waived with a
                                               reason in docs/gfx_unshown.tsv) and every case is current
    python -X utf8 tools/tour.py --list        names of the cases

Scenes come from tools/debug/warp.lua, viewers and hooks from tools/debug/tour.lua. Runs land in
work/qa/runs/<en|jp>/<case>/, sheets in work/qa/tour/<group>/: English at the left, the same screen of the original at
the right, each tile under its name; work/qa/tour/tiles.tsv lists the tiles of each sheet. work/qa/cover/<case>/log.txt
has one "TEXT <address>" line per string drawn, build/strings.tsv the addresses (made up: bank << 12 | row)."""
import argparse
from collections import defaultdict
from functools import cache
import hashlib
import json
from pathlib import Path
import re
import shutil
from struct import unpack_from
import sys

from PIL import Image, ImageDraw, ImageFont

import gfx
import gstex
from build import BUILD, ROM
from disc import Disc, ELF_LBA, ELF_SIZE
from extract import PACKS
from skill import SCRIPTS

sys.path.append(SCRIPTS)
from pool import run_cmd, run_pool  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
QA = ROOT / "work/qa"
DISCS = {"en": BUILD, "jp": ROM}
HOOKS = [ROOT / "tools/debug" / f"{n}.lua" for n in ("warp", "measure", "tour")]
BANKS = sorted(p.stem for p in (ROOT / "script").glob("*.json"))
SCRIPT = {n: json.loads((ROOT / f"script/{n}.json").read_text(encoding="utf-8")) for n in BANKS}
SETUP_SLOTS = 0x17FE38  # offset of the setup utility's string table in SLPS; get_string's index is the slot + 2
WAIVED = ROOT / "docs/gfx_unshown.tsv"

# crop x, y, w, h of the frame (None: all of it), and the zoom of the English and of the Japanese side. Tiles under
# 975 px wide go two to a row.
CROPS = {
    "speech": ((45, 60, 550, 115), 2, 1), "ending": ((90, 305, 430, 120), 2, 1), "win": ((225, 225, 400, 160), 2, 1),
    "card": ((55, 100, 530, 265), 1.25, .55), "util": ((60, 105, 520, 250), 1.25, .6),
    "browser": ((60, 70, 520, 310), 1.25, .6), "dialog": ((85, 70, 475, 345), 1.4, .6),
    "rankstar": ((195, 180, 250, 150), 1.5, 1), "rankrow": ((25, 355, 220, 112), 1.5, 1),
    "rankvs": ((0, 415, 640, 50), 1.5, 1), "dnas": ((40, 195, 560, 85), 2, 1), "hud": ((0, 0, 597, 70), 2, 1), "screen": (None, 2, 1), "small": (None, 1, .5),
}
SIDE = 1950  # longest side of a sheet


def done(bank):
    return [i for i, r in enumerate(SCRIPT[bank]) if r["status"] == "done"]


def chunks(items, n):
    return [items[i:i + n] for i in range(0, len(items), n)]


def case(scene, frames, group, crop="screen", shots="", **variables):
    return dict(scene=scene, frames=frames, group=group, crop=crop, shots=shots, vars=variables)


def played(scene, bank, crop, frames, **more):
    """A scene with text that is played to its last line."""
    more = {"AUTO": 1, **more}
    return case(scene, frames, bank, crop, DONE=",".join(map(str, done(bank))), DONE_N1=len(SCRIPT[bank]), **more)


def setup_groups():
    """Texts of the setup utility for tour.lua's UTIL: prompts alone, the rest a few to a dialog."""
    from textfit import SETUP_PROMPTS, fields
    rows, loose, room = [], [], 0
    for i in done("setup"):
        row = SCRIPT["setup"][i]
        index = (row["slots"][0] - SETUP_SLOTS) // 4 + 2
        n = fields(row["jp"]) if i in SETUP_PROMPTS else 0
        if n:
            rows.append(f"{index}{'?coy'[n]}")
            continue
        lines = sum(len(line) // 28 + 1 for line in row["en"].split("\n"))
        if loose and room + lines > 6:
            rows.append(",".join(loose))
            loose, room = [], 0
        loose.append(str(index))
        room += lines
    return rows + [",".join(loose)]


def browser_groups():
    out, group, room = [], [], 0
    for i in done("browser"):
        row = SCRIPT["browser"][i]
        lines = row["en"].count("<BR>") + 1
        if group and room + lines > 8:
            out.append(",".join(group))
            group, room = [], 0
        group.append(row["notes"].split()[-1])
        room += lines
    return out + [",".join(group)]


def cases():
    out = {}
    for ch in range(1, 13):
        out[f"story_{ch:02}"] = played(f"story_ch{ch:02}", f"story_ch{ch:02}", "speech", 9000, MASH_GAP=60)
    # "!?", "?" and a drill's whirr: the scenes pass over these rows when each line is drawn whole
    for scene, name, row, crop in (("story_ch07", "story_07", 10, "speech"), ("story_ch08", "story_08", 27, "speech"),
                                   ("char_end_08", "ending_08", 19, "ending")):
        out[f"{name}_mark"] = case(scene, 1500, scene if crop == "speech" else name, crop, VIEW=row)
    for c in range(1, 16):
        out[f"ending_{c:02}"] = played(f"char_end_{c:02}", f"ending_{c:02}", "ending", 9000)
    for c in range(15):
        rows = ",".join(str(4 + 8*c + k) for k in range(8))
        out[f"win_{c:02}"] = case("win_quote", 1700, "win_quote", "win", GAME=f"8C={c:02x}", VIEW=rows)
    out["prologue"] = played("story_prologue", "prologue", "small", 9000)
    out["true_ending"] = played("true_ending", "true_ending", "small", 14000, DONE_WAIT=900)
    out["credits"] = played("credits", "credits", "small", 9000, AUTO=0, PLAIN=20)
    out["mc_dialog"] = case("mc_dialog", 1500, "mc_dialog", "card", VIEW=",".join(map(str, done("mc_dialog"))))
    out["tutorial"] = case("how_to_play", 2200, "tutorial", BUBBLE=0, BUBBLE_END=47)

    # Network texts of the game
    out["status"] = case("network", 500, "network", shots="450", STATUS_VIEW=1)
    out["dnas"] = case("network", 1500, "network", "dnas", STATUS_VIEW=2, DNAS=9, DNAS_END=45)
    out["cancelled"] = case("network", 500, "network", shots="450", STATUS_VIEW=3)
    out["offline"] = case("network", 500, "network", shots="450", STATUS_VIEW=4)
    for first in range(1, 43, 9):
        out[f"dialog_{first:02}"] = case("network", 1200, "lobby", "dialog", MENU=15, DIALOG=first,
                                         DIALOG_END=min(first + 8, 42))
    for code in range(1, 13):
        out[f"error_{code:02}"] = case("network", 500, "lobby", "dialog", "450", MENU=15, POKE=f"29f0c0={code:02x}")
    # The utilities behind the network menu
    for k, part in enumerate(chunks(setup_groups(), 26), 1):
        out[f"setup_{k}"] = case("network", 1700 + 110*len(part), "setup", "util",
                                 INPUTS="560:down 670:circle", UTIL=";".join(part))
    for k, part in enumerate(chunks(browser_groups(), 45), 1):
        out[f"browser_{k}"] = case("network", 1700 + 60*len(part), "browser", "browser",
                                   INPUTS="560:down 610:down 670:circle", NFTEXT=";".join(part))

    # Menus
    out["boot"] = case("boot_logos", 720, "menus", shots="200,260,320,380,440,500,560,620,680")
    out["title"] = case("title", 420, "menus", shots="410")
    out["title_menu"] = case("title_menu", 520, "menus", shots="510")
    out["mode"] = case("mode_select", 900, "menus", shots="560,660,760", INPUTS="600:right 700:right")
    out["char"] = case("char_select", 480, "menus", shots="470")
    for c in range(15):
        out[f"char_{c:02}"] = case("vs_char_select", 480, "characters", shots="470", GAME=f"8C={c:02x} 8D={c:02x}")
    out["stage"] = case("stage_select", 1010, "menus", shots="640,700,760,820,880,940,1000",
                        INPUTS="660:down 720:right 780:right 840:down 900:left 960:left")
    for k in range(5):
        out[f"continue_{k}"] = case("continue_screen", 560, "menus", shots="550", TIP=k) | {"hook": "tools/debug/tip.lua"}
    out["option"] = case("option", 520, "menus", shots="510")
    out["keys"] = case("key_assign", 580, "menus", shots="570")
    out["defaults"] = case("option_reset", 540, "menus", shots="530")
    out["clear_ranking"] = case("option_rank_clear", 540, "menus", shots="530")
    out["ranking"] = case("ranking", 520, "menus", shots="510")
    out["challenger"] = case("challenger", 520, "menus", shots="400,510")
    out["challenger_p2"] = case("challenger", 520, "menus", shots="400,510", GAME="8C=0c 8D=0c")
    out["join"] = case("char_select", 480, "menus", shots="470", GAME="92=ff 93=01")
    out["join_2"] = case("char_select", 480, "menus", shots="470", GAME="92=ff 93=00")
    out["gallery"] = case("gallery", 520, "menus", shots="510")
    out["gallery_art"] = case("gallery_art", 620, "menus", shots="610")
    out["gallery_movie"] = case("gallery", 1640, "menus", shots="1620",
                                INPUTS="460:circle " + " ".join(f"{540 + 28 * k}:right" for k in range(37)))
    out["gallery_sound"] = case("gallery", 1360, "menus", shots="570,980,1340",
                                INPUTS="460:right 510:circle " + " ".join(f"{580 + 28 * k}:right" for k in range(25)))
    out["network"] = case("network", 800, "network", shots="580,640,690,740",
                          INPUTS="600:down 650:down 700:down")
    out["net_file"] = case("network", 500, "network", shots="490", NETSTATE=7)
    out["net_player"] = case("network", 1300, "network", shots="550,640,690,740,900,960,1010,1060,1110,1160,1210,1260",
                             NETSTATE=8, INPUTS="600:down 650:down 700:down 750:up 800:up 850:circle 910:down "
                                                "970:down 1020:down 1070:down 1120:down 1170:down 1220:down")
    out["net_keys"] = case("network", 1300, "network", shots="893,943,993,1043,1093,1143",
                           NETSTATE=8, INPUTS="600:down 650:down 700:down 750:up 800:up 850:circle 890:circle 910:down "
                                              "940:circle 960:down 990:circle 1010:down 1040:circle 1060:down 1075:down "
                                              "1090:circle")
    out["net_ok"] = case("network", 1060, "network", shots="945,974,1050", NETSTATE=8,
                         INPUTS="600:down 650:down 700:down 750:up 800:up 850:circle 890:right 905:circle 920:left 940:up "
                                "970:circle")
    out["net_rooms"] =case("network", 500, "network", shots="490", NETSTATE=9)
    out["net_lobby"] = case("network", 760, "network", shots="540,640,740", NETSTATE=10, INPUTS="560:circle 660:down")
    for room in range(2, 6):
        out[f"net_lobby_{room}"] = case("network", 550, "network", shots="540", NETSTATE=10, POKE=f"29f0c1={room-1:02x}")
    for r in range(25):
        out[f"rank_{r:02}"] = case("network", 640, "ranks", "rankstar+rankrow", "450,630", NETSTATE=11, RANK=r,
                                   INPUTS="520:circle", POKE="29f0c2=" + ("0f" if r < 12 else "02"))
        out[f"rank_vs_{r:02}"] = case("vs_char_select", 480, "ranks", "rankvs+rankvs", "470", GAME="82=03", RANK=r)

    # Battle
    out["battle"] = case("battle", 720, "battle", shots="700")
    for c in range(0, 15, 2):  # name plates: each character at the left or the right, half of them at both
        out[f"plates_{c:02}"] = case("battle", 700, "battle", "hud", "690", GAME=f"8C={c:02x} 8D={(c + 1) % 15:02x}")
        out[f"plates_{c + 1:02}"] = case("battle", 700, "battle", "hud", "690",
                                         GAME=f"8C={(c + 1) % 15:02x} 8D={c:02x}")
    out["pause"] = case("battle_pause", 920, "battle", shots="910")
    out["pause_vs"] = case("battle_pause", 920, "battle", shots="910", GAME="82=02 93=01")
    out["pause_3"] = case("battle_pause", 920, "battle", shots="910", GAME="82=03")
    out["pause_story"] = case("battle_pause", 920, "battle", shots="910", GAME="82=01")
    out["quit"] = case("battle_abort", 1100, "battle", shots="1000,1090")
    out["line_error"] = case("battle", 720, "battle", shots="700", SIGN=196)

    # Saves with the largest and smallest values (tools/debug/save.py), loaded by the game itself
    for save in ("max", "min", "one"):
        for screen, keys, more in (("ranking", "6 circle;400 -", {"POKE": "29cd99=08"}), ("mode", "6 circle;400 -", {}),
                                   ("option", "6 down;20 -;6 circle;400 -", {}),
                                   ("gallery", "6 down;20 -;6 down;20 -;6 down;20 -;6 circle;400 -", {})):
            out[f"stress_{save}_{screen}"] = c = case("", 0, "stress", shots="1480,1850", **more)
            c.update(sav=f"edit_stress_{save}.ps2", route=TITLE + keys)
    return out


# Boots with a save on the card: loads it, skips the logos and the opening, and waits at the title menu.
TITLE = "300 -;6 circle;120 -;6 circle;120 -;6 circle;60 -;" + "6 start;50 -;"*13 + "90 -;6 start;60 -;"


# --- redrawn textures ---------------------------------------------------------------------------------------------

def textures():
    """[(where, container, slots, sprite, text)] of gfx/text.tsv."""
    out = []
    for line in (ROOT / "gfx/text.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        cells = line.split("\t")
        if len(cells) < 5:
            continue
        lba, slots, sprite = cells[1].split("@")[0].split(":")
        numbers = set()
        for part in slots.split(","):
            first, _, last = part.partition("-")
            numbers.update(range(int(first), int(last or first) + 1))
        out.append((cells[1], int(lba), numbers, int(sprite), cells[3]))
    return out


@cache
def layouts():
    """{container: [(slot of a layout, the records of its sprites, slot offsets)]}"""
    out = {}
    for lba in {t[1] for t in textures()}:
        c = gstex.Container(lba)
        out[lba] = [(i, [s.record for s in c.sprites(i)], c.offsets) for i in c.spans if c.layout(i)]
    return out


@cache
def copies():
    """{where: records of the sprites that show this lettering}. Some sheets hold a picture twice, gfx.py redraws both and
    the game may draw either; other sprites overlap it, or show it in another palette. Each sprite that covers four
    fifths of the redrawn area counts. Kept in work/qa/copies.json as long as the table and the code are the same."""
    note = QA / "copies.json"
    key = "2" + "".join(digest(ROOT / p) for p in ("gfx/text.tsv", "tools/gfx.py", "tools/gstex.py"))
    if note.exists():
        old = json.loads(note.read_text())
        if old["key"] == key:
            return old["copies"]
    out, sheet = {}, None
    for t in sorted(textures(), key=lambda t: t[1]):
        if sheet is None or sheet.box.lba != t[1]:
            sheet = gfx.Sheet(t[1])
        base = sheet.table[t[3]]
        px, py, w, h = map(int, t[0].split("@")[1].split(",")) if "@" in t[0] else (0, 0, base.w, base.h)
        out[t[0]] = sorted({
            s.record for one in sheet.twins(min(t[2]), base) for s in sheet.table if s.key[:3] == one.key[:3]
            and max(0, min(s.x + s.w, one.x + px + w) - max(s.x, one.x + px))
            * max(0, min(s.y + s.h, one.y + py + h) - max(s.y, one.y + py)) >= .8 * w * h})
    note.write_text(json.dumps(dict(key=key, copies=out)))
    return out


SPR = re.compile(r"^SPR (\d+) (\w{32}) (\w+) (\w+) (\d+)", re.M)


def drawn(disc, names):
    """{where: [(case, shot)]} for the rows of gfx/text.tsv the runs drew."""
    index = defaultdict(list)
    for t in textures():
        for i, records, offsets in layouts()[t[1]]:
            for record in copies()[t[0]]:
                index[len(records), record].append((t, i, offsets))
    out = defaultdict(list)
    for name in names:
        log = QA / "runs" / disc / name / "log.txt"
        for m in SPR.finditer(log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""):
            layout, tex = int(m[3], 16), int(m[4], 16)
            for t, i, offsets in index[int(m[1]), m[2]]:
                if any(o and layout - offsets[i] + o == tex and k in t[2] for k, o in enumerate(offsets)):
                    out[t[0]].append((name, f"g{int(m[5]):06}"))
    return out


# --- runs -----------------------------------------------------------------------------------------------------------

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha1").hexdigest()


def stamp(path):
    """SHA-1 of a disc image, kept beside the runs as long as its size and time are the same."""
    note = QA / "runs" / f"{path.stem[:12].strip()}.sha1"
    at = f"{path.stat().st_size} {path.stat().st_mtime_ns}"
    if note.exists() and note.read_text().split("\n")[0] == at:
        return note.read_text().split("\n")[1]
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text(f"{at}\n{digest(path)}")
    return note.read_text().split("\n")[1]


class Runs:
    def __init__(self, table):
        self.table = table
        self.sprites = " ".join(sorted({f"{len(r)}:{record}" for t in textures() for _, r, _ in layouts()[t[1]]
                                        for record in copies()[t[0]]}))
        self.base = {d: stamp(p) for d, p in DISCS.items()}
        self.hooks = [digest(p) for p in HOOKS]

    def key(self, job):
        disc, name = job
        run = {k: v for k, v in self.table[name].items() if k not in ("group", "crop")}
        if "hook" in run:
            run["hook"] = digest(ROOT / run["hook"])
        save = digest(ROOT / "work/saves" / run["sav"]) if "sav" in run else ""
        text = json.dumps([self.base[disc], self.hooks, run, self.sprites, save], sort_keys=True)
        return hashlib.sha1(text.encode()).hexdigest()

    @staticmethod
    def out(job):
        return QA / "runs" / job[0] / job[1]

    def marker(self, job):
        return self.out(job) / "done"

    def run(self, job):
        disc, name = job
        c, out = self.table[name], self.out(job)
        shutil.rmtree(out, ignore_errors=True)  # a private memory card and old shots
        out.mkdir(parents=True)
        cmd = [sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), str(DISCS[disc]), "--out", str(out),
               *(["--sav", str(ROOT / "work/saves" / c["sav"]), "--route-str", c["route"]] if "sav" in c else
                 ["--frames", str(c["frames"])])]
        for hook in [*HOOKS, *([ROOT / c["hook"]] if "hook" in c else [])]:
            cmd += ["--script", str(hook)]
        for k, v in {"SCENE": c["scene"], "SPRITES": self.sprites, **c["vars"]}.items():
            cmd += ["--var", f"{k}={v!r}"]
        if c["shots"]:
            cmd += ["--shots", c["shots"]]
        return run_cmd(cmd, out / "emu.txt", 300)


# --- coverage -------------------------------------------------------------------------------------------------------

def pack_marks(path):
    """{(rows, glyphs, last offset): bank} of the text packs on a disc."""
    from verify_build import descriptor, read
    out = {}
    with ROM.open("rb") as a, path.open("rb") as b:
        disc = Disc(a)
        containers = {id(disc.elf): read(b, ELF_LBA, ELF_SIZE)}

        def follow(lba):
            return next(descriptor(containers[id(c)], off) for c, off in disc.references[lba] if id(c) in containers)

        for lba, old in disc.overlays.items():
            entry = follow(lba)
            containers[id(old)] = entry.unpack(read(b, entry.lba, entry.stored_size))
        for lba, (bank, slot) in PACKS.items():
            if bank == "unused":
                continue
            entry = follow(lba)
            raw = entry.unpack(read(b, entry.lba, entry.stored_size))
            at, = unpack_from("<I", raw, slot*4)
            rows, glyphs = unpack_from("<HH", raw, at)
            out[rows, glyphs, unpack_from("<I", raw, at + rows*4)[0]] = bank
    return out


def coverage(names):
    """build/strings.tsv and one log a case for textcover.py."""
    address = {(b, i): (n + 1) << 12 | i for n, b in enumerate(BANKS) for i in range(len(SCRIPT[b]))}
    lines = [f"{SCRIPT[b][i]['id']}\t{a:x}" for (b, i), a in address.items() if SCRIPT[b][i]["status"] == "done"]
    (ROOT / "build/strings.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    marks = pack_marks(BUILD)
    lobby = {f"{r['offset']:06x}": i for i, r in enumerate(SCRIPT["lobby"])}
    lobby["030d58"] = lobby["02ef98"]  # the error line is formatted into a buffer there (0x00412BD8), then drawn
    messages = {r["notes"].split()[-1]: i for i, r in enumerate(SCRIPT["browser"])}
    slots = {str((s - SETUP_SLOTS)//4 + 2): i for i, r in enumerate(SCRIPT["setup"]) for s in r.get("slots", ())}
    others = {"lobby": lobby, "browser": messages, "setup": slots}
    shutil.rmtree(QA / "cover", ignore_errors=True)
    for name in names:
        log = QA / "runs/en" / name / "log.txt"
        found = set()
        for m in re.finditer(r"^TEXT (\S+):(\w+)", log.read_text(encoding="utf-8", errors="replace"), re.M):
            if m[1] in others:
                row = m[1], others[m[1]].get(m[2])
            else:
                row = marks.get(tuple(map(int, m[1].split("_")))), int(m[2])
            if row in address:
                found.add(address[row])
        out = QA / "cover" / name
        out.mkdir(parents=True)
        (out / "log.txt").write_text("".join(f"TEXT {a:X}\n" for a in sorted(found)), encoding="utf-8", newline="\n")


# --- sheets ---------------------------------------------------------------------------------------------------------

FONT = ImageFont.load_default(16)


def shots(name):
    """[(label, English shot, Japanese shot)] of a case. Sprite shots are paired by the sprites they show."""
    runs = {d: QA / "runs" / d / name for d in DISCS}
    out = []
    for path in sorted(runs["en"].glob("*.png")):
        if path.name != "final.png" and not re.match(r"g\d{6}", path.name):
            out.append((path.stem, path, runs["jp"] / path.name))
    where = {}
    for d in DISCS:
        rows = SPR.findall((runs[d] / "log.txt").read_text(encoding="utf-8", errors="replace"))
        where[d] = [((n, s), runs[d] / f"g{int(at):06}.png") for n, s, _, _, at in rows]
    other = dict(reversed(where["jp"]))
    taken = set()
    for sprite, path in where["en"]:
        if path not in taken and path.exists():
            taken.add(path)
            out.append((path.stem, path, other.get(sprite, Path())))
    return out


def tile(label, en, jp, crop):
    box, zoom, small = CROPS[crop]
    pictures = []
    for path, z in ((en, zoom), (jp, small)):
        if not path.is_file():
            pictures.append(Image.new("RGB", (round((box[2] if box else 640)*z), 60), (90, 0, 0)))
            continue
        im = Image.open(path).convert("RGB")
        if box and im.width == (597 if crop == "hud" else 640):
            im = im.crop((box[0], box[1], box[0] + box[2], box[1] + box[3]))
        if z != 1:
            im = im.resize((round(im.width*z), round(im.height*z)), Image.Resampling.LANCZOS)
        pictures.append(im)
    width = sum(p.width for p in pictures) + 8
    out = Image.new("RGB", (width, max(p.height for p in pictures) + 22), (60, 0, 70))
    ImageDraw.Draw(out).text((4, 1), label, font=FONT, fill=(255, 255, 255))
    out.paste(pictures[0], (0, 22))
    out.paste(pictures[1], (pictures[0].width + 8, 22))
    return out


def sheets(table):
    """Sheets of at most 1950 px a side. Pixels already on disk are left alone, so their verdicts stay."""
    groups = defaultdict(list)
    for name, c in table.items():
        pictures = shots(name)
        if "+" in c["crop"]:  # a crop for each of the case's own shots; the sprite shots show the same screens
            pictures = [p for p in pictures if not p[0].startswith("g0")]
        for k, (label, en, jp) in enumerate(pictures):
            crop = c["crop"].split("+")[k] if "+" in c["crop"] else c["crop"]
            crop = "screen" if label.startswith("g0") and CROPS[crop][0] else crop
            groups[c["group"], crop].append((f"{name} {label}", en, jp, crop))
    seen, keep, index = set(), set(), []
    for (group, crop), tiles in groups.items():
        page, height, number = [], 0, 1
        columns = 1

        def flush():
            nonlocal page, height, number
            if not page:
                return
            wide, tall = max(t.width for _, t in page) + 6, max(t.height for _, t in page) + 6
            rows = (len(page) + columns - 1) // columns
            sheet = Image.new("RGB", (wide * min(columns, len(page)), tall * rows), (60, 0, 70))
            for i, (_, t) in enumerate(page):
                sheet.paste(t, (i % columns * wide, i // columns * tall))
            path = QA / "tour" / group / f"{group}_{crop}_{number:02}.png"
            path.parent.mkdir(parents=True, exist_ok=True)
            keep.add(path)
            index.extend(f"{path.relative_to(QA / 'tour').with_suffix('').as_posix()}\t{n}" for n, _ in page)
            old = Image.open(path).convert("RGB") if path.exists() else None
            if old is None or old.size != sheet.size or old.tobytes() != sheet.tobytes():
                sheet.save(path)
            else:
                path.touch()  # made again from runs of today's disc: qa_gate.py goes by the file's time
            page, height, number = [], 0, number + 1

        for label, en, jp, kind in tiles:
            pixels = hashlib.sha1(en.read_bytes()).hexdigest()
            if pixels in seen:
                continue
            seen.add(pixels)
            t = tile(label, en, jp, kind)
            columns = max(1, SIDE // (t.width + 6))
            height = max(height, t.height + 6)
            if (len(page) // columns + 1) * height > SIDE:
                flush()
                height = t.height + 6
            page.append((label, t))
        flush()
    for path in (QA / "tour").rglob("*.png"):
        if path not in keep:
            path.unlink()
    (QA / "tour/tiles.tsv").write_text("\n".join(index) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(keep)} sheets, {len(index)} tiles in {QA / 'tour'}")


def check(runs, table):
    """Rows of gfx/text.tsv no run drew, and cases that are not current."""
    bad = [f"{d} {n}: not run on this build" for d in DISCS for n in table
           if not runs.marker((d, n)).exists() or runs.marker((d, n)).read_text().strip() != runs.key((d, n))]
    waived = {}
    if WAIVED.exists():
        for line in WAIVED.read_text(encoding="utf-8").splitlines()[1:]:
            cells = line.split("\t")
            if len(cells) > 1 and cells[1].strip():
                waived[cells[0]] = cells[1]
    shown = drawn("en", table)
    for where, *_, text in textures():
        if text and where not in shown and where not in waived:
            bad.append(f"never drawn: {where} {text!r}")
    for where in waived:
        if where in shown:
            bad.append(f"{where} is waived in {WAIVED.name} but was drawn")
    print(*bad, sep="\n")
    print(f"{len(shown)} texture rows drawn, {len(waived)} waived, {len(bad)} problems")
    return bool(bad)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("case", nargs="*")
    ap.add_argument("--sheets", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--disc", choices=DISCS, help="run the cases of one disc only, and make no sheets")
    ap.add_argument("--workers", type=int)
    a = ap.parse_args()
    table = cases()
    if a.list:
        print(*table, sep="\n")
        return 0
    runs = Runs(table)
    if a.check:
        return check(runs, table)
    names = [n for n in table if not a.case or any(n.startswith(p) for p in a.case)]
    if not a.sheets:
        jobs = [(d, n) for n in names for d in DISCS if a.disc in (None, d)]
        result = run_pool(jobs, runs.run, workers=a.workers, key=runs.key, marker=runs.marker,
                          cost=lambda j: table[j[1]]["frames"])
        failed = {j: r for j, r in result.items() if r.startswith("FAIL")}
        print(f"{sum(r == 'ok' for r in result.values())} runs, {sum(r == 'skipped' for r in result.values())} current, "
              f"{len(failed)} failed", *failed.items(), sep="\n")
        if failed:
            return 1
        if a.case or a.disc:
            return 0
    coverage(table)
    sheets(table)
    return 0


if __name__ == "__main__":
    sys.exit(main())
