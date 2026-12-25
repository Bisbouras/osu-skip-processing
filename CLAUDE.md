# osu-skip-processing

A tool to import very large numbers of osu! beatmaps into **osu!stable** quickly, without osu!'s slow
one-by-one processing and without the crashes from adding too much at once.

The goal: drop in every ranked map at once, open the game and play, with nothing left to process.

Nothing is built yet beyond research scripts in `research/`. The language and the interface (command line
or window) are open.

How the chats work together: `docs/chat-roles.md`. What comes next, and what was decided: `docs/plans.md`.

## Layout

| Path | What |
| --- | --- |
| `research/` | Python scripts that read, rewrite and summarize `osu!.db`, and pack test maps |
| `docs/rules/osu-db.md` | What we know about `osu!.db`, and what is still a guess. Read it before you touch anything that reads or writes the file, and change it there when it no longer holds |
| `docs/chat-roles.md`, `docs/brief-template.md` | How the chats split the work, and the form for a task |
| `docs/plans.md`, `docs/findings.md` | What comes next, and the bugs. Not in git, because the repository is public |
| `CHANGELOG.md` | What changed in each version |
| `C:\osu-research` | The test maps (`batch`), the owner's steps for the test install (`INSTRUCTIONS.txt`) and a backup of the real databases (`real-backup`). Not in the repository |
| `C:\osu-test` | The test install of osu!. Not in the repository |

## Why osu! is slow at this

- osu!stable imports each `.osz` (a zip file) one at a time when it starts: unzip, read every `.osu`
  difficulty, work out its MD5 hash, timing and star ratings, then save the results to `osu!.db`.
- It does this mostly on one core, and as a 32-bit program it runs out of memory and crashes with tens
  of thousands of maps added at once.
- Once a map is in `osu!.db`, osu! does not process it again.

## The idea

1. Extract the `.osz` files into `Songs`, one folder each, on every core (no 32-bit memory limit).
2. Read every `.osu` file and write a complete `osu!.db` directly, so osu! has nothing left to process.
3. Star ratings are the slowest part: either leave them empty for osu! to fill in later, or calculate them.
   Not with rosu-pp (Rust): it is fast, but on 17 December 2026 its numbers were behind osu!'s own. Decide
   after step 0 below.

## Step 0: prove osu! accepts the file (do this before anything else)

It is **not known** what osu!stable checks when it loads `osu!.db` (folder dates, database version,
anything else). If it rejects the file, it rebuilds from scratch and the tool saves nothing. So first:

1. Let osu! build an `osu!.db` for a small `Songs` folder (about 50 maps). Keep a copy.
2. Have a prototype build one for the same folder.
3. Compare the two field by field, then start osu! on the prototype's file and confirm it does not
   reprocess.

## Rules

- **Tests only touch `C:\osu-test`,** never the real osu! folder (`%LOCALAPPDATA%\osu!`). Reading a copy of the
  real `osu!.db` is fine.
- **Never touch the running game.** No reading or writing osu!'s memory, no hooking the process. The tool
  only writes files osu! reads, as accepted tools such as Collection Manager do. Refuse to write
  `osu!.db` while osu! is running.
- **Back up `osu!.db` before every write**, and offer a way back. A bad database can cost a player their
  local scores and settings.
- **Never include, download or link to beatmaps.** Many use copyrighted music. The tool imports only files
  the user already has.
- **osu!stable first.** Committed players, the ones who download whole map archives, are mostly on stable.
  Lazer stores maps differently (a Realm database, files saved by hash); support it only if people ask.
- **Never read or print secrets** (`.env` files, keys, certificates). Common ones are also blocked in
  `.claude/settings.json`.
- **Claude does not commit or push.** The owner does.

## Testing

How to check the project: the `verify` skill (`.claude/skills/verify/SKILL.md`). Use it before you call
anything done. The full check is `py research\osudb.py roundtrip C:\osu-test\research\baseline.db`.

## References

- `osu!.db` and `.osu` formats: the osu! wiki, "osu! (file formats)".
- Existing libraries that read and write `osu!.db`: OsuParsers (C#), among others.
- Star ratings: osu!'s own code (C#), published by the osu! team. rosu-pp (Rust) is faster but was out of date.
