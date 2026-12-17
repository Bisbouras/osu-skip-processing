"""Read and write osu!stable's osu!.db, for research.

The layout follows the osu! wiki ("osu! (file formats)" / db), checked against a real
version 20260711 database. Every type marker is checked while reading, so a format change
shows up as an error rather than as garbage.

One field list (entry_fields) drives both reading and writing, so the two cannot drift
apart. The writer never overwrites an existing file: experiments write a new file, and
copying it into an osu! folder (with osu! closed) is a separate, deliberate step.

Commands:
    python osudb.py info <osu!.db>               header summary
    python osudb.py roundtrip <osu!.db>          read, rewrite in memory, compare bytes
    python osudb.py roundtrip <osu!.db> <out>    same, and save the rewritten file
"""
import io
import os
import struct
import sys

# --- primitive types ---------------------------------------------------------------

FIXED = {"u8": "<B", "i16": "<h", "i32": "<i", "i64": "<q", "f32": "<f", "f64": "<d"}

STRING_MARKER = 0x0B
SR_PAIR_MARKER = 0x08     # precedes the Int mod combination
SR_FLOAT_MARKER = 0x0C    # Single star rating (current versions)
SR_DOUBLE_MARKER = 0x0D   # Double star rating (older versions)


class Reader:
    def __init__(self, data):
        self.data, self.pos = data, 0

    def take(self, n):
        chunk = self.data[self.pos:self.pos + n]
        if len(chunk) != n:
            raise EOFError(f"unexpected end of file at offset {self.pos}")
        self.pos += n
        return chunk

    def fixed(self, kind):
        fmt = FIXED[kind]
        return struct.unpack(fmt, self.take(struct.calcsize(fmt)))[0]

    def boolean(self):
        value = self.fixed("u8")
        if value not in (0, 1):
            raise ValueError(f"bool byte {value} at offset {self.pos - 1}")
        return value == 1

    def string(self):
        marker = self.fixed("u8")
        if marker == 0x00:
            return None                       # "no string", distinct from ""
        if marker != STRING_MARKER:
            raise ValueError(f"string marker {marker:#x} at offset {self.pos - 1}")
        length, shift = 0, 0
        while True:
            byte = self.fixed("u8")
            length |= (byte & 0x7F) << shift
            shift += 7
            if not byte & 0x80:
                break
        return self.take(length).decode("utf-8")

    def star_ratings(self):
        pairs = []
        for _ in range(self.fixed("i32")):
            marker = self.fixed("u8")
            if marker != SR_PAIR_MARKER:
                raise ValueError(f"star rating pair marker {marker:#x} at offset {self.pos - 1}")
            mods = self.fixed("i32")
            marker = self.fixed("u8")
            if marker == SR_FLOAT_MARKER:
                value = self.fixed("f32")
            elif marker == SR_DOUBLE_MARKER:
                value = self.fixed("f64")
            else:
                raise ValueError(f"star rating value marker {marker:#x} at offset {self.pos - 1}")
            pairs.append((mods, marker, value))
        return pairs

    def timing_points(self):
        return [(self.fixed("f64"), self.fixed("f64"), self.boolean())
                for _ in range(self.fixed("i32"))]


class Writer:
    def __init__(self):
        self.out = io.BytesIO()

    def fixed(self, kind, value):
        self.out.write(struct.pack(FIXED[kind], value))

    def boolean(self, value):
        self.fixed("u8", 1 if value else 0)

    def string(self, value):
        if value is None:
            self.fixed("u8", 0x00)
            return
        raw = value.encode("utf-8")
        self.fixed("u8", STRING_MARKER)
        n = len(raw)
        while True:
            byte = n & 0x7F
            n >>= 7
            self.fixed("u8", byte | (0x80 if n else 0))
            if not n:
                break
        self.out.write(raw)

    def star_ratings(self, pairs):
        self.fixed("i32", len(pairs))
        for mods, marker, value in pairs:
            self.fixed("u8", SR_PAIR_MARKER)
            self.fixed("i32", mods)
            self.fixed("u8", marker)
            self.fixed("f32" if marker == SR_FLOAT_MARKER else "f64", value)

    def timing_points(self, points):
        self.fixed("i32", len(points))
        for bpm, offset, uninherited in points:
            self.fixed("f64", bpm)
            self.fixed("f64", offset)
            self.boolean(uninherited)

    def bytes(self):
        return self.out.getvalue()


# --- layout ------------------------------------------------------------------------

