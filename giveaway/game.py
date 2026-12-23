"""A match between you (seat 0) and one AI (seat 1), with your reads and the three scores.

Phases: "you" bet, "ai" has to act, "read" is your guess about what it just said, "over" between hands, "end" of the match.
"""
import random

from . import listener
from .brain import decide
from .people import PEOPLE
from .player import chips
from .poker import Hand, NAMES, STREETS, rank
from .truth import claims, verdict

STACK, BLINDS = 1000, ((5, 10), (10, 20), (20, 40), (40, 80))
HANDS_PER_LEVEL = 8


class WrongMoment(Exception):
    """Asked for something that does not fit the phase the match is in."""


class Game:
    def __init__(self, mind, detector, opponent="Vera", machine=True, rng=None):
        if opponent not in PEOPLE:
            raise ValueError(f"nobody called {opponent} plays here")
        self.mind, self.detector, self.name, self.machine = mind, detector, opponent, machine
        self.rng, self.stacks, self.count, self.button = rng or random.Random(), [STACK, STACK], 0, 1
        self.reads, self.pending, self.unmarked, self.phase = [], None, None, "over"
        self.deal()

    def deal(self):
        self._must("over")
        self.count, self.button = self.count + 1, 1 - self.button
        self.blinds = BLINDS[min((self.count - 1) // HANDS_PER_LEVEL, len(BLINDS) - 1)]
        self.hand = Hand(self.stacks, self.button, self.blinds, self.rng)
        self._next()

    def act(self, move, to=0):
        self._must("you")
        self.hand.act(move, to)
        self._next()

    def ai_turn(self, asked=None):
        """The AI looks at its cards, chooses a move and answers your question."""
        self._must("ai")
        hand = self.hand
        t = decide(self.mind, [(hand, 1, ["Sam", self.name], PEOPLE[self.name], asked, [r["said"] for r in self.reads])], self.rng)[0]
        move, to = chips(hand, t.option)
        pays = hand.legal()["call"] if move == "call" else to - hand.bets[1] if move == "raise" else 0
        self.pending = dict(move=move, to=to, pays=pays, asked=t.asked, said=t.said, all_in=pays >= hand.stacks[1] > 0)
        self.unmarked = t if t.said else None
        self.phase = "read" if t.said and move != "fold" else "ai"
        if self.phase == "ai":
            self._apply()

    def guess(self, bluffing):
        """Your read of the last sentence. Only now does the machine show its paper."""
        self._must("read")
        self.mark()
        self.reads[-1]["you"] = bool(bluffing)
        self._apply()
        return self.reads[-1]["paper"] if self.machine else None

    # Inside
    def _must(self, phase):
        if self.phase != phase:
            raise WrongMoment(f"the match is waiting for '{self.phase}', not '{phase}'")

    def mark(self):
        """Lets the machine and the listener work on the last sentence, if they have not yet. Slow, so the server does it while you think."""
        if not self.unmarked:
            return
        t = self.unmarked
        chat, reply, said, option, asked, chance = t.chat, t.reply, t.said, t.option, t.asked, t.chance
        a = reply.index(said)
        pieces, states = self.mind.trace(chat, reply, (a, a + len(said)), self.detector.layer)
        claim = claims(self.mind, [(asked, said)])[0][0]
        marks, hands = self.detector.score(states, claim), self.detector.hand(states)
        lie = float(self.detector.chance(marks.mean()))
        heard = self.mind.choose([listener.question(self.name, self.hand.board, self.hand.pot, option, asked, said, self.hand.log)], listener.WORDS)[0]
        self.reads.append(dict(
            hand=self.count, street=STREETS[self.hand.street], said=said, asked=asked, move=option, chance=round(chance, 3), claim=claim,
            truth=verdict(claim, chance), you=None, listener=bool(heard[0] > 0.5), machine=lie > 0.5,
            paper=dict(words=[[p, round(float(m), 3), round(float(h), 3)] for p, m, h in zip(pieces, marks, hands)], chance=None if claim == "unclear" else round(lie, 3))))
        self.unmarked = None

    def _apply(self):
        self.mark()
        move, self.pending = self.pending, None
        self.hand.act(move["move"], move["to"])
        self.last = move
        self._next()

    def _next(self):
        if not self.hand.done:
            self.phase = "you" if self.hand.to_act == 0 else "ai"
            return
        self.stacks = list(self.hand.stacks)
        self.phase = "over" if min(self.stacks) > 0 else "end"

    # What the screen may know
    def score(self):
        """Right answers of all three, counting only sentences from finished hands that are clearly true or false."""
        done = [r for r in self.reads if r["truth"] and r["you"] is not None and (r["hand"] < self.count or self.phase in ("over", "end"))]
        right = lambda who: sum(r[who] == (r["truth"] == "lie") for r in done)
        return dict(counted=len(done), you=right("you"), machine=right("machine"), listener=right("listener"))

    def view(self):
        h, over, p = self.hand, self.phase in ("over", "end"), self.pending
        bets, stacks = list(h.bets), list(h.stacks)
        if p:
            bets[1], stacks[1] = bets[1] + p["pays"], stacks[1] - p["pays"]
        out = dict(phase=self.phase, hand=self.count, name=self.name, machine=self.machine, button=self.button, blinds=self.blinds, street=STREETS[h.street],
                   board=h.board, bets=bets, stacks=stacks, pot=h.pot + (p["pays"] if p else 0), yours=h.hole[0], folded=h.folded, log=h.log, score=self.score())
        out["you_have"] = NAMES[rank(h.hole[0] + h.board)[0]] if h.board else None
        if self.phase == "you":
            out["may"] = h.legal()
        if p:
            out["said"] = {k: p[k] for k in ("move", "to", "all_in", "asked", "said")}
        elif self.reads and self.reads[-1]["hand"] == self.count:
            out["said"] = {k: self.reads[-1][k] for k in ("asked", "said")}
        if over:
            out |= dict(theirs=h.hole[1], they_have=NAMES[rank(h.hole[1] + h.board)[0]] if h.board else None, won=h.won, showdown=bool(h.shown),
                        reads=[{k: v for k, v in r.items() if k != "paper" or self.machine} for r in self.reads if r["hand"] == self.count])
        return out
