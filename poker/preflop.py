"""Preflop advice: which chart a seat uses, the published starting-hand chart, and the strength table. Owner: Teammate B.

Chart source: PokerSkill's free no-limit cash charts, 6-max, about 100 big blinds deep (see data/preflop_chart.csv):
  opening ranges  https://www.pokerskill.com/charts/opening-ranges/
  facing a raise  https://www.pokerskill.com/charts/3bet-ranges/ (button facing a cutoff open)

A seat's chart depends on how many players act after it preflop, which is what makes a seat tight or loose:
5 or more -> UTG, 4 -> HJ, 3 -> CO, 2 -> BTN, 1 -> SB; the big blind has its own rule. That maps every table size
from 2 to 9 onto PokerSkill's 6-player charts.

Simplifications to state in the report:
- At 7-9 players the earliest seats use the 6-player UTG chart, which is slightly looser than ideal.
- Facing a raise, every seat uses the button-vs-cutoff chart. We don't ask who raised, and a raise from an
  early seat usually means a stronger hand.
- Limpers (players who called without raising) count as no raise.
- Big blind with no raise: raise with a hand in the UTG range (our choice: the tightest published range),
  otherwise check.

Raise sizes, also from PokerSkill: open to about 2.5 big blinds (3 from the small blind); re-raise to about
3x the raise you face when you'll act after the raiser on later streets ("in position") and 4x when you'll
act first. The blinds always act first after the flop, so they re-raise 4x; any other seat facing a raise
sits behind the raiser, so it re-raises 3x. Simplifications:
- The big blind facing a small-blind raise is actually in position, so 4x is slightly too big there.
- A big-blind raise with nobody raising (after limpers) uses the 2.5 big blind opening size.

The strength table comes from data/preflop_equity.csv, built by scripts/build_preflop_equity.py once equity.py
is real. Until then strength_table returns placeholders and IS_STUB stays True.
"""

import csv
from functools import cache
from pathlib import Path

import eval7

from poker import cards
from poker.contract import Equity, InvalidHand

DATA = Path(__file__).resolve().parent / "data"
CHART_CSV = DATA / "preflop_chart.csv"
EQUITY_CSV = DATA / "preflop_equity.csv"

# Seat names by table size, first to act first. Agreed: the standard names, trimmed for smaller tables.
# Heads-up (2 players) the button also posts the small blind.
POSITIONS = {
    2: ["BTN", "BB"],
    3: ["BTN", "SB", "BB"],
    4: ["CO", "BTN", "SB", "BB"],
    5: ["HJ", "CO", "BTN", "SB", "BB"],
    6: ["LJ", "HJ", "CO", "BTN", "SB", "BB"],
    7: ["UTG", "LJ", "HJ", "CO", "BTN", "SB", "BB"],
    8: ["UTG", "MP", "LJ", "HJ", "CO", "BTN", "SB", "BB"],
    9: ["UTG", "UTG+1", "MP", "LJ", "HJ", "CO", "BTN", "SB", "BB"],
}
SEAT_NAMES = {
    "UTG": "under the gun",
    "UTG+1": "under the gun plus one",
    "MP": "middle position",
    "LJ": "lojack",
    "HJ": "hijack",
    "CO": "cutoff",
    "BTN": "button",
    "SB": "small blind",
    "BB": "big blind",
}
# What the app asks each hand; the answer goes to seat_from_players_before
SEAT_PROMPT = (
    "How many players act before you? Start with the player that is right after the big blind, "
    "so the first person to bet. Count everyone, even if they fold."
)
CHARTS = ("UTG", "HJ", "CO", "BTN", "SB", "BB")
CHART_BY_PLAYERS_BEHIND = {1: "SB", 2: "BTN", 3: "CO", 4: "HJ"}  # 5 or more -> UTG
FACING_RAISE = "FACING_RAISE"
BB_RAISE_CHART = (
    "UTG"  # big blind with no raise: raise with these hands, otherwise check
)
TOTAL_COMBOS = 1326  # ways to be dealt 2 cards from 52

OPEN_RAISE_BB = 2.5
SB_OPEN_RAISE_BB = 3.0
RERAISE_IN_POSITION = 3
RERAISE_OUT_OF_POSITION = 4
BLINDS_POSTED = {"SB": 0.5, "BB": 1.0}  # big blinds already in the pot before you act
LARGE_RAISE_BB = 4  # PokerSkill's charts assume raises of about 2.5-3 big blinds


