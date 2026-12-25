"""Compare two osu!.db files field by field, for research. Reads both files, writes nothing.

Entries are matched by folder and .osu file name, so a removed or added entry does not make
every later entry look changed. A change of the order is reported separately. Star ratings
are compared per mod combination. The player name is never printed, only whether it changed.

Usage:
    python compare_db.py <before.db> <after.db> [max entries to list, default 40]

Exit code: 0 when nothing differs, 1 when something does.
"""
import sys
from collections import Counter

import osudb

HIDDEN = {"player"}


def raw(kind, value):
    """The bytes a value takes in the file, so that equal means equal in the file."""
    w = osudb.Writer()
    osudb._write_value(w, kind, value)
    return w.bytes()


def key(entry):
    return entry["folder"], entry["osu_file"]


def by_key(entries, path):
    result = {}
    for entry in entries:
        if key(entry) in result:
            raise ValueError(f"{path}: two entries for the same file: {key(entry)}")
        result[key(entry)] = entry
    return result


def describe_ratings(before, after):
    if not before or not after:
        return f"{len(before)} ratings -> {len(after)} ratings"
    parts = []
    if [p[0] for p in before] != [p[0] for p in after]:
        parts.append("the list of mod combinations or its order changed")
    if {p[1] for p in before} != {p[1] for p in after}:
        parts.append("the number type changed")
    old, new = dict((m, v) for m, _, v in before), dict((m, v) for m, _, v in after)
    parts += [f"mods {mods}: {old.get(mods)} -> {new.get(mods)}"
              for mods in sorted(set(old) | set(new)) if old.get(mods) != new.get(mods)]
    more = f" (and {len(parts) - 4} more)" if len(parts) > 4 else ""
    return "; ".join(parts[:4]) + more


def describe(kind, before, after):
    if kind == "sr":
        return describe_ratings(before, after)
    if kind == "tp":
        return f"{len(before)} timing points -> {len(after)} timing points"
    return f"{before!r} -> {after!r}"


def compare(path_a, path_b):
    """-> (header lines, removed keys, added keys, order changed, {key: {field: text}})"""
    header_a, entries_a = osudb.read_db(path_a)
    header_b, entries_b = osudb.read_db(path_b)
    header = []
    for name in header_a:
        if header_a[name] != header_b[name]:
            header.append(f"{name}: changed (not shown)" if name in HIDDEN
                          else f"{name}: {header_a[name]} -> {header_b[name]}")
    a, b = by_key(entries_a, path_a), by_key(entries_b, path_b)
    removed = [k for k in a if k not in b]
    added = [k for k in b if k not in a]
    reordered = [k for k in a if k in b] != [k for k in b if k in a]

    kinds = dict(osudb.entry_fields(header_a["version"]))
    kinds_b = dict(osudb.entry_fields(header_b["version"]))
    if kinds != kinds_b:
        raise ValueError("the two versions have a different entry layout: cannot compare them")
    changed = {}
    for k in a:
        if k not in b:
            continue
        fields = {name: describe(kind, a[k][name], b[k][name]) for name, kind in kinds.items()
                  if raw(kind, a[k][name]) != raw(kind, b[k][name])}
        if fields:
            changed[k] = fields
    return header, removed, added, reordered, changed


def main(path_a, path_b, limit):
    header, removed, added, reordered, changed = compare(path_a, path_b)
    with open(path_a, "rb") as f, open(path_b, "rb") as g:
        same_bytes = f.read() == g.read()
    found = bool(header or removed or added or reordered or changed)
    if found == same_bytes:
        raise AssertionError("the field comparison and the byte comparison disagree")
    if not found:
        print("NO DIFFERENCES: the two files are the same, byte for byte")
        return 0

    print(f"DIFFERENT: {len(header)} header fields, {len(removed)} entries removed, "
          f"{len(added)} added, {len(changed)} changed, "
          f"order of the rest {'changed' if reordered else 'the same'}")
    for line in header:
        print(f"  header  {line}")
    for title, keys in (("removed", removed), ("added", added)):
        for folder, osu_file in keys[:limit]:
            print(f"  {title:7} {folder} / {osu_file}")
    counts = Counter(name for fields in changed.values() for name in fields)
    if counts:
        print("  fields changed: " + ", ".join(f"{n} in {c}" for n, c in counts.most_common()))
    for (folder, osu_file), fields in list(changed.items())[:limit]:
        print(f"  changed {folder} / {osu_file}")
        for name, text in fields.items():
            print(f"            {name}: {text}")
    hidden = max(len(removed) - limit, 0) + max(len(added) - limit, 0) + max(len(changed) - limit, 0)
    if hidden:
        print(f"  ({hidden} more entries not listed)")
    return 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) not in (3, 4):
        print(__doc__)
        sys.exit(2)
    sys.exit(main(sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) == 4 else 40))
