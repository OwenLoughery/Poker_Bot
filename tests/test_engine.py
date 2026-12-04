"""End-to-end tests for poker/engine.py: one hand through every street. Owner: Teammate A.

These run on the stubs today and check the agreed shapes, so they keep passing as each file becomes real.
Once everything is real, add checks on the actual numbers and advice for a few worked example hands.
"""

import pytest
from poker import HandState, InvalidHand, analyze
from poker.contract import ACTIONS

HOLE = ["Ah", "Kd"]
BOARDS = {
    "preflop": [],
    "flop": ["7c", "8c", "2h"],
    "turn": ["7c", "8c", "2h", "Js"],
    "river": ["7c", "8c", "2h", "Js", "3d"],
}


def state(board, **turn):
    return HandState(
        hole=HOLE, board=board, table_size=6, position="CO", players_in=4, **turn
    )


@pytest.mark.parametrize("street", BOARDS)
def test_when_cards_are_read(street):
    result = analyze(state(BOARDS[street]))
    assert result.street == street and result.hand_label == "AKo"
    # players_in 4 -> up to 3 opponents
    assert sorted(result.equity_by_opponents) == [1, 2, 3]
    assert result.action is None and result.ev_call is None
    assert (result.hand_name is None) == (street == "preflop")
    assert (result.chart_action is not None) == (street == "preflop")


@pytest.mark.parametrize("street", BOARDS)
def test_at_your_turn(street):
    result = analyze(state(BOARDS[street], opponents_now=2, pot=80, to_call=20))
    assert result.action in ACTIONS and result.reason
    assert result.equity_needed == pytest.approx(0.20)
    assert result.ev_call is not None


@pytest.mark.parametrize(
    "bad",
    [
        dict(hole=["Ah", "Ah"]),
        dict(board=["7c"]),
        dict(table_size=10),
        dict(position="UTG"),  # no UTG at a 6-player table
        dict(players_in=7),
        dict(
            opponents_now=4, pot=80, to_call=20
        ),  # only 3 opponents started the street
        dict(opponents_now=2),  # at your turn without pot and to_call
        dict(pot=-5, to_call=0),
    ],
)
def test_bad_input_raises(bad):
    fields = (
        dict(hole=HOLE, board=BOARDS["flop"], table_size=6, position="CO", players_in=4)
        | bad
    )
    with pytest.raises(InvalidHand):
        analyze(HandState(**fields))


def test_warnings_include_random_hands_assumption():
    assert any("random hands" in w for w in analyze(state(BOARDS["flop"])).warnings)


def test_preflop_raise_size_at_your_turn():
    result = analyze(
        HandState(
            hole=HOLE,
            board=[],
            table_size=6,
            position="CO",
            players_in=6,
            opponents_now=5,
            pot=3,
            to_call=0,
            big_blind=2,
        )
    )
    assert (result.action, result.raise_to, result.raise_to_bb) == ("raise", 5.0, 2.5)
    assert result.reason.startswith("Raise to 2.5 BB (5 chips): AKo")


def test_big_blind_must_be_positive():
    with pytest.raises(InvalidHand):
        analyze(
            HandState(
                hole=HOLE,
                board=[],
                table_size=6,
                position="CO",
                players_in=6,
                big_blind=0,
            )
        )


def test_strong_opponent_lowers_the_table_and_changes_the_warning():
    base = dict(
        hole=["Ah", "Jd"],
        board=["Jc", "8s", "2d"],
        table_size=6,
        position="CO",
        players_in=3,
    )
    random_opp = analyze(HandState(**base))
    strong_opp = analyze(HandState(**base, strong_opponents=1))
    for n in (1, 2):
        assert (
            strong_opp.equity_by_opponents[n].win
            < random_opp.equity_by_opponents[n].win
        )
    assert any("showed strength" in w for w in strong_opp.warnings)
    assert not any("showed strength" in w for w in random_opp.warnings)


def test_preflop_table_is_computed_live_when_someone_showed_strength():
    base = dict(hole=["Ah", "Jd"], board=[], table_size=6, position="CO", players_in=2)
    saved = analyze(HandState(**base)).equity_by_opponents[1].win
    live = analyze(HandState(**base, strong_opponents=1)).equity_by_opponents[1].win
    assert live < saved - 0.10


@pytest.mark.parametrize(
    "fields",
    [
        dict(strong_opponents=4),  # players_in 4 -> at most 3 opponents
        dict(strong_opponents=-1),
        dict(
            strong_opponents=3, opponents_now=2, pot=80, to_call=20
        ),  # more than are still in
    ],
)
def test_bad_strong_counts_raise(fields):
    with pytest.raises(InvalidHand):
        analyze(state(BOARDS["flop"], **fields))
