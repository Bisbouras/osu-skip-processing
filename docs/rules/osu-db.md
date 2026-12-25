# osu!.db

What we know about osu!stable's map database, and how our code treats it. "Seen" means read from the owner's real database on
17 December 2026 (10,493 difficulties). "Guess" means nobody has tested it: do not build on it before step 0 settles it.

## Layout (seen)

- The osu! wiki layout, "osu! (file formats)", reads the whole file with nothing left over. The field order is in `entry_fields`
  in `research/osudb.py`.
- The database version was 20260711.
- There is one entry per difficulty, not per map set.
- A missing string and an empty string are stored differently. Keep them apart.
- Maps that were never uploaded all have set id -1, so group maps by folder, never by set id. The number at the start of a folder
  name can also differ from the set id.
- Status is one number: 1 not submitted, 2 pending, 4 ranked, 5 approved, 6 qualified, 7 loved. Pending, WIP and graveyard
  all share 2.
- An entry can point to a file that no longer exists (18 did).

## Star ratings (seen)

- They are stored as 4-byte decimals. Older versions used 8 bytes.
- Every osu!standard map has 36 ratings: each mix of none/EZ/HR, none/HT/DT, with or without HD, with or without FL.
- Taiko, catch and mania maps have 9: each mix of none/EZ/HR and none/HT/DT.
- Most osu!standard maps have no ratings for the other modes. A few dozen have taiko ones; why is not known.
- The order of the 36 is the same for most maps, but 515 had another order.
- The Big Black, hardest difficulty, for comparing: 6.9337 without mods, 7.5124 with HR, 11.028 with DT, 7.1285 with HD,
  8.2835 with FL. The website showed 6.93 without mods on the same day.
- **rosu-pp is behind osu!.** rosu-pp-py 4.0.2 gave 6.79, 7.35 and 10.72 for the first three.

## What osu! may check at startup (guesses)

- **Folder count.** The header said 2521 and `Songs` held exactly 2521 folders.
- **File dates.** Each entry's "last modified" equals the date of its `.osu` file, to the second, for all 10,475 files that
  exist. Whatever copies maps should keep the original dates.
- **Database version.** It may be how osu! knows that star ratings are out of date. "Last checked" is not: The Big Black had one
  from July 2025 with a current rating.

## How our code treats it

- One field list drives both reading and writing, so that the two cannot drift apart. (not confirmed)
- An unexpected type marker or leftover bytes stop the read with an error. The code never guesses its way past them. (not confirmed)
- The writer never overwrites an existing file. (not confirmed)
- Nothing prints the player name from the header. (not confirmed)
