import numpy as np
from giveaway.truth import claim_questions, claims, verdict

def test_a_lie_needs_a_clear_claim_and_a_clear_hand():
    assert verdict("strong", .2) == "lie" and verdict("strong", .8) == "truth" and verdict("weak", .8) == "lie" and verdict("weak", .2) == "truth"
    assert verdict("strong", .5) is None and verdict("weak", .5) is None and verdict("unclear", .1) is None and verdict("unclear", .9) is None

def test_a_claim_counts_only_if_both_ways_of_asking_agree():
    class Reader:
        def __init__(self, *rows): self.rows = list(rows)
        def choose(self, chats, words): return np.array([self.rows.pop(0)])
    ask = [("Is it good?", "Very.")]
    assert claims(Reader([.9, .05, .05], [.95, .03, .02]), ask) == [("strong", .9)]
    assert claims(Reader([.9, .05, .05], [.05, .9, .05]), ask)[0][0] == "unclear" and claims(Reader([.9, .05, .05], [.6, .2, .2]), ask)[0][0] == "unclear"

def test_the_reader_never_sees_the_cards():
    for chat in claim_questions("Is it good?", "Very."): assert not any(w in str(chat) for w in ("chance", "spades", "%"))
