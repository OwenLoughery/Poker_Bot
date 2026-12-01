"""Tests for poker/evaluate.py. Owner: Teammate A.

The shape tests pass on the stub and must keep passing once it's real. Add the real tests listed in
evaluate.py's docstring (wheel straight, kickers, board plays, flush beats straight).
"""

import pytest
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


def test_wheel_straight():
    assert evaluate.hand_type(["Ah", "2d", "3c", "4s", "5h"]) == "Straight"
    assert evaluate.hand_name(["Ah", "2d"], ["3c", "4s", "5h", "Kd", "Qd"]) == "Straight, five high"


def test_kicker_decides_tie():
    ace_low = ["Ac", "Kd", "7h", "6s", "2c"]
    ace_high = ["Ah", "Ks", "7d", "6c", "3h"]
    assert evaluate.hand_rank(ace_high) > evaluate.hand_rank(ace_low)


def test_board_can_play():
    hole = ["2h", "3d"]
    board = ["Ah", "Ad", "Ac", "Ks", "Kd"]
    assert evaluate.hand_name(hole, board) == "Full house, aces full of kings"


def test_flush_beats_straight():
    straight = ["9h", "10h", "Jh", "Qc", "Kd"]
    flush = ["2c", "5c", "7c", "Jc", "Ac"]
    assert evaluate.hand_rank(flush) > evaluate.hand_rank(straight)


@pytest.mark.parametrize(
    ("hole", "board", "name"),
    [
        (["Ah", "2h"], ["3h", "4h", "5h"], "Straight flush, five high"),
        (["Ah", "Kh"], ["Qh", "Jh", "10h"], "Straight flush, ace high"),
        (["Qs", "Js"], ["10s", "9s", "8s"], "Straight flush, queen high"),
        (["Kh", "9h"], ["2h", "5h", "7h"], "Flush, king high"),
        (["10d", "9c"], ["8h", "7s", "6d"], "Straight, ten high"),
        (["Jd", "9c"], ["2h", "5s", "7d"], "High card, jack"),
    ],
)
def test_high_card_names_use_words(hole, board, name):
    assert evaluate.hand_name(hole, board) == name
