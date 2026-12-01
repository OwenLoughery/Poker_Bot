"""Tests for poker/postflop.py. Owner: Teammate C.

The shape tests pass on the stub and must keep passing once it's real. Add the real tests listed in
postflop.py's docstring (9 outs for a flush draw, 8 for an open-ended straight draw, every advice branch).
"""

import pytest
from poker import postflop
from poker.contract import ACTIONS, Draw


def test_find_draws_shape():
    draws = postflop.find_draws(["Ah", "5h"], ["Kh", "9h", "2c"])
    assert isinstance(draws, list) and all(isinstance(d, Draw) for d in draws)


def test_no_draws_on_the_river():
    assert postflop.find_draws(["Ah", "5h"], ["Kh", "9h", "2c", "3d", "Js"]) == []


@pytest.mark.parametrize(
    ("win", "needed", "to_call"),
    [
        (0.10, 0.20, 20),
        (0.31, 0.20, 20),
        (0.80, 0.20, 20),
        (0.20, 0.20, 20),
        (0.10, 0.0, 0),
        (0.80, 0.0, 0),
    ],
)
def test_advice_shape(win, needed, to_call):
    action, reason = postflop.postflop_advice(win, needed, 2, to_call)
    assert action in ACTIONS and reason
    if to_call == 0:
        assert action in ("check", "bet")
