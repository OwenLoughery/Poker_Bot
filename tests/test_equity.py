"""Tests for poker/equity.py. Owner: Teammate A.

The shape tests pass on the stub and must keep passing once it's real. Add the real tests listed in
equity.py's docstring (AA vs 1 opponent ~0.85, exact vs sampled, repeatable river).
"""

import pytest
from poker import equity
from poker.contract import MAX_OPPONENTS, Equity, InvalidHand


@pytest.mark.parametrize(
    "board",
    [[], ["7c", "8c", "2h"], ["7c", "8c", "2h", "Js"], ["7c", "8c", "2h", "Js", "3d"]],
)
def test_shape_on_every_street(board):
    result = equity.equity(["Ah", "Kd"], board, 2, samples=500)
    assert isinstance(result, Equity)
    assert 0 <= result.win <= 1 and result.margin >= 0


@pytest.mark.parametrize("opponents", [0, MAX_OPPONENTS + 1])
def test_rejects_bad_opponent_counts(opponents):
    with pytest.raises(InvalidHand):
        equity.equity(["Ah", "Kd"], [], opponents)
