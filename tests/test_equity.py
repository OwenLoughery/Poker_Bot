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


@pytest.mark.parametrize("opponents", [0, MAX_OPPONENTS + 1, 1.0, True])
def test_rejects_bad_opponent_counts(opponents):
    with pytest.raises(InvalidHand):
        equity.equity(["Ah", "Kd"], [], opponents)


def test_ace_pair_preflop_against_one_is_about_85_percent():
    result = equity.equity(["Ah", "Ad"], [], 1, samples=10000, seed=7)
    assert 0.82 <= result.win <= 0.88


def test_river_is_repeatable_and_exact():
    board = ["7c", "8c", "2h", "Js", "3d"]
    first = equity.equity(["Ah", "Kd"], board, 1, seed=1)
    second = equity.equity(["Ah", "Kd"], board, 1, seed=99)
    assert first == second
    assert first.margin == 0.0


@pytest.mark.parametrize("samples", [0, True])
def test_bad_samples_rejected(samples):
    with pytest.raises(InvalidHand):
        equity.equity(["Ah", "Kd"], [], 1, samples=samples)


def test_forced_multiway_tie_has_no_sampling_margin():
    # Every player plays the Broadway straight on the board, so every sample
    # has the same half-win result and therefore no sampling uncertainty.
    result = equity.equity(
        ["2c", "3d"], ["Ah", "Kd", "Qc", "Js", "10h"], 2, samples=200
    )
    assert result == Equity(0.5, 0.0)
