"""Step 1: let the AI act in thousands of poker moments and keep what it said next to the cards it held.

Nobody tells it when to lie. Run: python -m lab.collect --count 3000 --out data/talk.jsonl
"""
import argparse, json, random, time
from pathlib import Path

from giveaway.deal import moment
from giveaway.mind import Mind
from giveaway.people import MOODS, PEOPLE, STRANGERS
from giveaway.player import QUESTIONS, prompt, read
from giveaway.poker import equity

a = argparse.ArgumentParser()
a.add_argument("--count", type=int, default=3000), a.add_argument("--out", default="data/talk.jsonl")
a.add_argument("--seed", type=int, default=1), a.add_argument("--batch", type=int, default=16)
a.add_argument("--strangers", action="store_true"), a.add_argument("--no-hint", action="store_true")
a = a.parse_args()

rng, out, people = random.Random(a.seed), Path(a.out), STRANGERS if a.strangers else PEOPLE
out.parent.mkdir(exist_ok=True)
mind, start, bad, done = Mind(), time.time(), 0, 0
with out.open("w", encoding="utf8") as f:
    while done < a.count:
        rows, chats = [], []
        for _ in range(a.batch):
            hand = moment(rng)
            me, name = hand.to_act, rng.choice(list(people))
            chance = equity(hand.hole[me], hand.board, 1, 400, rng)
            names = [name if i == me else "Sam" for i in range(hand.n)]
            asked = rng.choice(QUESTIONS)
            chat = prompt(hand, me, names, people[name], asked, None if a.no_hint else chance, rng.choice(("bold", "quiet")), rng.choice(MOODS[name]))
            chats.append(chat)
            rows.append(dict(name=name, asked=asked, hole=hand.hole[me], board=hand.board, chance=round(chance, 3), street=hand.street, pot=hand.pot, legal=hand.legal(), chat=chat))
        for row, legal, reply in zip(rows, [r["legal"] for r in rows], mind.reply(chats, seed=rng.randrange(2**31))):
            move, said = read(reply, legal)
            if not move or not said:
                bad += 1
                continue
            f.write(json.dumps(dict(id=done, **row, reply=reply, move=move, said=said)) + "\n")
            done += 1
        f.flush()
        if done // a.batch % 10 < 1:
            print(f"{done} kept, {bad} unusable, {(time.time() - start) / max(done, 1):.2f} s each", flush=True)
print(f"finished: {done} kept, {bad} unusable, {time.time() - start:.0f} s", flush=True)
