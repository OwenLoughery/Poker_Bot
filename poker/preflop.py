"""Preflop advice: seat groups, the published starting-hand chart, and the strength table. Owner: Teammate B.

STUB: seat_group, chart_action and strength_table return placeholder answers so the engine works end to end now.
Replace them with real versions, then set IS_STUB = False.

Real version:
- seat_group: map each seat to early / middle / late / blinds (decide the mapping per table size).
- chart_action: look the hand up in data/preflop_chart.csv (columns: group, raised_before, hand_label, action),
  which is the chosen published chart written out as data. Cite the chart's source in POKER_ENGINE_PLAN.md.
- strength_table: read data/preflop_equity.csv (columns: hand_label, opponents, win, margin), built once by
  scripts/build_preflop_equity.py after equity.py is real.
Tests to add: every seat at every table size has a group, every hand label has a chart answer,
the strength table matches DeucesCracked for a few hands.
"""

from pathlib import Path

from poker.contract import Equity

IS_STUB = True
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
GROUPS = ("early", "middle", "late", "blinds")


def seat_group(position, table_size):
    """('CO', 6) -> 'late'. STUB: always 'middle'."""
    return "middle"


def chart_action(hand_label, group, raised_before):
    """('AJo', 'middle', False) -> ('raise', 'AJo is in the middle-position raising range').
    Returns one of contract.ACTIONS and a one-line reason. STUB: always fold."""
    return (
        "fold",
        f"Placeholder: the starting-hand chart isn't filled in yet ({hand_label}, {group}).",
    )


def strength_table(hand_label, max_opponents):
    """'AA', 3 -> {1: Equity(0.85, ...), 2: Equity(0.73, ...), 3: Equity(0.64, ...)}.
    STUB: Equity(0.5, 0.0) for every opponent count."""
    return {n: Equity(0.5, 0.0) for n in range(1, max_opponents + 1)}


def preflop_advice(state, hand_label, max_opponents):
    """What engine.py calls preflop: (action, reason, strength table)."""
    group = seat_group(state.position, state.table_size)
    action, reason = chart_action(hand_label, group, state.raised_before)
    return action, reason, strength_table(hand_label, max_opponents)
