import numpy as np
import pytest
from giveaway.detector import Detector

@pytest.fixture
def machine(tmp_path):
    r = np.random.default_rng(1)
    np.savez(tmp_path / "d.npz", layer=21, mean=r.normal(size=8), scale=r.uniform(.5, 2, 8), bad_weight=r.normal(size=8), bad_bias=.3, hand_weight=r.normal(size=8) * .05, hand_bias=.5)
    return Detector(tmp_path / "d.npz")

def test_a_belief_counts_against_one_claim_and_for_the_other(machine):
    states = np.random.default_rng(2).normal(size=(9, 8)); strong, weak = machine.score(states, "strong"), machine.score(states, "weak")
    assert np.allclose(strong, -weak) and np.allclose(machine.chance(strong) + machine.chance(weak), 1)

def test_a_sentence_without_a_claim_is_never_called_a_lie(machine):
    assert not machine.score(np.ones((4, 8)), "unclear").any()

def test_the_verdict_is_exactly_the_average_of_the_pen(machine):
    states = np.random.default_rng(3).normal(size=(12, 8)); assert machine.score(states, "strong").mean() == pytest.approx(machine.score(states.mean(0), "strong"))
    assert ((machine.hand(states) >= 0) & (machine.hand(states) <= 1)).all()