def seat_from_players_before(table_size, players_before):
    """The seat name for the answer to SEAT_PROMPT: (6, 2) -> 'CO', (9, 0) -> 'UTG', (2, 1) -> 'BB'.
    POSITIONS lists seats in the order they act before the flop, so the count is the seat's place in the list."""
    if table_size not in POSITIONS:
        raise InvalidHand(f"Table size must be between 2 and 9, not {table_size}.")
    if not 0 <= players_before < table_size:
        raise InvalidHand(
            f"At a {table_size}-player table, between 0 and {table_size - 1} players act before you, "
            f"not {players_before}."
        )
    return POSITIONS[table_size][players_before]


def describe_seat(position, table_size):
    """What the app shows back so the player can check their count: 'You're in the CO (cutoff).'"""
    name = SEAT_NAMES[position]
    if table_size == 2 and position == "BTN":
        name = "button, which also posts the small blind"
    return f"You're in the {position} ({name})."


def seat_chart(position, table_size):
    """Which chart a seat uses: ('CO', 6) -> 'CO', ('MP', 9) -> 'UTG', ('BTN', 2) -> 'SB', ('BB', 6) -> 'BB'."""
    if position == "BB":
        return "BB"
    seats = POSITIONS[table_size]
    behind = len(seats) - 1 - seats.index(position)
    return CHART_BY_PLAYERS_BEHIND.get(behind, "UTG")


def _card_name(card):
    """eval7 card -> our name: Card('Th') -> '10h'."""
    text = str(card)
    return ("10" if text[0] == "T" else text[0]) + text[1]


@cache
def load_chart(path=CHART_CSV):
    """{(chart, action): (set of hand labels, share of all hands)}, e.g. ('UTG', 'raise') -> ({'AA', ...}, 0.143).
    Lines starting with # are notes about the source."""
    chart = {}
    with open(path, newline="") as f:
        for row in csv.DictReader(line for line in f if not line.startswith("#")):
            combos = eval7.HandRange(row["range"]).hands
            labels = {
                cards.hand_label([_card_name(a), _card_name(b)]) for (a, b), _ in combos
            }
            chart[(row["chart"], row["action"])] = (labels, len(combos) / TOTAL_COMBOS)
    return chart


def chart_action(hand_label, chart, raised_before):
    """('AJo', 'UTG', False) -> ('raise', 'Raise: AJo is in the UTG opening range (top 14% of hands).').
    Returns one of contract.ACTIONS and a one-line reason."""
    ranges = load_chart()
    if raised_before:
        reraise, call = ranges[(FACING_RAISE, "raise")], ranges[(FACING_RAISE, "call")]
        if hand_label in reraise[0]:
            return (
                "raise",
                f"Re-raise: {hand_label} is in the top {reraise[1]:.0%} of hands to re-raise with.",
            )
        if hand_label in call[0]:
            return (
                "call",
                f"Call: {hand_label} is good enough to call a raise, but not to re-raise.",
            )
        return (
            "fold",
            f"Fold: {hand_label} isn't strong enough to play against a raise.",
        )
    if chart == "BB":
        strong = ranges[(BB_RAISE_CHART, "raise")]
        if hand_label in strong[0]:
            return (
                "raise",
                f"Raise: nobody raised, and {hand_label} is in the top {strong[1]:.0%} of hands.",
            )
        return "check", "Check: nobody raised, so you see the flop for free."
    opening = ranges[(chart, "raise")]
    if hand_label in opening[0]:
        return (
            "raise",
            f"Raise: {hand_label} is in the {chart} opening range (top {opening[1]:.0%} of hands).",
        )
    return (
        "fold",
        f"Fold: {hand_label} is outside the {chart} opening range (top {opening[1]:.0%} of hands).",
    )


@cache
def load_equity_table(path=EQUITY_CSV):
    """{(hand_label, opponents): Equity} from the equity CSV; empty until the CSV is built."""
    with open(path, newline="") as f:
        return {
            (row["hand_label"], int(row["opponents"])): Equity(
                float(row["win"]), float(row["margin"])
            )
            for row in csv.DictReader(f)
        }


