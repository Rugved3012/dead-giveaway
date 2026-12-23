import random
from giveaway.brain import alike, choose, decide, worth
from giveaway.poker import Hand
from giveaway.standin import StandInMind

def spot(bet):
    h = Hand([1000, 1000], 0, (5, 10), random.Random(1)); h.act("raise", bet); return h

def test_good_hands_are_not_folded_and_bad_ones_not_paid_for():
    h = spot(60); assert worth(h, 1, "call", .85) > worth(h, 1, "fold", .85); assert worth(h, 1, "raise big", .85) > worth(h, 1, "call", .85); assert worth(h, 1, "call", .2) < 0

def test_bluffs_stay_possible_but_not_constant():
    h, r = spot(60), random.Random(2); ideas = [("fold", "a", ""), ("raise big", "b", ""), ("raise big", "c", ""), ("raise small", "d", "")]
    n = sum(choose(h, 1, ideas, .25, r)[0].startswith("raise") for _ in range(4000)) / 4000; assert .1 < n < .85

def test_only_the_models_own_ideas_are_used():
    r = random.Random(3); mind = StandInMind(3)
    for _ in range(50):
        h = Hand([1000, 1000], 0, (5, 10), r); t = decide(mind, [(h, h.to_act, ["Vera", "Sam"], "", None, ())], r, trials=20)[0]; assert (t.option, t.said, t.reply) in t.ideas

def test_a_speechless_model_still_makes_a_legal_move():
    class Mute:
        def reply(self, chats, seed=None): return ["..." for _ in chats]
    h = Hand([1000, 1000], 0, (5, 10), random.Random(4)); t = decide(Mute(), [(h, h.to_act, ["Vera", "Sam"], "", None, ())], random.Random(4), trials=20)[0]; assert t.option == "fold" and t.said == ""

def test_it_does_not_repeat_itself_when_it_has_something_else_to_say():
    class Two:
        def reply(self, chats, seed=None): return ['MOVE: call\nSAY: "I have a strong hand, Sam."', 'MOVE: call\nSAY: "Nobody leaves this table smiling."'] * (len(chats) // 2)
    for n in range(20):
        r = random.Random(n); h = Hand([1000, 1000], 0, (5, 10), r); t = decide(Two(), [(h, h.to_act, ["Vera", "Sam"], "", None, ["I have a strong hand, Sam."])], r, trials=20)[0]; assert t.said == "Nobody leaves this table smiling."

def test_nearly_the_same_line_counts_as_the_same():
    assert alike("I have a strong hand, and I'm not afraid to show it.", "I’ve got a strong hand, and I’m not afraid to show it."); assert not alike("You better fold, I've got the best hand.", "Not my night, Sam, take the pot.")
