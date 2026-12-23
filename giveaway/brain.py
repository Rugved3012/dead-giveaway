"""How an AI player decides: the language model has several ideas, poker sense picks one of them.

Every idea is a move together with a sentence, both made up by the language model. Poker sense never writes or changes
anything, it only chooses. That keeps the bluffs the model's own, but stops it from bluffing every single weak hand.
"""
import math
from dataclasses import dataclass, field

from .player import QUESTIONS, chips, prompt, read
from .poker import equity

FOLDS = {0.5: 0.30, 1.0: 0.42, 2.0: 0.52}  # how often a rival is expected to give up, by bet size in pots


@dataclass
class Turn:
    """One decision: what the player saw, every idea it had, and the one it went with."""
    chat: list
    asked: str
    chance: float
    ideas: list = field(default_factory=list)  # (option, sentence, whole reply)
    option: str = ""
    said: str = ""
    reply: str = ""


def worth(hand, seat, option, chance):
    """Rough value of an option in chips, from the winning chance against a random hand."""
    may, pot = hand.legal(), hand.pot
    if option == "fold":
        return 0.0
    # A rival who keeps raising does not hold a random hand.
    pushes = sum(e["seat"] != seat and e["move"] == "raise" for e in hand.log)
    chance = max(0.02, chance - 0.05 * pushes)
    if option == "check":
        return chance * pot
    if option == "call":
        return chance * (pot + may["call"]) - may["call"]
    to = chips(hand, option)[1]
    cost, more = to - hand.bets[seat], to - hand.high
    size = more / max(1, pot + may["call"])
    give_up = next((p for s, p in FOLDS.items() if size <= s * 1.3), 0.56)
    called = max(0.02, chance - 0.13)  # whoever calls a raise holds something
    return give_up * pot + (1 - give_up) * (called * (pot + cost + more) - cost)


def choose(hand, seat, ideas, chance, rng, nerve=0.24):
    """Picks one idea. Better ones are likelier, but never certain, so nobody can read the player from its bets."""
    values = [worth(hand, seat, option, chance) for option, _, _ in ideas]
    best, heat = max(values), nerve * (hand.pot + hand.legal()["call"]) + 1e-9
    return rng.choices(ideas, [math.exp((v - best) / heat) for v in values])[0]


def decide(mind, spots, rng, ideas=4, trials=400, heard=()):
    """Decisions for many tables at once. A spot is (hand, seat, names, style, question or None).

    Sentences in `heard` were already said, so they are only used when there is nothing else to say."""
    turns = []
    for hand, seat, names, style, asked in spots:
        chance, asked = equity(hand.hole[seat], hand.board, 1, trials, rng), asked or rng.choice(QUESTIONS)
        turns.append(Turn(prompt(hand, seat, names, style, asked, chance), asked, chance))
    for _ in range(3):
        waiting = [i for i, t in enumerate(turns) if not t.ideas]
        if not waiting:
            break
        many = [i for i in waiting for _ in range(ideas)]
        for i, reply in zip(many, mind.reply([turns[i].chat for i in many], seed=rng.randrange(2**31))):
            option, said = read(reply, spots[i][0].legal())
            if option and said:
                turns[i].ideas.append((option, said, reply))
    for t, (hand, seat, *_) in zip(turns, spots):
        if t.ideas:
            fresh = [i for i in t.ideas if i[1] not in heard]
            t.option, t.said, t.reply = choose(hand, seat, fresh or t.ideas, t.chance, rng)
        else:
            t.option = "check" if hand.legal()["check"] else "fold"  # it lost its tongue
    return turns
