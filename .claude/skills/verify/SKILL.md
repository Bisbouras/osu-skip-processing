---
name: verify
description: How to test this project and see it running. Use it before you report any change as done, when you check somebody else's work, and whenever you need to see what a user sees.
---

# Checking osu-skip-processing

## 1. The full check, always

```
py research\osudb.py roundtrip C:\osu-test\research\baseline.db
```

It reads the database, writes it again in memory and compares every byte. It passes when the line starts with `IDENTICAL:`.

If `baseline.db` does not exist yet, copy the real `osu!.db` to your scratchpad and use that copy. Never run it on the live file, and
say in the report which file you used.

## 2. The test install, for anything osu! has to accept

Only in `C:\osu-test`, never in the real osu! folder. It runs on the owner's normal Windows profile. The owner starts
osu! there, so give them the steps and ask what osu! showed.

1. Check that osu! is closed, the owner's normal one too: `Get-Process -Name "osu!" -ErrorAction SilentlyContinue` shows nothing.
2. Keep a copy of the `osu!.db` that is there, then put the new one in its place.
3. The owner starts `C:\osu-test\osu!.exe`, opens song select, waits until nothing is processing, and closes it.
4. Compare the database before and after with `research\analyze.py`, and ask whether osu! showed any processing.

## 3. What else, by what you changed

| Changed | Also do |
| --- | --- |
| A bug | Its test fails on the old code first, then passes |
| How `osu!.db` is read or written | Run the full check on a copy of the real database too: it has far more maps than the test one |
| Star ratings | Compare The Big Black with the numbers in `docs/rules/osu-db.md` |
| `research\make_batch.py` | Run it into a new folder in your scratchpad and compare the files with `manifest.txt` |

## 4. Afterwards

Stop everything you started and delete your database copies. In the report, quote the lines you saw and say what you did not check.

**Not covered by any of this:** a very large library, other people's databases, older or newer osu! versions, and whether osu!
accepts a database that the full check calls identical in form but that holds other maps.
