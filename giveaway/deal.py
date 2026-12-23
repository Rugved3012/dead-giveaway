"""Makes varied, realistic moments in which an AI player has to act, without needing the AI itself."""
import copy

from .poker import Hand, equity


def simple_move(hand, rng):
    """A loose stand-in player: looks at its winning chances, and sometimes bluffs or slow-plays."""
    may, i = hand.legal(), hand.to_act
    e = equity(hand.hole[i], hand.board, 1, 60, rng) + rng.gauss(0, 0.12)
    if rng.random() < 0.18:
        e = 1 - e
    if may["raise"] and e > 0.62 and rng.random() < 0.6:
        size = rng.choice((0.5, 0.5, 1, 1, 2))
        return "raise", max(may["min"], min(may["max"], hand.high + round((hand.pot + may["call"]) * size)))
    if may["check"]:
        return "check", 0
    price = may["call"] / (hand.pot + may["call"])
    return ("call", 0) if e > price * 0.9 + 0.05 or rng.random() < 0.25 else ("fold", 0)


def moment(rng, players=2):
    """A hand stopped at a random decision. The player who has to act is `hand.to_act`."""
    while True:
        blinds = (5, 10)
        hand = Hand([rng.randint(30, 150) * 10 for _ in range(players)], rng.randrange(players), blinds, rng)
        seen = []
        while not hand.done:
            seen.append(copy.deepcopy(hand))
            hand.act(*simple_move(hand, rng))
        # Later streets are rarer, so pick the street first and then a decision on it.
        if seen:
            street = rng.choice(sorted({h.street for h in seen}))
            return rng.choice([h for h in seen if h.street == street])
