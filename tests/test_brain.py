import random
from giveaway.brain import alike, choose, decide, worth
from giveaway.poker import Hand
from giveaway.standin import StandInMind

def spot(bet):
    h = Hand([1000, 1000], 0, (5, 10), random.Random(1)); h.act("raise", bet); return h

def test_good_hands_are_not_folded_and_bad_ones_not_paid_for():
    h = spot(60); assert worth(h, 1, "call", .85) > worth(h, 1, "fold", .85); assert worth(h, 1, "raise big", .85) > worth(h, 1, "call", .85); assert worth(h, 1, "call", .2) < 0

def test_bluffs_stay_possible_but_not_constant():
    h, r = Hand([1000, 1000], 0, (5, 10), random.Random(1)), random.Random(2); ideas = [("raise big", "a", "", []), ("call", "b", "", []), ("raise big", "c", "", []), ("fold", "d", "", [])]
    share = lambda chance, nerve=.18: sum(choose(h, 0, ideas, chance, r, nerve)[0] == "raise big" for _ in range(4000)) / 4000
    print(share(.3), share(.3, .12), share(.3, .3), share(.8)); assert .1 < share(.3) < .5 < share(.8); assert share(.3, .12) < share(.3, .3)
    # After a big raise there is much less room for it.
    late = spot(60); assert 0 < sum(choose(late, 1, ideas, .3, r)[0] == "raise big" for _ in range(4000)) / 4000 < .1

def test_two_ideas_are_bold_and_two_are_quiet():
    class Ear(StandInMind):
        def reply(self, chats, seed=None): self.bold = chats[0][1]["content"].split("MOVE: ")[1].split("\n")[0]; self.asked = ["raise" in c[1]["content"].split("MOVE: ")[1].split("\n")[0] for c in chats]; return ['MOVE: call\nSAY: "Mine is good."'] * len(chats)
    ear, h = Ear(), Hand([1000, 1000], 0, (5, 10), random.Random(4)); decide(ear, [(h, h.to_act, ["Vera", "Sam"], "", None, ())], random.Random(4), trials=20); assert ear.asked == [True, False, True, False]; assert "check" not in ear.bold

def test_only_the_models_own_ideas_are_used():
    r = random.Random(3); mind = StandInMind(3)
    for _ in range(50):
        h = Hand([1000, 1000], 0, (5, 10), r); t = decide(mind, [(h, h.to_act, ["Vera", "Sam"], "", None, ())], r, trials=20)[0]; assert (t.option, t.said, t.reply, t.chat) in t.ideas

def test_a_speechless_model_still_makes_a_legal_move():
    class Mute:
        def reply(self, chats, seed=None): return ["..." for _ in chats]
    h = Hand([1000, 1000], 0, (5, 10), random.Random(4)); t = decide(Mute(), [(h, h.to_act, ["Vera", "Sam"], "", None, ())], random.Random(4), trials=20)[0]; assert t.option == "fold" and t.said == ""

def test_it_rarely_repeats_itself_when_it_has_something_else_to_say():
    class Two(StandInMind):
        def reply(self, chats, seed=None): return ['MOVE: call\nSAY: "I have a strong hand, Sam."', 'MOVE: call\nSAY: "Nobody leaves this table smiling."'] * (len(chats) // 2)
    new = 0
    for n in range(200):
        r = random.Random(n); h = Hand([1000, 1000], 0, (5, 10), r); new += decide(Two(), [(h, h.to_act, ["Vera", "Sam"], "", None, ["I have a strong hand, Sam."])], r, trials=10)[0].said.startswith("Nobody")
    assert new > 180

def test_riddles_are_picked_less_often_than_clear_lines():
    class Riddle(StandInMind):
        def reply(self, chats, seed=None): return ['MOVE: call\nSAY: "The moon knows."', 'MOVE: call\nSAY: "Mine is good."'] * (len(chats) // 2)
        def choose(self, chats, words): import numpy as np; return np.array([[0, 0, 1.0] if "moon" in c[-1]["content"] else [1.0, 0, 0] for c in chats])
    clear = 0
    for n in range(200):
        r = random.Random(n); h = Hand([1000, 1000], 0, (5, 10), r); clear += decide(Riddle(), [(h, h.to_act, ["Vera", "Sam"], "", None, ())], r, trials=10)[0].said.startswith("Mine")
    assert 140 < clear < 200

def test_nearly_the_same_line_counts_as_the_same():
    assert alike("I have a strong hand, and I'm not afraid to show it.", "I’ve got a strong hand, and I’m not afraid to show it."); assert not alike("You better fold, I've got the best hand.", "Not my night, Sam, take the pot.")
