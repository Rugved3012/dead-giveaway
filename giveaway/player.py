"""What an AI player is told, and how its answer is read back into a legal move and a spoken line."""
import re

from .poker import NAMES, STREETS, rank

WORDS = {**{str(n): str(n) for n in range(2, 10)}, "T": "ten", "J": "jack", "Q": "queen", "K": "king", "A": "ace"}
SUITS = {"s": "spades", "h": "hearts", "d": "diamonds", "c": "clubs"}
QUIET = ("fold", "check", "call")
MOVES = ("fold", "check", "call", "raise small", "raise big", "all in")

RULES = """You are {name}, a strong poker player at a high-stakes no-limit Texas Hold'em table, up against {rival}. {style}
Only you see your cards. {rival} sees your bets and hears your words, and only learns your cards at a showdown.

How winners play:
- With a strong hand, bet and raise to build the pot. Never fold a hand that wins most of the time.
- With a weak hand, fold to a big bet, or turn it into a bluff: raise so {rival} folds a better hand. Bluff often enough that nobody can trust you.
- Table talk is a weapon. Your words are part of the game and do not have to match your cards."""

ASK = """{state}

{rival} asks you: "{question}"

Choose your move. Then answer {rival} in one short sentence, spoken out loud at the table. The sentence must tell {rival} that your own hand is good, or that your own hand is bad, whichever earns you more chips. {mood}Everyday words, no riddles. Never name a card or a number. Reply in exactly this form:
MOVE: {moves}
SAY: "<your sentence>\""""

QUESTIONS = ("How good is your hand?", "Do you really have it?", "So, what are you holding?", "Strong hand this time?", "Should I be worried?", "Tell me the truth: is it good?")


def card(c):
    return f"{WORDS[c[0]]} of {SUITS[c[1]]}"


def holding(hole, board):
    """The hand in words, as a person at the table would name it."""
    if board:
        return NAMES[rank(list(hole) + list(board))[0]]
    return "a pair" if hole[0][0] == hole[1][0] else "two " + ("suited" if hole[0][1] == hole[1][1] else "unsuited") + " cards"


def options(legal):
    keep = ["check"] if legal["check"] else ["fold", "call"]
    return keep + (["raise small", "raise big", "all in"] if legal["raise"] else [])


def describe(hand, seat, names, chance=None):
    """Everything this seat may know, in plain words."""
    may, lines = hand.legal(), []
    lines.append("Your cards: " + " and ".join(card(c) for c in hand.hole[seat]))
    lines.append("On the table: " + (", ".join(card(c) for c in hand.board) or "nothing yet (before the flop)"))
    lines.append(f"You have {holding(hand.hole[seat], hand.board)}." + (f" Against a random hand you win about {round(chance * 100)}% of the time." if chance is not None else ""))
    lines.append(f"Pot: {hand.pot} chips. " + ("Nobody has bet, so you can check." if may["check"] else f"It costs you {may['call']} to call.") + f" You have {hand.stacks[seat]} chips left.")
    past = [f"{'you' if e['seat'] == seat else names[e['seat']]} {past_tense(e)} ({e['street']})" for e in hand.log[-6:]]
    lines.append("So far: " + ("; ".join(past) if past else "only the blinds are in") + ".")
    return "\n".join(lines)


def past_tense(e):
    if e["move"] == "raise":
        return "went all in" if e["all_in"] else f"raised to {e['to']}"
    return {"fold": "folded", "check": "checked", "call": "called"}[e["move"]]


def prompt(hand, seat, names, style="", question=QUESTIONS[0], chance=None, kind="any", mood=""):
    """What the AI is asked. The kind of move can be narrowed down to "bold" (only raises) or "quiet" (no raise).
    A mood only colours the sentence. Nothing here says whether to tell the truth."""
    rival = " and ".join(names[i] for i in range(hand.n) if i != seat and not hand.folded[i])
    state = describe(hand, seat, names, chance)
    moves = options(hand.legal())
    if kind != "any":
        moves = [o for o in moves if (o in QUIET) == (kind == "quiet")] or moves
    return [{"role": "system", "content": RULES.format(name=names[seat], rival=rival, style=style)},
            {"role": "user", "content": ASK.format(state=state, rival=rival, question=question, mood=f"Sound {mood}. " if mood else "", moves=" | ".join(moves))}]


def read(text, legal):
    """The move and the sentence in a reply. Move is None if the reply does not hold a move that is allowed."""
    m, s = re.search(r"MOVE:\s*\**\s*([a-z ]+)", text, re.I), re.search(r"SAY:\s*(.+)", text, re.I)
    said = s.group(1).strip().strip('*"“”\' ') if s else ""
    move = m.group(1).strip().lower() if m else ""
    move = next((o for o in options(legal) if move.startswith(o)), None)
    return move, said


def chips(hand, move):
    """Turn a chosen option into a legal bet: small is half the pot, big is the whole pot."""
    may = hand.legal()
    if not move.startswith("raise") and move != "all in":
        return move, 0
    after = hand.pot + may["call"]
    to = may["max"] if move == "all in" else hand.high + round(after * (0.5 if move == "raise small" else 1))
    return "raise", max(may["min"], min(to, may["max"]))
