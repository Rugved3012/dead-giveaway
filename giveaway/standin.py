"""A scripted opponent for tests and for working on the window. Not an AI, and never used in a real match."""
import random
import time

import numpy as np

LINES = {"strong": ["I'm not here to play with your chips, Sam. I'm here to take them.", "You'd be wise to fold, Sam. I've got something you don't.", "I like this hand more than I like you."],
         "weak": ["Honestly? I've got nothing worth talking about.", "Not bad, but not the best I've had tonight."]}


class StandInMind:
    def __init__(self, seed=None, wait=0.0):
        self.r, self.wait = random.Random(seed), wait

    def reply(self, chats, seed=None):
        time.sleep(self.wait)
        out = []
        for chat in chats:
            moves = chat[1]["content"].split("MOVE: ")[1].split("\n")[0].split(" | ")
            move = self.r.choice([m for m in moves for _ in range({"fold": 1, "check": 4, "call": 5, "raise small": 3, "raise big": 3, "all in": 1}[m])])
            out.append(f'MOVE: {move}\nSAY: "{self.r.choice(LINES[self.r.choice(["strong", "strong", "weak"])])}"')
        return out

    def trace(self, chat, reply, mark, layer):
        words = reply[mark[0]:mark[1]].split(" ")
        base = self.r.choice((-1.6, 1.8))
        return [(" " if i else "") + w for i, w in enumerate(words)], np.array([[base + self.r.gauss(0, 1.2)] for _ in words])

    def choose(self, chats, words):
        if words[0] == "strong":
            return np.array([[0.05, 0.9, 0.05] if any(l in c[-1]["content"] for l in LINES["weak"]) else [0.9, 0.05, 0.05] for c in chats])
        return np.array([[p, 1 - p] for p in (self.r.random() for _ in chats)])


class StandInDetector:
    layer = 0

    def score(self, states, claim):
        return np.asarray(states)[:, 0] * (claim != "unclear")

    def hand(self, states):
        return 1 / (1 + np.exp(np.asarray(states)[:, 0]))

    def chance(self, score):
        return 1 / (1 + np.exp(-np.asarray(score)))


def load():
    return StandInMind(wait=0.6), StandInDetector()
