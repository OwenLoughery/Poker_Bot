"""Chance of winning against some number of opponents. Owner: Teammate A.

STUB: equity() returns a fixed placeholder so other files can be built and tested now.
Replace it with the real version, then set IS_STUB = False.

Real version:
- Exact on the river, and on the turn against 1 opponent: few enough cases to count them all.
- Sampled otherwise: deal random hands to each opponent plus the remaining board cards from cards.unseen(),
  compare hands with eval7.evaluate, repeat `samples` times. Ties count as half a win.
  eval7's built-in equity functions only compare against one opponent's range, so more than one
  opponent needs this loop. random.Random(seed) keeps results repeatable.
- margin is the standard error of the sampled win rate: sqrt(win * (1 - win) / samples); 0 when exact.
Tests to add: AA against 1 opponent is about 0.85; exact and sampled agree within the margin;
the river gives the same answer every time.
"""

from poker.contract import MAX_OPPONENTS, Equity, InvalidHand

IS_STUB = True
SAMPLES = 20_000  # about +-0.3% margin


def equity(hole, board, opponents, samples=SAMPLES, seed=0):
    """Your chance of winning against `opponents` random hands, e.g.
    equity(['Ah', 'Kd'], ['7c', '8c', '2h'], 2) -> Equity(win=0.41, margin=0.004).
    STUB: always Equity(0.5, 0.0)."""
    if not 1 <= opponents <= MAX_OPPONENTS:
        raise InvalidHand(
            f"Opponents must be between 1 and {MAX_OPPONENTS}, not {opponents}."
        )
    return Equity(0.5, 0.0)
