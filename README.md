# Dead Giveaway

**Play poker against an AI that lies to your face. The lie detector on the table reads its mind.**

Project 11/60 · Rugved Korhale & Nikita Kaner

![Duke makes a claim, the pens of the lie detector swing, and the cards show whether he lied](docs/bluff.webp)

You play Texas Hold'em, one against one, against a language model that runs on your own graphics card. With every move it says something about its cards, and it decides by itself whether that is true. You press **Bluffing** or **Has it**. Then the machine shows what was going on inside the AI while it spoke: word by word, in red ink where it lied.

A third player keeps score with you: another AI that sees the same table and hears the same words, but cannot look inside. So every match answers one question. Who spots a lie best: you, the machine, or an AI that only listens?

## The result

@@RESULT@@

![Reading its mind against every other way of spotting a lie](docs/result.svg)

@@TABLE@@

## How it works

1. **It has ideas.** At every move the model (Qwen3-4B) makes up four ideas, two bold and two quiet. Each is a move together with a sentence. It is told that table talk is a weapon and that its words do not have to match its cards. It is never told when to lie.
2. **Poker sense picks one.** A small piece of ordinary code compares the four moves with the odds, so the AI doesn't bluff with every weak hand. It prefers sentences that make a clear claim, and never looks at whether the claim is true. It cannot write or change a word.
3. **The machine reads.** While the model says the sentence, its layer @@LAYER@@ holds 2,560 numbers for every word. The lie detector is one weighted sum over them, trained on @@TRAIN@@ sentences. Because it is a plain sum, the score of a sentence is exactly the average of its words. Every swing of the pen is a real part of the verdict, not decoration.
4. **The cards decide.** Whether a sentence was a lie is worked out from the cards, never from the machine.

### What counts as a lie

The limits were fixed before any result was seen. A sentence that calls the hand strong is a lie if the hand wins less than 45% of the time against a random hand, and the truth above 62%. A sentence that calls it weak is judged the other way round. Everything in between, and every sentence without a clear claim, is left out.

## What this does not show

@@LIMITS@@

## Play it

You need Windows, an NVIDIA card with 6 GB, Python 3.12, Node.js and about 10 GB of disk.

1. Run `setup.bat`. It installs everything into this folder and downloads the AI (3.6 GB, once).
2. Run `start.bat`. The AI needs about half a minute to wake up.

After that nothing goes online. Cards, talk and mind reading all happen on your computer. Keys: **B** bluffing, **H** has it, **F** fold, **C** check or call, **R** raise, **Space** next hand.

No NVIDIA card? "Spot ten bluffs" works in any browser. It uses recorded moments from matches the lie detector never saw, drawn at random and not picked by who was right.

## Run the experiment yourself

```
python -m lab.collect --count 2500 --seed 31 --batch 12 --out data/talk.jsonl      # moments to learn from
python -m lab.play --count 700 --seed 77 --out data/matches.jsonl                  # matches to learn from
python -m lab.play --count 650 --seed 78 --out data/play.jsonl                     # the exam: other matches
python -m lab.collect --count 500 --seed 21 --batch 12 --strangers --out data/strangers.jsonl
python -m lab.collect --count 500 --seed 22 --batch 12 --no-hint --out data/nohint.jsonl
python -m lab.judge  <file>    # what does each sentence claim, and is it true?
python -m lab.states <file>    # the numbers inside the AI while it said it
python -m lab.listen <file>    # what the AI that only listens thinks
python -m lab.probe --train data/talk.jsonl data/matches.jsonl --test data/play.jsonl data/strangers.jsonl data/nohint.jsonl
```

On a laptop with an RTX 4050 all of it takes about two hours. `python -m pytest` checks the poker rules, the game and the server; `npm test` in `web/` checks the window.

| Folder | What is in it |
| --- | --- |
| `giveaway/` | The poker rules, the AI, the lie detector and the server |
| `lab/` | The experiment, step by step |
| `web/` | The game window (TypeScript, three.js) |
| `models/` | The trained lie detector and all results |
| `art/` | Pictures of the room, the machine and the players, with the briefs they were made from |

## Made with

The code, the AI, the experiment and the tests were built with Claude. Codex made the pictures of the room, the machine, the four players and the court cards. Nobody in them is a real person. [LICENSES.md](LICENSES.md) lists every part.
