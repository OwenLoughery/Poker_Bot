"""Pot odds and the expected value of calling. Owner: Teammate A.

These are the agreed formulas, so they're written for real already. `pot` follows the rule in contract.py:
everything in the middle before you act, including bets made this street.
"""


def equity_needed(pot, to_call):
    """Chance of winning needed for calling to break even: to_call / (pot + to_call).
    Example: pot 80, to_call 20 -> 0.20. Nothing to call -> 0."""
    if to_call <= 0:
        return 0.0
    return to_call / (pot + to_call)


def ev_call(win, pot, to_call):
    """Average gain from calling: win * pot - (1 - win) * to_call.
    Example: win 0.31, pot 80, to_call 20 -> +11.0."""
    return win * pot - (1 - win) * to_call
