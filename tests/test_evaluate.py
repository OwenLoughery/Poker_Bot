"""Tests for poker/evaluate.py. Owner: Teammate A.

The shape tests pass on the stub and must keep passing once it's real. Add the real tests listed in
evaluate.py's docstring (wheel straight, kickers, board plays, flush beats straight).
"""

from poker import evaluate

HOLE, BOARD = ["Ah", "Kd"], ["7c", "8c", "2h"]
EVAL7_TYPES = {
    "High Card",
    "Pair",
    "Two Pair",
    "Trips",
    "Straight",
    "Flush",
    "Full House",
    "Quads",
    "Straight Flush",
}


def test_shapes():
    assert isinstance(evaluate.hand_rank([*HOLE, *BOARD]), int)
    assert evaluate.hand_type([*HOLE, *BOARD]) in EVAL7_TYPES
    assert isinstance(evaluate.hand_name(HOLE, BOARD), str)
