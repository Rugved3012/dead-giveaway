"""Does the AI play decent poker? Lets it play many separate hands against simple rivals, each deal twice with seats swapped.

Run: python -m lab.league --hands 200 --ideas 4
"""
import argparse, random, statistics

from giveaway.brain import decide
from giveaway.deal import simple_move
from giveaway.mind import Mind
from giveaway.people import PEOPLE
from giveaway.player import chips
from giveaway.poker import DECK, Hand, equity


def caller(hand, rng):
    return ("check" if hand.legal()["check"] else "call"), 0


def careful(hand, rng):
    """Bets good hands, folds bad ones, never bluffs."""
    may, e = hand.legal(), equity(hand.hole[hand.to_act], hand.board, 1, 80, rng)
    if may["raise"] and e > 0.68:
        return "raise", max(may["min"], min(may["max"], hand.high + round((hand.pot + may["call"]) * 0.7)))
    return ("check", 0) if may["check"] else ("call", 0) if e > 0.5 else ("fold", 0)


a = argparse.ArgumentParser()
a.add_argument("--hands", type=int, default=200), a.add_argument("--ideas", type=int, default=4), a.add_argument("--tables", type=int, default=5)
a.add_argument("--seed", type=int, default=11)
a = a.parse_args()
mind = Mind()
for title, rival in (("always calls", caller), ("careful, never bluffs", careful), ("loose, bluffs now and then", simple_move)):
    rng, won, moves = random.Random(a.seed), [], {}
    decks = [random.Random(a.seed * 1000 + i // 2).sample(DECK, 52) for i in range(a.hands)]
    todo, live = list(range(a.hands)), []
    while todo or live:
        while todo and len(live) < a.tables:
            i = todo.pop(0)
            live.append((Hand([1000, 1000], 0, (5, 10), rng, decks[i]), i % 2, rng.choice(list(PEOPLE))))
        for hand, me, _ in live:
            while not hand.done and hand.to_act != me:
                hand.act(*rival(hand, rng))
        for hand, me, _ in [t for t in live if t[0].done]:
            won.append((hand.stacks[me] - 1000) / 10)
        live = [t for t in live if not t[0].done]
        if live:
            spots = [(h, me, [n if k == me else "Sam" for k in range(2)], PEOPLE[n], None, ()) for h, me, n in live]
            for (hand, me, _), turn in zip(live, decide(mind, spots, rng, a.ideas, 200)):
                moves[turn.option] = moves.get(turn.option, 0) + 1
                hand.act(*chips(hand, turn.option))
    pairs = won  # finishing order differs from deal order, so the error below is a little cautious
    print(f"against one who {title}: {statistics.mean(won):+.2f} big blinds a hand (give or take {1.96 * statistics.stdev(pairs) / len(pairs) ** .5:.2f}), {a.hands} hands, {moves}", flush=True)
