# Brief template

The thinker fills this in for each task. A fresh chat with only this brief must be able to do the work. Delete the lines that do
not apply. The parts between `<` and `>` are filled in for each brief, not at setup.

```
You are <Role Model>. Read docs/chat-roles.md (Shared rules and <Role>) first.

Task: <the goal in plain words, and why. What, not how.>
Decided by the owner: <what is fixed.>
Suggestions: <ideas and numbers from the thinker. Replace them if you find better, and say so.>
Must hold: <the awkward cases that are easy to miss.>

Read first: <doc sections by heading, and the files to start in.>
Rules that apply: <the hard rules and docs/rules/ sections this touches.>
Out of scope: <what not to touch, and who else is working where.>
Stop at: <for tuning: when to stop trying and report what you reached.>
Small changes to take along: <one-line changes from the list, if any.>

Tests: <what to test. For a bug fix, the test fails on the old code first.>

Done when:
- <the full check> passes. Quote the summary line.
- <a command> shows <this exact result>.
- <a screen> at <this size> shows <this>, with a picture.
- <the doc that has to change> says <this>.
- Nothing you started is still running.

Don't commit. Give me a commit message and the list of files. List anything you had to interpret.
Send your report to the thinker.
```
