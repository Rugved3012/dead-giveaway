# Working on Dead Giveaway

- Claude owns everything outside `art/`: the poker rules, the AI, the lie detector, the tests, the game.
- Codex owns `art/` and works on the branch `codex` in its own folder. Two tools never edit the same files.
- Read `DESIGN.md` before making anything people will see. No brand names, no copied photos, no real people's faces.
- Nothing goes online and nothing is made public without the owner's yes.
- `python -m pytest` must pass before a commit.
- The wording of the prompt (`giveaway/player.py`), the moods and the judge decide what the AI says and how it is marked. After changing any of them, record new exam matches and run the whole of `lab/` again, or the results in the README no longer belong to this game.
- What counts as a lie is fixed in `giveaway/truth.py`. Do not change it after seeing results.
