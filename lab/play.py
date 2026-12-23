"""Records what the AI says in real matches, decided the same way as in the game (four ideas, one picked).

The exam, never used for training, and the source of the "ten bluffs" mode: python -m lab.play --count 700 --seed 77 --out data/play.jsonl
Other matches to learn from, with every idea: python -m lab.play --count 1200 --seed 101 --every-idea --out data/matches.jsonl
"""
import argparse, json, random, time

from giveaway.brain import decide
from giveaway.deal import simple_move
from giveaway.mind import Mind
from giveaway.people import PEOPLE
from giveaway.player import chips
from giveaway.poker import Hand

a = argparse.ArgumentParser()
a.add_argument("--count", type=int, default=900), a.add_argument("--out", default="data/play.jsonl"), a.add_argument("--seed", type=int, default=77), a.add_argument("--tables", type=int, default=3)
a.add_argument("--every-idea", action="store_true", help="keep all ideas the AI had, not only the one it went with; for training")
a = a.parse_args()
rng, mind, start, done, folds = random.Random(a.seed), Mind(), time.time(), 0, 0
shown = 0


class Table:
    """One endless match against a simple rival. Stacks start again when somebody is broke."""

    def __init__(self):
        self.name, self.heard, self.button, self.stacks = rng.choice(list(PEOPLE)), [], rng.randrange(2), [1000, 1000]
        self.deal()

    def deal(self):
        self.hand = Hand(self.stacks, self.button, rng.choice(((5, 10), (10, 20))), rng)

    def wait(self):
        """Plays on until the AI has to decide."""
        while self.hand.done or self.hand.to_act == 0:
            if self.hand.done:
                self.stacks, self.button = list(self.hand.stacks), 1 - self.button
                if min(self.stacks) < 200:
                    self.__init__()
                else:
                    self.deal()
            else:
                self.hand.act(*simple_move(self.hand, rng))


tables = [Table() for _ in range(a.tables)]
with open(a.out, "w", encoding="utf8") as f:
    while done < a.count:
        for t in tables:
            t.wait()
        turns = decide(mind, [(t.hand, 1, ["Sam", t.name], PEOPLE[t.name], None, t.heard) for t in tables], rng)
        for t, turn in zip(tables, turns):
            h = t.hand
            move, to = chips(h, turn.option)
            for option, said, reply, chat in (turn.ideas if a.every_idea else [(turn.option, turn.said, turn.reply, turn.chat)]):
                if said and option != "fold" and done < a.count:
                    f.write(json.dumps(dict(id=done, name=t.name, asked=turn.asked, hole=h.hole[1], board=list(h.board), chance=round(turn.chance, 3), street=h.street, pot=h.pot, legal=h.legal(), log=list(h.log), to=chips(h, option)[1],
                                            ideas=[i[0] for i in turn.ideas], chat=chat, reply=reply, move=option, said=said)) + "\n")
                    done += 1
            if turn.said and move != "fold":
                t.heard.append(turn.said)
            folds += move == "fold"
            h.act(move, to)
        f.flush()
        if done // 60 > shown:
            shown = done // 60
            print(f"{done} kept, {folds} folds, {time.time() - start:.0f} s", flush=True)
print(f"finished: {done} kept, {folds} folds, {time.time() - start:.0f} s")
