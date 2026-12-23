import json, random
import numpy as np
import pytest
from giveaway.game import Game, WrongMoment

class FakeMind:
    """Stands in for the AI, so the match can be tested in a second and without a graphics card."""
    def __init__(self, seed=0): self.r = random.Random(seed)
    def reply(self, chats, seed=None):
        moves = [c[1]["content"].split("MOVE: ")[1].split("\n")[0].split(" | ") for c in chats]
        return [self.r.choice([f'MOVE: {self.r.choice(m)}\nSAY: "I have a strong hand, Sam. {self.r.randrange(3)}"'] * 9 + ["nonsense"]) for m in moves]
    def trace(self, chat, reply, mark, layer): words = reply[mark[0]:mark[1]].split(" "); return words, np.ones((len(words), 4)) * self.r.uniform(-1, 1)
    def choose(self, chats, words): p = [0.02] * len(words); p[self.r.randrange(len(words))] = 0.95; return np.array([p] * len(chats))
class FakeDetector:
    layer = 3
    def score(self, s, claim): return s.mean(1)
    def hand(self, s): return s.mean(1)
    def chance(self, s): return 1 / (1 + np.exp(-np.asarray(s)))

def match(seed, machine=True): return Game(FakeMind(seed), FakeDetector(), "Duke", machine, random.Random(seed))

def test_many_matches_run_to_the_end_without_losing_chips():
    ended = 0
    for seed in range(60):
        g, r = match(seed), random.Random(seed)
        for _ in range(3000):
            v = g.view(); json.dumps(v); assert sum(v["stacks"]) + (0 if v["phase"] in ("over", "end") else v["pot"]) == 2000
            if v["phase"] == "end": ended += 1; break
            if v["phase"] == "over": g.deal()
            elif v["phase"] == "ai": g.ai_turn()
            elif v["phase"] == "read": g.guess(r.random() < .5)
            else:
                may = v["may"]; k = r.choice(["fold", "check" if may["check"] else "call", "check" if may["check"] else "call"] + ["raise"] * may["raise"]); g.act(k, r.randint(may["min"], may["max"]) if k == "raise" else 0)
        s = g.score(); assert max(s["you"], s["machine"], s["listener"]) <= s["counted"]
    assert ended > 50

def test_nothing_secret_leaves_before_the_hand_is_over():
    seen = 0
    for seed in range(40):
        g = match(seed)
        for _ in range(40):
            v = g.view(); text = json.dumps(v)
            if v["phase"] in ("over", "end"): assert v["theirs"] == g.hand.hole[1]; break
            assert not any(f'"{k}"' in text for k in ("theirs", "chance", "paper", "truth", "claim", "machine_says", "listener_says", "won"))
            assert not any(c in v["board"] + v["yours"] for c in g.hand.hole[1]); seen += 1
            if v["phase"] == "ai": g.ai_turn()
            elif v["phase"] == "read": g.guess(True)
            else: g.act("check" if v["may"]["check"] else "call")
    assert seen > 100

def test_the_machine_stays_quiet_when_it_is_off():
    for seed in range(30):
        g = match(seed, machine=False)
        while g.phase not in ("over", "end"):
            if g.phase == "ai": g.ai_turn()
            elif g.phase == "read": assert g.guess(False) is None
            else: g.act("check" if g.hand.legal()["check"] else "call")
        assert "paper" not in json.dumps(g.view())

def test_wrong_moment_and_unknown_player():
    g = match(1)
    with pytest.raises(WrongMoment): g.deal()
    with pytest.raises(WrongMoment): g.guess(True)
    with pytest.raises(ValueError): Game(FakeMind(), FakeDetector(), "Nobody")