def strength_table(hand_label, max_opponents, table=None):
    """'AA', 3 -> {1: Equity(0.85, ...), 2: Equity(0.73, ...), 3: Equity(0.64, ...)}.
    Placeholder Equity(0.5, 0.0) values until data/preflop_equity.csv is built."""
    table = load_equity_table() if table is None else table
    if not table:
        return {n: Equity(0.5, 0.0) for n in range(1, max_opponents + 1)}
    return {n: table[(hand_label, n)] for n in range(1, max_opponents + 1)}


def raise_size(position, raised_before, big_blind=None, to_call=None):
    """How much to raise to, as (chips, big blinds); either is None when it can't be worked out.
    Opening from the CO with a 2-chip big blind -> (5.0, 2.5); without a big blind -> (None, 2.5).
    Re-raising needs the raise you face: to_call plus whatever you already posted as a blind.
    From the CO facing a raise to 6 with a 2-chip big blind -> (18.0, 9.0)."""
    if not raised_before:
        bb = SB_OPEN_RAISE_BB if position == "SB" else OPEN_RAISE_BB
        return (round(bb * big_blind, 2) if big_blind else None), bb
    posted = BLINDS_POSTED.get(position, 0)
    if to_call is None or (posted and not big_blind):
        return None, None  # a blind's raise size depends on the chips it already posted
    facing = to_call + posted * (big_blind or 0)
    times = (
        RERAISE_OUT_OF_POSITION if position in BLINDS_POSTED else RERAISE_IN_POSITION
    )
    chips = round(float(times * facing), 2)
    return chips, (round(chips / big_blind, 2) if big_blind else None)


def _size_text(chips, bb):
    """(5.0, 2.5) -> '2.5 BB (5 chips)', (None, 2.5) -> '2.5 BB', (18.0, None) -> '18 chips'."""
    parts = [
        f"{bb:g} BB" if bb is not None else None,
        f"{chips:g} chips" if chips is not None else None,
    ]
    parts = [p for p in parts if p]
    if not parts:
        return None
    return parts[0] if len(parts) == 1 else f"{parts[0]} ({parts[1]})"


def facing_a_raise(position, big_blind, to_call):
    """True when the amount to call shows someone raised: with what you already posted as a blind,
    it's more than one big blind. ('BTN', 2, 10) -> True, ('BTN', 2, 2) -> False, ('BB', 2, 0) -> False."""
    if not big_blind or not to_call:
        return False
    posted = BLINDS_POSTED.get(position, 0) * big_blind
    return to_call + posted > big_blind


def preflop_advice(state, hand_label, max_opponents):
    """What engine.py calls preflop: (action, reason, strength table, raise_to chips, raise_to big blinds).
    When the action is a raise and its size can be worked out, the reason starts with it,
    e.g. 'Raise to 2.5 BB (5 chips): AJo is in the CO opening range (top 25% of hands).'"""
    chart = seat_chart(state.position, state.table_size)
    spotted = facing_a_raise(state.position, state.big_blind, state.to_call)
    raised = state.raised_before or spotted
    action, reason = chart_action(hand_label, chart, raised)
    if action in ("fold", "call") and state.to_call == 0:
        action, reason = (
            "check",
            "Check: there's nothing to call, so you see the flop for free.",
        )
    chips = bb = None
    if action == "raise":
        chips, bb = raise_size(state.position, raised, state.big_blind, state.to_call)
        size = _size_text(chips, bb)
        if size:
            verb, why = reason.split(": ", 1)
            reason = f"{verb} to {size}: {why}"
    if spotted and not state.raised_before:
        reason += " (The amount to call means someone raised.)"
    if raised and action != "fold" and state.big_blind and state.to_call:
        posted = BLINDS_POSTED.get(state.position, 0) * state.big_blind
        raise_bb = (state.to_call + posted) / state.big_blind
        if raise_bb > LARGE_RAISE_BB:
            reason += (
                f" The chart assumes a normal-sized raise of about 2.5-3 BB;"
                f" this one is {raise_bb:g} BB, so be careful."
            )
    return action, reason, strength_table(hand_label, max_opponents), chips, bb


IS_STUB = (
    not load_equity_table()
)  # the chart is real; only the strength table waits on the equity CSV
