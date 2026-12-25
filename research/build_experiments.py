"""Build the databases for the restart experiments: what makes osu! process maps again?

Every database is control2.db plus the same small wrong values ("markers"), plus one change
of its own. A corrected marker means osu! did that work again:
  - a wrong star rating without mods: star ratings were calculated again
  - a wrong number of circles: the map's entry was made again from its .osu file
A marker that stays wrong only means that nothing new was saved. In exp2 osu! calculated the
ratings of a map again and left its wrong number of circles, so it can read a .osu file
without correcting that.

    exp0  markers only
    exp1  markers only (the change is the date of one .osu file, made in Songs)
    exp2  all star ratings of one map removed
    exp3  one entry of a map with several removed, folder count unchanged
    exp4  all entries of one folder removed, folder count one lower
    exp5  database version lowered

Commands:
    python build_experiments.py build <control2.db> <output folder>
    python build_experiments.py markers <control2.db> <osu!.db>    what became of the markers

The writer never overwrites a file. Putting a database into the test install is a separate step.
"""
import os
import sys

import osudb

CIRCLES_ADDED = 7
STARS_ADDED = 0.5
OLD_VERSION = 20260711

LOKI = "1052028 Loki - Troll of the Forsaken Cave"
BIG_BLACK = "41823 The Quick Brown Fox - The Big Black"
TOKOHANA = "1059162 yanaginagi - Tokohana (TV Size)"
SHOUT_BABY = "1173392 Ryokuoushoku Shakai - Shout Baby (TV Size)"

# (folder, difficulty). The first of each changed map is what the experiment is about.
DATE_CHANGED = (LOKI, "Walao's Hard")               # exp1
RATINGS_REMOVED = BIG_BLACK                         # exp2: one osu! and one taiko difficulty
ENTRY_REMOVED = (TOKOHANA, "Light Insane")          # exp3, carries no marker
FOLDER_REMOVED = SHOUT_BABY                         # exp4, carries no markers

MARKED = [
    DATE_CHANGED,
    (LOKI, "Mythical"),
    (BIG_BLACK, "WHO'S AFRAID OF THE BIG BLACK"),
    (BIG_BLACK, "Ono's Taiko Oni"),
    (TOKOHANA, "Hard"),
    # maps that no experiment changes, one per game mode
    ("1081920 Camellia - introduction - INSANE INFLAME", "bor's Expert"),
    ("877069 IAHN - Transform (Original Mix)", "Muzukashii"),
    ("767346 Thaehan - Bwa !", "Salad"),
    ("1015169 Thaehan - Insert Coin", "Normal"),
]


def find(entries, folder, difficulty):
    """The one entry with this folder and difficulty name."""
    found = [e for e in entries if e["folder"] == folder and e["version"] == difficulty]
    if len(found) != 1:
        raise ValueError(f"{len(found)} entries for {folder} [{difficulty}]")
    return found[0]


def rating(entry):
    """(field name, position, value) of the rating without mods in the map's own mode."""
    field = osudb.SR_KEYS[entry["mode"]]
    for i, (mods, _, value) in enumerate(entry[field]):
        if mods == 0:
            return field, i, value
    return field, None, None


def plant_markers(entries):
    for folder, difficulty in MARKED:
        entry = find(entries, folder, difficulty)
        entry["circles"] += CIRCLES_ADDED
        field, i, value = rating(entry)
        mods, marker, _ = entry[field][i]
        entry[field][i] = (mods, marker, value + STARS_ADDED)


def experiment(number, header, entries):
    """Make the one change of this experiment. Returns the entries."""
    if number == 2:
        for entry in entries:
            if entry["folder"] == RATINGS_REMOVED:
                for field in osudb.SR_KEYS:
                    entry[field] = []
    elif number == 3:
        gone = find(entries, *ENTRY_REMOVED)
        entries = [e for e in entries if e is not gone]
    elif number == 4:
        entries = [e for e in entries if e["folder"] != FOLDER_REMOVED]
        header["folder_count"] -= 1
    elif number == 5:
        header["version"] = OLD_VERSION
    return entries


def build_all(source, out_folder):
    paths = [os.path.join(out_folder, f"exp{n}-before.db") for n in range(6)]
    existing = [p for p in paths if os.path.exists(p)]
    if existing:
        raise FileExistsError(f"already there, nothing built: {existing}")
    for number, path in enumerate(paths):
        header, entries = osudb.read_db(source)
        plant_markers(entries)
        entries = experiment(number, header, entries)
        size = osudb.write_db(path, header, entries)
        print(f"wrote {path}: {len(entries)} entries, {size} bytes")


def state(now, right, wrong):
    if now is None:
        return "gone"
    if abs(now - wrong) < 0.0001:
        return "still wrong"
    if abs(now - right) < 0.0001:
        return "CORRECTED"
    return f"SOMETHING ELSE ({now})"


def show_markers(source, path):
    _, right_entries = osudb.read_db(source)
    _, entries = osudb.read_db(path)
    print(f"{'star rating':15} {'circles':15} difficulty")
    for folder, difficulty in MARKED:
        right = find(right_entries, folder, difficulty)
        found = [e for e in entries
                 if (e["folder"], e["osu_file"]) == (right["folder"], right["osu_file"])]
        if not found:
            stars = circles = "no entry"
        else:
            stars_right = rating(right)[2]
            stars = state(rating(found[0])[2], stars_right, stars_right + STARS_ADDED)
            circles = state(found[0]["circles"], right["circles"], right["circles"] + CIRCLES_ADDED)
        print(f"{stars:15} {circles:15} {folder} [{right['version']}]")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) == 4 and sys.argv[1] == "build":
        build_all(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 4 and sys.argv[1] == "markers":
        show_markers(sys.argv[2], sys.argv[3])
    else:
        print(__doc__)
        sys.exit(2)
