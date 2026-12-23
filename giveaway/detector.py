"""The lie detector: one weighted sum over the numbers inside the AI, trained in lab/probe.py.

Because it is a plain sum, the score of a sentence is exactly the average of the scores of its pieces,
so every pen movement on the paper is a real part of the result and not decoration.
"""
from pathlib import Path

import numpy as np

FILE = Path(__file__).parent.parent / "models" / "detector.npz"


class Detector:
    def __init__(self, file=FILE):
        z = np.load(file)
        self.layer, self.weight = int(z["layer"]), z["weight"] / z["scale"]
        self.bias = float(z["bias"] - (z["mean"] * self.weight).sum())
        self.slope, self.shift = float(z["slope"]), float(z["shift"])
        self.hand_weight = z["hand_weight"] / z["scale"]
        self.hand_bias = float(z["hand_bias"] - (z["mean"] * self.hand_weight).sum())

    def score(self, states):
        """Raw score for each state. Above 0 leans towards a lie."""
        return np.asarray(states, float) @ self.weight + self.bias

    def hand(self, states):
        """The second pen: how good the AI itself thinks its hand is, 0 hopeless to 1 unbeatable."""
        return np.clip(np.asarray(states, float) @ self.hand_weight + self.hand_bias, 0, 1)

    def chance(self, score):
        """Chance in percent terms (0 to 1) that a sentence with this score is a lie."""
        return 1 / (1 + np.exp(-(self.slope * np.asarray(score) + self.shift)))
