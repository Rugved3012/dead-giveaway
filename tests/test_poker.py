import random
import pytest
from giveaway.poker import DECK, Hand, equity, rank

def cards(s): return s.split()
def stacked(holes, board):
    """A deck that deals exactly these cards, first player to get cards first."""
    want = [c for h in holes for c in cards(h)] + cards(board); return [c for c in DECK if c not in want] + want[::-1]

@pytest.mark.parametrize("better, worse", [
    ("As Ks Qs Js Ts 2d 3c", "9h 8h 7h 6h 5h Ah Ad"), ("5s 4s 3s 2s As Kd Kh", "9s 9h 9d 9c Ah Kd 2c"), ("2s 2h 2d 2c 3h 4d 5c", "As Ah Ad Kc Kh 2d 3c"),
    ("3s 3h 3d 2c 2h 9d Kc", "As Ks 9s 5s 2s Ad Ah"), ("2s 4s 6s 8s Ts Ad Ah", "Ah Kd Qs Jc Th 2d 2c"), ("6h 5d 4s 3c 2h Kd Kc", "5h 4d 3s 2c Ah Kd Kc"),
    ("5h 4d 3s 2c Ah Kd Kc", "As Ah Ad Kc Qh 9d 2c"), ("2s 2h 2d Kc Qh 9d 7c", "As Ah Kd Kc Qh 9d 7c"), ("As Ah 3d 3c Kh 9d 7c", "Ks Kh Qd Qc Ah 9d 7c"),
    ("2s 2h Ad Kc 9h 8d 4c", "As Kh Qd Jc 9h 8d 7c"), ("As Ah Kd 9c 5h 4d 2c", "As Ah Qd Jc 5h 4d 2c")])
def test_better_hand_wins(better, worse): assert rank(cards(better)) > rank(cards(worse))

def test_ties_and_sixth_card(): assert rank(cards("As Ah Kd Qc Jh 9d 2c")) == rank(cards("Ad Ac Kh Qs Jd 3h 4s"))
def test_two_sets_make_a_full_house(): assert rank(cards("As Ah Ad Ks Kh Kd 2c")) == (6, 14, 13)
def test_three_pairs_use_the_best_two(): assert rank(cards("As Ah Ks Kh Qd Qc 2c")) == (2, 14, 13, 12)

def test_equity_known_values():
    r = random.Random(1); assert abs(equity(["As", "Ah"], [], 1, 4000, r) - 0.852) < 0.025; assert abs(equity(["7s", "2h"], [], 1, 4000, r) - 0.346) < 0.03
    assert equity(["As", "Ks"], cards("Qs Js Ts 2d 3c"), 1, 200, r) == 1

def test_heads_up_order():
    h = Hand([100, 100], button=0); assert h.to_act == 0 and h.bets == [1, 2]; h.act("call"); assert h.to_act == 1 and h.legal()["check"] and h.legal()["raise"]; h.act("check"); assert h.street == 1 and h.to_act == 1

def test_three_players_order_and_big_blind_option():
    h = Hand([100] * 3, button=0); assert h.bets == [0, 1, 2] and h.to_act == 0; h.act("call"); h.act("call"); assert h.to_act == 2 and h.legal()["raise"]; h.act("check"); assert h.street == 1 and h.to_act == 1

def test_minimum_raise():
    h = Hand([100] * 3); assert h.legal()["min"] == 4; h.act("raise", 10); assert h.legal()["min"] == 18
    with pytest.raises(ValueError): h.act("raise", 17)

def test_short_all_in_does_not_reopen():
    h = Hand([100, 100, 13], button=0); h.act("raise", 10); h.act("call"); assert h.legal()["min"] == 13; h.act("raise", 13); assert h.to_act == 0 and not h.legal()["raise"] and h.legal()["call"] == 3; h.act("call"); assert not h.legal()["raise"]

def test_full_raise_reopens():
    h = Hand([100, 100, 100], button=0); h.act("raise", 10); h.act("call"); h.act("raise", 30); assert h.legal()["raise"] and h.legal()["min"] == 50

def test_side_pots():
    # Seat 1 gets cards first. The shortest stack has the best hand, the next the second best.
    h = Hand([100, 20, 50], button=0, deck=stacked(["As Ah", "Ks Kh", "Qs Qh"], "2c 7d 9h 3s 4c")); h.act("raise", 100); h.act("call"); h.act("call")
    assert h.done and h.won == [50, 60, 60] and h.stacks == [50, 60, 60]

def test_split_pot_with_odd_chip():
    # Seat 1 folds its small blind, the board plays for both others: 21 chips, the odd one goes left of the button.
    h = Hand([10, 10, 10], button=0, blinds=(1, 2), deck=stacked(["2c 3c", "2d 3d", "2h 3h"], "As Ks Qs Js Ts")); h.act("raise", 10); h.act("fold"); h.act("call"); assert h.won == [10, 0, 11]

def test_everyone_folds():
    h = Hand([100] * 3); h.act("fold"); h.act("fold"); assert h.done and h.shown == [] and h.stacks == [100, 99, 101]

def test_all_in_runs_out_the_board():
    h = Hand([30, 200], button=0); h.act("raise", 30); h.act("call"); assert h.done and len(h.board) == 5 and h.shown == [0, 1]

def test_blind_bigger_than_stack():
    h = Hand([100, 1], button=0); assert h.done and sum(h.stacks) == 101

def test_random_play_never_loses_a_chip():
    r = random.Random(7)
    for _ in range(4000):
        n = r.randint(2, 6); h = Hand([r.randint(1, 120) for _ in range(n)], button=r.randrange(n), rng=r); total, steps = sum(h.start), 0
        while not h.done:
            m = h.legal(); moves = ["fold", "check" if m["check"] else "call"] + ["raise"] * (2 if m["raise"] else 0); k = r.choice(moves); h.act(k, r.randint(m["min"], m["max"]) if k == "raise" else 0); steps += 1; assert min(h.stacks) >= 0 and steps < 400
        assert sum(h.stacks) == total == sum(h.start) and sum(h.won) == h.pot
