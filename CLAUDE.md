# osu-skip-processing

A tool to import very large numbers of osu! beatmaps into **osu!stable** quickly, without osu!'s slow
one-by-one processing and without the crashes from adding too much at once.

Nothing is built yet beyond research scripts in `research/`. The language and the interface (command line
or window) are open.

## Why osu! is slow at this

- osu!stable imports each `.osz` (a zip file) one at a time when it starts: unzip, read every `.osu`
  difficulty, work out its MD5 hash, timing and star ratings, then save the results to `osu!.db`.
- It does this mostly on one core, and as a 32-bit program it runs out of memory and crashes with tens
  of thousands of maps added at once.
- Once a map is in `osu!.db`, osu! does not process it again.

## The idea

1. Extract the `.osz` files into `Songs`, one folder each, on every core (no 32-bit memory limit).
2. Read every `.osu` file and write a complete `osu!.db` directly, so osu! has nothing left to process.
3. Star ratings are the slowest part: either leave them empty for osu! to fill in later, or calculate them
   with a fast library (rosu-pp, Rust). Decide after step 0 below.

## Step 0: prove osu! accepts the file (do this before anything else)

It is **not known** what osu!stable checks when it loads `osu!.db` (folder dates, database version,
anything else). If it rejects the file, it rebuilds from scratch and the tool saves nothing. So first:

1. Let osu! build an `osu!.db` for a small `Songs` folder (about 50 maps). Keep a copy.
2. Have a prototype build one for the same folder.
3. Compare the two field by field, then start osu! on the prototype's file and confirm it does not
   reprocess.

## Rules

- **Never touch the running game.** No reading or writing osu!'s memory, no hooking the process. The tool
  only writes files osu! reads, as accepted tools such as Collection Manager do. Refuse to write
  `osu!.db` while osu! is running.
- **Back up `osu!.db` before every write**, and offer a way back. A bad database can cost a player their
  local scores and settings.
- **Never include, download or link to beatmaps.** Many use copyrighted music. The tool imports only files
  the user already has.
- **osu!stable first.** Committed players, the ones who download whole map archives, are mostly on stable.
  Lazer stores maps differently (a Realm database, files saved by hash); support it only if people ask.

## References

- `osu!.db` and `.osu` formats: the osu! wiki, "osu! (file formats)".
- Existing libraries that read and write `osu!.db`: OsuParsers (C#), among others.
- Fast star ratings: rosu-pp (Rust).
