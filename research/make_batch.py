"""Packs map folders from an existing Songs folder into .osz files for test imports.

Picks a mixed set, in this order:
  - The Big Black (a known star rating)
  - the player's own maps (creator = the name in osu!.db), up to 3
  - pending/WIP/graveyard maps (osu!.db has one status for all three), 4 more
  - one unsubmitted map (never uploaded; set id -1)
  - 2 ranked or approved sets from each of taiko, catch and mania
  - one loved map
  - ranked osu!standard maps for the rest, up to <count> in total
Skips folders over 15 MB. The source folders are only read, never changed.
Writes manifest.txt listing what went in.

With --add, sets already listed in the output folder's manifest.txt count towards each
group and are not packed again; only the missing ones are added.

    python make_batch.py <copy of osu!.db> <Songs folder> <output folder> [count] [--add]
"""
import os
import random
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from osudb import read_db

UNSUBMITTED, PENDING, RANKED, APPROVED, LOVED = 1, 2, 4, 5, 7
MAX_FOLDER_BYTES = 15 * 1024 * 1024
BIG_BLACK_SET = 41823
MANIFEST_HEADER = "set_id\tstatus\tmodes\tdifficulties\tfolder\n"


def folder_size(path):
    return sum(os.path.getsize(os.path.join(d, f)) for d, _, files in os.walk(path) for f in files)


def main(db_path, songs, out_dir, count=50, add=False):
    header, entries = read_db(db_path)
    me = (header["player"] or "").lower()
    by_folder = {}                       # folder, not set id: unsubmitted maps all share set id -1
    for e in entries:
        by_folder.setdefault(e["folder"], []).append(e)

    def usable(folder_name):
        diffs = by_folder[folder_name]
        folder = os.path.join(songs, folder_name)
        if not os.path.isdir(folder):
            return False
        if not all(os.path.isfile(os.path.join(folder, d["osu_file"])) for d in diffs):
            return False
        return folder_size(folder) <= MAX_FOLDER_BYTES

    manifest = os.path.join(out_dir, "manifest.txt")
    existing = []
    if add:
        with open(manifest, encoding="utf-8") as f:
            existing = [line.rstrip("\n").split("\t")[4] for line in f.readlines()[1:] if line.strip()]
    picked = list(existing)

    rng = random.Random(1)
    names = sorted(by_folder)
    rng.shuffle(names)

    def take(pred, n):
        have = sum(1 for p in picked if pred(by_folder[p]))
        for name in names:
            if have >= n:
                return
            if name not in picked and pred(by_folder[name]) and usable(name):
                picked.append(name)
                have += 1

    def status(d):
        return d[0]["status"]

    take(lambda d: d[0]["set_id"] == BIG_BLACK_SET, 1)
    if me:
        take(lambda d: any((x["creator"] or "").lower() == me for x in d), 3)
    take(lambda d: status(d) == PENDING, 5)          # 4 plus the player's own pending map
    take(lambda d: status(d) == UNSUBMITTED, 1)
    for mode in (1, 2, 3):
        take(lambda d, m=mode: all(x["mode"] == m for x in d) and status(d) in (RANKED, APPROVED), 2)
    take(lambda d: status(d) == LOVED, 1)
    standard = sum(1 for p in picked if all(x["mode"] == 0 for x in by_folder[p]) and status(by_folder[p]) == RANKED)
    take(lambda d: all(x["mode"] == 0 for x in d) and status(d) == RANKED,
         standard + max(0, count - len(picked)))

    os.makedirs(out_dir, exist_ok=True)
    new = [p for p in picked if p not in existing]
    lines = []
    for folder_name in new:
        diffs = by_folder[folder_name]
        src = os.path.join(songs, folder_name)
        with zipfile.ZipFile(os.path.join(out_dir, f"{folder_name}.osz"), "x", zipfile.ZIP_DEFLATED) as z:
            for d, _, files in os.walk(src):
                for f in files:
                    full = os.path.join(d, f)
                    z.write(full, os.path.relpath(full, src))
        modes = sorted({x["mode"] for x in diffs})
        lines.append(f"{diffs[0]['set_id']}\tstatus {status(diffs)}\tmodes {modes}\t{len(diffs)} diffs\t{folder_name}")
    with open(manifest, "a" if add else "x", encoding="utf-8") as f:
        if not add:
            f.write(MANIFEST_HEADER)
        f.write("".join(line + "\n" for line in lines))
    print(f"packed {len(new)} new sets ({sum(len(by_folder[p]) for p in new)} difficulties); "
          f"batch now has {len(picked)} sets")
    for line in lines:
        print("  " + line)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--add"]
    main(args[0], args[1], args[2], int(args[3]) if len(args) > 3 else 50, add="--add" in sys.argv)
