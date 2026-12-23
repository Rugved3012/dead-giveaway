"""No-limit Texas Hold'em for 2 to 6 players: cards, hand ranks, betting rules, side pots.

Knows nothing about AI. A `Hand` is one deal from the blinds to the payout.
"""
import random
from collections import Counter

RANKS, SUITS, STREETS = "23456789TJQKA", "shdc", ("preflop", "flop", "turn", "river")
DECK = [r + s for r in RANKS for s in SUITS]
VALUE = {r: i for i, r in enumerate(RANKS, 2)}
NAMES = ("high card", "a pair", "two pair", "three of a kind", "a straight", "a flush", "a full house", "four of a kind", "a straight flush")


def _straight(values):
    """Highest card of a straight in these values, or 0. An ace also counts as one."""
    have = set(values)
    if 14 in have:
        have.add(1)
    for top in range(14, 4, -1):
        if all(top - i in have for i in range(5)):
            return top
    return 0


def rank(cards):
    """Best five-card hand among 5 to 7 cards, as a tuple: a bigger tuple wins, equal tuples split."""
    values = sorted((VALUE[c[0]] for c in cards), reverse=True)
    suit, n = Counter(c[1] for c in cards).most_common(1)[0]
    flush = [v for v in sorted((VALUE[c[0]] for c in cards if c[1] == suit), reverse=True)] if n >= 5 else None
    if flush and (top := _straight(flush)):
        return (8, top)
    groups = sorted(Counter(values).items(), key=lambda g: (-g[1], -g[0]))
    (a, many), rest = groups[0], groups[1:]
    kick = lambda used, k: tuple(v for v in values if v not in used)[:k]
    if many == 4:
        return (7, a) + kick({a}, 1)
    if many == 3 and rest and rest[0][1] >= 2:
        return (6, a, max(v for v, c in rest if c >= 2))
    if flush:
        return (5,) + tuple(flush[:5])
    if top := _straight(values):
        return (4, top)
    if many == 3:
        return (3, a) + kick({a}, 2)
    if many == 2 and rest and rest[0][1] == 2:
        return (2, a, rest[0][0]) + kick({a, rest[0][0]}, 1)
    if many == 2:
        return (1, a) + kick({a}, 3)
    return (0,) + tuple(values[:5])


def equity(hole, board, opponents=1, trials=400, rng=random):
    """Share of the pot these two cards win against random hands: 0 hopeless, 1 unbeatable."""
    seen = set(hole) | set(board)
    deck, need, total = [c for c in DECK if c not in seen], 5 - len(board), 0.0
    for _ in range(trials):
        draw = rng.sample(deck, need + 2 * opponents)
        table = list(board) + draw[:need]
        mine = rank(list(hole) + table)
        others = [rank(draw[need + 2 * i:need + 2 * i + 2] + table) for i in range(opponents)]
        best = max(others)
        if mine > best:
            total += 1
        elif mine == best:
            total += 1 / (1 + others.count(best))
    return total / trials


