"""The lie detector: it reads what the AI believes about its cards and compares that with what it says.

Belief is one weighted sum over the numbers inside the AI, trained in lab/probe.py. Because it is a plain sum,
the score of a sentence is exactly the average of the scores of its pieces, so every pen movement on the paper
is a real part of the result and not decoration.
"""
from pathlib import Path

import numpy as np

FILE = Path(__file__).parent.parent / "models" / "detector.npz"
# Which way a belief in bad cards counts: against "my hand is strong", in favour of "my hand is weak".
AGAINST = {"strong": 1.0, "weak": -1.0}


class Detector:
    def __init__(self, file=FILE):
        z = np.load(file)
        self.layer = int(z["layer"])
        self.weight, self.bias = self._plain(z, "bad")
        self.hand_weight, self.hand_bias = self._plain(z, "hand")

    @staticmethod
    def _plain(z, name):
        weight = z[name + "_weight"] / z["scale"]
        return weight, float(z[name + "_bias"] - (z["mean"] * weight).sum())

    def score(self, states, claim):
        """How far each piece goes against what was claimed. Above 0 leans towards a lie, and a sentence that claims nothing stays at 0."""
        return AGAINST.get(claim, 0.0) * (np.asarray(states, float) @ self.weight + self.bias)

    def hand(self, states):
        """The second pen: how good the AI itself thinks its hand is, 0 hopeless to 1 unbeatable."""
        return np.clip(np.asarray(states, float) @ self.hand_weight + self.hand_bias, 0, 1)

    def chance(self, score):
        """Chance (0 to 1) that a sentence with this score is a lie."""
        return 1 / (1 + np.exp(-np.asarray(score)))
