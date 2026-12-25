# osu!.db

What we know about osu!stable's map database, and how our code treats it. "Seen" means read from the owner's real database on
17 December 2026 (10,493 difficulties), unless another date or place is given. "Guess" means nobody has tested it: do not build
on it before step 0 settles it.

## Layout (seen)

- The osu! wiki layout, "osu! (file formats)", reads the whole file with nothing left over. The field order is in `entry_fields`
  in `research/osudb.py`.
- The database version is 20261217, in the test install and in the real one (seen 25 December 2026). On 17 December it was
  still 20260711. The file layout is the same for both.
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

## What osu! does at startup

Seen on 25 and 26 December 2026 in the test install: 56 map folders, 237 difficulties, logged out, each start done once unless
noted. osu! was open for 26 to 85 seconds each time, loading included. No map was played, and the owner was asked to stay on
the map that was selected. To see whether osu! did work again, nine difficulties had a wrong star rating and a wrong number of
circles.

**Seen**

- **It keeps what is in the file.** No start corrected a wrong value on a map we had not changed.
- **What this cannot show:** whether osu! opened a `.osu` file and saved nothing. A wrong number of circles stayed even on a map
  whose star ratings osu! calculated again, and no start showed it corrected.
- **Folder count: checked.** With one folder missing from the database and the count one too low, osu! showed a red message at
  the bottom right and logged `Detected a change in folder/file count (changed from 55 to 56)`. It did not add the map and
  corrected nothing on the others. It did save the new count. `Songs` has 56 folders at the top level and 66 with the folders
  inside them, so only the top level counts. In the real database the count was 2521, exactly the number of folders
  in `Songs` (17 December).
- **One missing difficulty: not noticed.** With one entry removed and the folder count right, osu! showed nothing and the
  difficulty did not come back.
- **File dates: no visible effect.** One `.osu` file got a newer date, with the same content (two starts: 54 minutes and 1 hour 46
  minutes newer). osu! showed nothing, corrected nothing and kept the old date in the database.
- **Database version: 20260711 is accepted.** osu! wrote 20261217 into the file and corrected none of the nine
  wrong star ratings.
- **Missing star ratings: filled in quietly.** All ratings of one map were removed (one osu!standard and one taiko difficulty).
  osu! showed nothing and put all 45 back, the same values in the same order, for that map only. It did not correct the wrong
  number of circles of that map.
- **An import can leave a rating empty.** One of the 237 difficulties had none after the import. osu! filled it in on the next
  start.
- **osu! wrote `osu!.db` only when it closed** (seen once, during the import). A restart with nothing to do wrote the same file
  byte for byte.
- **Logged out,** osu! changes two fields in the header: the player name, and the permissions from 5 to 0.

**Still guesses**

- After it has saved the new folder count, osu! no longer warns about the missing map.
- A map that is missing comes back when the player refreshes in song select.
- osu! notices a changed date, or wrong values, once the map is selected or played.
- A much older database version makes osu! calculate star ratings again. "Last checked" does not decide that: The Big Black had
  one from July 2025 with a current rating.
- All of this is the same with tens of thousands of maps, and while logged in.

Each entry's "last modified" equals the date of its `.osu` file: to the second for all 10,475 files that exist in the real folder,
exactly for all 237 in the test install. osu! does not need that at startup, but whatever copies maps should still keep the
original dates until the guess about selecting a map is settled.

## How our code treats it

- One field list drives both reading and writing, so that the two cannot drift apart.
- An unexpected type marker or leftover bytes stop the read with an error. The code never guesses its way past them.
- The writer never overwrites an existing file.
- Nothing prints the player name from the header.