def entry_fields(version):
    """(name, type) for one difficulty entry, in file order, for this database version."""
    stats = "f32" if version >= 20140609 else "u8"
    fields = [(k, "str") for k in ("artist", "artist_unicode", "title", "title_unicode",
                                   "creator", "version", "audio_file", "md5", "osu_file")]
    fields += [("status", "u8"), ("circles", "i16"), ("sliders", "i16"), ("spinners", "i16"),
               ("last_modified", "i64"),
               ("ar", stats), ("cs", stats), ("hp", stats), ("od", stats),
               ("slider_velocity", "f64")]
    if version >= 20140609:
        fields += [("sr_std", "sr"), ("sr_taiko", "sr"), ("sr_ctb", "sr"), ("sr_mania", "sr")]
    fields += [("drain_s", "i32"), ("total_ms", "i32"), ("preview_ms", "i32"),
               ("timing_points", "tp"),
               ("beatmap_id", "i32"), ("set_id", "i32"), ("thread_id", "i32"),
               ("grade_std", "u8"), ("grade_taiko", "u8"), ("grade_ctb", "u8"), ("grade_mania", "u8"),
               ("local_offset", "i16"), ("stack_leniency", "f32"), ("mode", "u8"),
               ("source", "str"), ("tags", "str"), ("online_offset", "i16"), ("title_font", "str"),
               ("unplayed", "bool"), ("last_played", "i64"), ("osz2", "bool"), ("folder", "str"),
               ("last_checked", "i64"),
               ("ignore_sound", "bool"), ("ignore_skin", "bool"), ("no_storyboard", "bool"),
               ("no_video", "bool"), ("visual_override", "bool")]
    if version < 20140609:
        fields += [("unknown_short", "i16")]
    fields += [("last_mod_int", "i32"), ("mania_scroll", "u8")]
    return fields


SR_KEYS = ("sr_std", "sr_taiko", "sr_ctb", "sr_mania")   # index = gameplay mode


def _read_value(r, kind):
    if kind in FIXED:
        return r.fixed(kind)
    return {"bool": r.boolean, "str": r.string, "sr": r.star_ratings, "tp": r.timing_points}[kind]()


def _write_value(w, kind, value):
    if kind in FIXED:
        w.fixed(kind, value)
    else:
        {"bool": w.boolean, "str": w.string, "sr": w.star_ratings, "tp": w.timing_points}[kind](value)


def _entry_bytes(entry, version):
    w = Writer()
    for name, kind in entry_fields(version):
        _write_value(w, kind, entry[name])
    return w.bytes()


# --- whole file --------------------------------------------------------------------

def parse(data):
    """Bytes of an osu!.db -> (header dict, list of entry dicts)."""
    r = Reader(data)
    header = {"version": r.fixed("i32"), "folder_count": r.fixed("i32"),
              "unlocked": r.boolean(), "unlock_date": r.fixed("i64"),
              "player": r.string()}
    count = r.fixed("i32")
    version = header["version"]
    fields = entry_fields(version)
    entries = []
    for i in range(count):
        start = r.pos
        try:
            if version < 20191106:
                r.fixed("i32")                # entry size; recomputed when writing
            entry = {name: _read_value(r, kind) for name, kind in fields}
        except Exception as ex:
            raise ValueError(f"entry {i} (starting at offset {start}): {ex}") from ex
        entries.append(entry)
    header["permissions"] = r.fixed("i32")
    if r.pos != len(data):
        raise ValueError(f"{len(data) - r.pos} unread bytes after offset {r.pos}")
    return header, entries


def build(header, entries):
    """(header, entries) -> bytes of an osu!.db. The entry count comes from len(entries)."""
    version = header["version"]
    w = Writer()
    w.fixed("i32", version)
    w.fixed("i32", header["folder_count"])
    w.boolean(header["unlocked"])
    w.fixed("i64", header["unlock_date"])
    w.string(header["player"])
    w.fixed("i32", len(entries))
    for entry in entries:
        body = _entry_bytes(entry, version)
        if version < 20191106:
            w.fixed("i32", len(body))
        w.out.write(body)
    w.fixed("i32", header["permissions"])
    return w.bytes()


def read_db(path):
    with open(path, "rb") as f:
        return parse(f.read())


def write_db(path, header, entries):
    """Write a new file. Refuses to overwrite: back up and replace by hand, with osu! closed."""
    data = build(header, entries)
    with open(path, "xb") as f:          # "x" fails if the file exists
        f.write(data)
    return len(data)


# --- commands ----------------------------------------------------------------------

def _info(path):
    header, entries = read_db(path)
    print(f"version       {header['version']}")
    print(f"folder_count  {header['folder_count']}")
    print(f"unlocked      {header['unlocked']}")
    print(f"player        {'(set)' if header['player'] else '(empty)'}")
    print(f"entries       {len(entries)}")
    print(f"sets          {len({e['set_id'] for e in entries})}")
    print(f"folders       {len({e['folder'] for e in entries})}")
    print(f"permissions   {header['permissions']}")


def _roundtrip(path, out=None):
    with open(path, "rb") as f:
        original = f.read()
    header, entries = parse(original)
    rebuilt = build(header, entries)
    if rebuilt == original:
        print(f"IDENTICAL: {len(entries)} entries, {len(original)} bytes rewritten byte for byte")
    else:
        first = next((i for i, (a, b) in enumerate(zip(original, rebuilt)) if a != b),
                     min(len(original), len(rebuilt)))
        print(f"DIFFERENT: sizes {len(original)} vs {len(rebuilt)}, first difference at offset {first}")
        print("original:", original[max(0, first - 16):first + 16].hex(" "))
        print("rebuilt: ", rebuilt[max(0, first - 16):first + 16].hex(" "))
    if out:
        print(f"wrote {write_db(out, header, entries)} bytes to {out}")
    return rebuilt == original


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "info":
        _info(sys.argv[2])
    elif len(sys.argv) >= 3 and sys.argv[1] == "roundtrip":
        sys.exit(0 if _roundtrip(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None) else 1)
    else:
        print(__doc__)
        sys.exit(2)
