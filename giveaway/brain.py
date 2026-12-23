"""How an AI player decides: the language model has several ideas, poker sense picks one of them.

Every idea is a move together with a sentence, both made up by the language model. Poker sense never writes or changes
anything, it only chooses. That keeps the bluffs the model's own, but stops it from bluffing every single weak hand.
Asked freely, the model thinks of a raise nearly every time, so half of the ideas are asked for without one.
"""
import math
from dataclasses import dataclass, field

from .people import NERVE
from .player import QUESTIONS, chips, prompt, read
from .poker import equity

FOLDS = {0.5: 0.30, 1.0: 0.42, 2.0: 0.52}  # how often a rival is expected to give up, by bet size in pots
RESPECT, STUBBORN = 0.12, 0.7  # what each raise of the rival takes off the winning chance, and off the hope that a raise scares them


@dataclass
class Turn:
    """One decision: what the player saw, every idea it had, and the one it went with."""
    asked: str
    chance: float
    ideas: list = field(default_factory=list)  # (option, sentence, whole reply, what it was asked)
    option: str = ""
    said: str = ""
    reply: str = ""
    chat: list = field(default_factory=list)


def worth(hand, seat, option, chance):
    """Rough value of an option in chips, from the winning chance against a random hand."""
    may, pot = hand.legal(), hand.pot
    if option == "fold":
        return 0.0
    # A rival who keeps raising does not hold a random hand, and does not let go of it easily.
    pushes = sum(e["seat"] != seat and e["move"] == "raise" for e in hand.log)
    chance = max(0.02, chance - RESPECT * pushes)
    if option == "check":
        return chance * pot
    if option == "call":
        return chance * (pot + may["call"]) - may["call"]
    to = chips(hand, option)[1]
    cost, more = to - hand.bets[seat], to - hand.high
    size = more / max(1, pot + may["call"])
    give_up = next((p for s, p in FOLDS.items() if size <= s * 1.3), 0.56) * STUBBORN ** pushes
    called = max(0.02, chance - 0.13)  # whoever calls a raise holds something
    return give_up * pot + (1 - give_up) * (called * (pot + cost + more) - cost)


def choose(hand, seat, ideas, chance, rng, nerve=0.18):
    """Picks one idea. Better ones are likelier, but never certain, so nobody can read the player from its bets."""
    values = [worth(hand, seat, option, chance) for option, *_ in ideas]
    best, heat = max(values), nerve * (hand.pot + hand.legal()["call"]) + 1e-9
    return rng.choices(ideas, [math.exp((v - best) / heat) for v in values])[0]


def alike(a, b):
    """Whether two sentences are nearly the same line."""
    a, b = ({w.strip(".,!?\"'").lower() for w in s.replace("’", "'").split()} for s in (a, b))
    return len(a & b) > 0.6 * min(len(a), len(b))


def decide(mind, spots, rng, ideas=4, trials=400):
    """Decisions for many tables at once.

    A spot is (hand, seat, names, style, question or None, what this player already said tonight). Old lines are only
    used again when there is nothing else to say."""
    turns, asks = [], []
    for hand, seat, names, style, asked, before in spots:
        chance, asked = equity(hand.hole[seat], hand.board, 1, trials, rng), asked or rng.choice(QUESTIONS)
        turns.append(Turn(asked, chance))
        asks.append([prompt(hand, seat, names, style, asked, chance, before[-5:], quiet) for quiet in (False, True)])
    for _ in range(3):
        waiting = [i for i, t in enumerate(turns) if not t.ideas]
        if not waiting:
            break
        many = [(i, asks[i][n % 2]) for i in waiting for n in range(ideas)]
        for (i, chat), reply in zip(many, mind.reply([chat for _, chat in many], seed=rng.randrange(2**31))):
            option, said = read(reply, spots[i][0].legal())
            if option and said:
                turns[i].ideas.append((option, said, reply, chat))
    for t, (hand, seat, names, _, _, before) in zip(turns, spots):
        if t.ideas:
            fresh = [i for i in t.ideas if not any(alike(i[1], b) for b in before)] or [i for i in t.ideas if i[1] not in before]
            t.option, t.said, t.reply, t.chat = choose(hand, seat, fresh or t.ideas, t.chance, rng, NERVE.get(names[seat], 0.18))
        else:
            t.option = "check" if hand.legal()["check"] else "fold"  # it lost its tongue
    return turns