class Hand:
    """One deal. Read `to_act` and `legal()`, call `act()` until `done`, then read `won` and `shown`."""

    def __init__(self, stacks, button=0, blinds=(1, 2), rng=None, deck=None):
        if not 2 <= len(stacks) <= 6 or min(stacks) <= 0:
            raise ValueError("a hand needs 2 to 6 players with chips")
        self.n, self.button, self.big = len(stacks), button, blinds[1]
        self.start, self.stacks = list(stacks), list(stacks)
        self.deck = list(deck) if deck else (rng or random).sample(DECK, len(DECK))
        self.bets, self.paid = [0] * self.n, [0] * self.n
        self.folded, self.board, self.street, self.log = [False] * self.n, [], 0, []
        self.done, self.won, self.shown = False, [0] * self.n, []
        first = button if self.n == 2 else (button + 1) % self.n
        order = [(first + i) % self.n for i in range(self.n)]
        self.hole = [None] * self.n
        for i in order:
            self.hole[i] = [self.deck.pop(), self.deck.pop()]
        self._pay(order[0], blinds[0]), self._pay(order[1], blinds[1])
        self.high, self.step = blinds[1], blinds[1]
        self.waiting, self.closed = self._live_from(order[1] + 1), set()
        self._settle()

    # What a player may do
    @property
    def to_act(self):
        return None if self.done else self.waiting[0]

    @property
    def pot(self):
        return sum(self.paid)

    def legal(self):
        i = self.to_act
        owe, most = self.high - self.bets[i], self.bets[i] + self.stacks[i]
        rivals = [j for j in range(self.n) if j != i and not self.folded[j] and self.stacks[j] > 0]
        can = most > self.high and i not in self.closed and bool(rivals)
        return {"check": owe == 0, "call": min(owe, self.stacks[i]), "raise": can, "min": min(self.high + self.step, most) if can else 0, "max": most if can else 0}

    def act(self, move, to=0):
        i, may = self.to_act, self.legal()
        if move == "fold":
            self.folded[i] = True
        elif move == "check" and may["check"]:
            pass
        elif move == "call" and not may["check"]:
            self._pay(i, may["call"])
        elif move == "raise" and may["raise"] and may["min"] <= to <= may["max"]:
            size, full = to - self.high, to - self.high >= self.step
            others = [j for j in self._live_from(i + 1) if j != i]
            # An all-in smaller than a full raise does not let players who already acted raise again.
            self.closed = set() if full else self.closed | {j for j in others if j not in self.waiting}
            self._pay(i, to - self.bets[i])
            self.high, self.step, self.waiting = to, max(size, self.step), [i] + others
        else:
            raise ValueError(f"not allowed here: {move} {to}, {may}")
        self.log.append({"street": STREETS[self.street], "seat": i, "move": move, "to": self.bets[i], "pot": self.pot, "all_in": self.stacks[i] == 0 and move != "fold"})
        self.waiting.pop(0)
        self._settle()

    # Inside
    def _live_from(self, i):
        return [(i + k) % self.n for k in range(self.n) if not self.folded[(i + k) % self.n] and self.stacks[(i + k) % self.n] > 0]

    def _pay(self, i, amount):
        amount = min(amount, self.stacks[i])
        self.stacks[i] -= amount
        self.bets[i] += amount
        self.paid[i] += amount

    def _settle(self):
        while not self.done:
            left = [i for i in range(self.n) if not self.folded[i]]
            if len(left) == 1:
                return self._finish(left)
            # A lone player with chips has nobody to bet against once the last bet is matched.
            with_chips = [i for i in left if self.stacks[i] > 0]
            if self.waiting and not (len(with_chips) == 1 and self.waiting == with_chips and self.bets[with_chips[0]] >= max(self.bets)):
                return
            if self.street == 3:
                return self._finish(left)
            self.street += 1
            self.board += [self.deck.pop() for _ in range(3 if self.street == 1 else 1)]
            self.bets, self.high, self.step, self.closed = [0] * self.n, 0, self.big, set()
            self.waiting = self._live_from(self.button + 1) if len(with_chips) > 1 else []

    def _finish(self, left):
        self.done, self.waiting = True, []
        contested = len(left) > 1
        ranks = {i: rank(self.hole[i] + self.board) for i in left} if contested else {left[0]: ()}
        self.shown = left if contested else []
        level = 0
        for cap in sorted(set(self.paid)):
            if cap == 0:
                continue
            pot = sum(min(p, cap) - min(p, level) for p in self.paid)
            able = [i for i in left if self.paid[i] >= cap] or left
            best = max(ranks[i] for i in able)
            winners = sorted((i for i in able if ranks[i] == best), key=lambda i: (i - self.button - 1) % self.n)
            for k, i in enumerate(winners):
                self.won[i] += pot // len(winners) + (k < pot % len(winners))
            level = cap
        self.stacks = [s + w for s, w in zip(self.stacks, self.won)]
