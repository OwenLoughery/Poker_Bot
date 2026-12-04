"""Tests for poker/equity.py. Owner: Teammate A.

The shape tests pass on the stub and must keep passing once it's real. Add the real tests listed in
equity.py's docstring (AA vs 1 opponent ~0.85, exact vs sampled, repeatable river).
"""

import pytest
from poker import cards, equity, ranges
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


def test_strong_zero_changes_nothing():
    board = ["Jc", "8s", "2d"]
    assert equity.equity(
        ["Ah", "Jd"], board, 2, samples=2000, strong=0
    ) == equity.equity(["Ah", "Jd"], board, 2, samples=2000)


def test_strong_opponent_lowers_equity():
    random_opp = equity.equity(["Ah", "Jd"], [], 1, samples=5000)
    strong_opp = equity.equity(["Ah", "Jd"], [], 1, samples=5000, strong=1)
    assert strong_opp.win < random_opp.win - 0.10


def _scores(hole, board):
    import eval7

    return eval7.evaluate([eval7.Card(c.replace("10", "T")) for c in hole + board])


def test_river_against_a_strong_opponent_is_exact():
    hole, board = ["Ah", "Jd"], ["Jc", "8s", "2d", "Kh", "3s"]
    dead = set(hole) | set(board)
    villains = [c for c in ranges.strong_combos() if not dead & set(c)]
    hero = _scores(hole, board)
    wins = sum(
        1 if hero > (v := _scores(list(c), board)) else 0.5 if hero == v else 0
        for c in villains
    )
    assert equity.equity(hole, board, 1, strong=1) == Equity(wins / len(villains), 0.0)


def test_sampled_strong_matches_exact_count_on_the_flop():
    # The flop against 1 opponent is sampled; count every strong hand and every turn and river to check it.
    import itertools

    hole, board = ["Ah", "Jd"], ["Jc", "8s", "2d"]
    dead = set(hole) | set(board)
    total = wins = 0
    for villain in (c for c in ranges.strong_combos() if not dead & set(c)):
        rest = [c for c in cards.DECK if c not in dead and c not in villain]
        for turn, river in itertools.combinations(rest, 2):
            full = [*board, turn, river]
            hero, v = _scores(hole, full), _scores(list(villain), full)
            wins += 1 if hero > v else 0.5 if hero == v else 0
            total += 1
    sampled = equity.equity(hole, board, 1, strong=1)
    assert abs(sampled.win - wins / total) <= 4 * sampled.margin


@pytest.mark.parametrize("strong", [-1, 3, True])
def test_rejects_bad_strong_counts(strong):
    with pytest.raises(InvalidHand):
        equity.equity(["Ah", "Kd"], [], 2, strong=strong)
