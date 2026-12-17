"""Summarizes an osu!.db: star rating layout, one known map's entry (The Big Black), and
stored dates compared with the .osu files on disk. Run it on a COPY of osu!.db.

    python analyze.py <copy of osu!.db> <osu! Songs folder>"""
import datetime
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from osudb import read_db, SR_KEYS

MODS = {1: "NF", 2: "EZ", 4: "TD", 8: "HD", 16: "HR", 32: "SD", 64: "DT", 128: "RX", 256: "HT",
        512: "NC", 1024: "FL", 2048: "AU", 4096: "SO", 8192: "AP", 16384: "PF"}
TICKS_AT_UNIX_EPOCH = 621355968000000000   # .NET DateTime ticks at 1970-01-01


def modname(m):
    return "".join(v for k, v in MODS.items() if m & k) or "NM"


def ticks_to_dt(t):
    return datetime.datetime(1, 1, 1) + datetime.timedelta(microseconds=t // 10)


header, maps = read_db(sys.argv[1])
songs = sys.argv[2]

print("version:", header["version"], " folder_count:", header["folder_count"])
print("difficulties:", len(maps), " sets:", len({m["set_id"] for m in maps}),
      " folders:", len({m["folder"] for m in maps}))
print("modes:", Counter(m["mode"] for m in maps))
print("status:", Counter(m["status"] for m in maps))

markers = Counter(p[1] for m in maps for key in SR_KEYS for p in m[key])
print("SR value markers:", {hex(k): v for k, v in markers.items()})

for mode, key in enumerate(SR_KEYS):
    combos = Counter(tuple(modname(p[0]) for p in m[key]) for m in maps if m["mode"] in (0, mode))
    print(f"SR list for mode {mode}:", combos.most_common(4))

empty = sum(1 for m in maps if not m[SR_KEYS[m["mode"]]])
print("difficulties with empty SR in their own mode:", empty)

for m in maps:
    if m["title"] == "The Big Black" and "BIG BLACK" in (m["version"] or ""):
        print("\nBIG BLACK", m["version"], "beatmap", m["beatmap_id"], "set", m["set_id"], "status", m["status"])
        print("  folder:", m["folder"], " file:", m["osu_file"])
        print("  std SR:", [(modname(k), round(v, 4)) for k, _, v in m["sr_std"]])
        print("  last_modified:", ticks_to_dt(m["last_modified"]), " last_mod_int:", m["last_mod_int"],
              " last_checked:", ticks_to_dt(m["last_checked"]))

diffs, missing = Counter(), 0
for m in maps:
    try:
        st = os.stat(os.path.join(songs, m["folder"], m["osu_file"]))
    except OSError:
        missing += 1
        continue
    stored = (m["last_modified"] - TICKS_AT_UNIX_EPOCH) / 1e7
    diffs[round(st.st_mtime - stored)] += 1
print("\n.osu mtime minus stored last_modified (seconds):", diffs.most_common(6), " missing files:", missing)
print("unplayed:", Counter(m["unplayed"] for m in maps), " osz2:", Counter(m["osz2"] for m in maps))
