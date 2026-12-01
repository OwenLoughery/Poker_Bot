"""Tests for poker/preflop.py. Owner: Teammate B.

Still to add once data/preflop_equity.csv is built: the strength table matches DeucesCracked for a few hands.
"""

import pytest
from poker import cards, preflop
from poker.contract import ACTIONS, Equity, HandState, InvalidHand

# Share of hands PokerSkill states for each range; matching them shows the ranges were copied correctly.
STATED_SHARES = {
    ("UTG", "raise"): 0.143,
    ("HJ", "raise"): 0.189,
    ("CO", "raise"): 0.255,
    ("BTN", "raise"): 0.433,
    ("SB", "raise"): 0.330,
    ("FACING_RAISE", "raise"): 0.057,
    ("FACING_RAISE", "call"): 0.140,
}


def test_positions_cover_every_table_size():
    for size in range(2, 10):
        seats = preflop.POSITIONS[size]
        assert len(seats) == len(set(seats)) == size
        assert seats[-1] == "BB"


@pytest.mark.parametrize(
    ("position", "size", "chart"),
    [
        ("LJ", 6, "UTG"),
        ("HJ", 6, "HJ"),
        ("CO", 6, "CO"),
        ("BTN", 6, "BTN"),
        ("SB", 6, "SB"),
        ("BB", 6, "BB"),
        ("UTG", 9, "UTG"),
        ("MP", 9, "UTG"),
        ("HJ", 9, "HJ"),
        ("CO", 4, "CO"),
        ("BTN", 3, "BTN"),
        # heads-up the button posts the small blind and has one player behind
        ("BTN", 2, "SB"),
        ("BB", 2, "BB"),
    ],
)
def test_seat_chart(position, size, chart):
    assert preflop.seat_chart(position, size) == chart


def test_every_seat_has_a_chart():
    for size, seats in preflop.POSITIONS.items():
        for seat in seats:
            assert preflop.seat_chart(seat, size) in preflop.CHARTS


def test_ranges_match_pokerskills_stated_shares():
    chart = preflop.load_chart()
    assert set(chart) == set(STATED_SHARES)
    for key, share in STATED_SHARES.items():
        assert chart[key][1] == pytest.approx(share, abs=0.001), key


def test_reraise_and_call_ranges_dont_overlap():
    chart = preflop.load_chart()
    reraise, call = (
        chart[("FACING_RAISE", "raise")][0],
        chart[("FACING_RAISE", "call")][0],
    )
    assert not reraise & call


@pytest.mark.parametrize(
    ("label", "chart", "action"),
    [
        ("AJo", "UTG", "raise"),  # edges of each opening range
        ("ATo", "UTG", "fold"),
        ("KQo", "UTG", "raise"),
        ("KJo", "UTG", "fold"),
        ("A5s", "UTG", "raise"),
        ("A6s", "UTG", "fold"),
        ("K8o", "BTN", "raise"),
        ("K7o", "BTN", "fold"),
        ("A5o", "SB", "raise"),
        ("A4o", "SB", "fold"),
        ("72o", "BTN", "fold"),
        ("22", "UTG", "raise"),
        ("72o", "BB", "check"),  # big blind, nobody raised
        ("AA", "BB", "raise"),
    ],
)
def test_opening_decisions(label, chart, action):
    assert preflop.chart_action(label, chart, raised_before=False)[0] == action


@pytest.mark.parametrize(
    ("label", "action"),
    [
        ("QQ", "raise"),
        ("AKo", "raise"),
        ("A5s", "raise"),
        ("TT", "call"),
        ("AQo", "call"),
        ("72o", "fold"),
    ],
)
def test_facing_a_raise(label, action):
    for chart in preflop.CHARTS:
        assert preflop.chart_action(label, chart, raised_before=True)[0] == action


def test_every_hand_has_a_chart_answer():
    for label in cards.all_labels():
        for chart in preflop.CHARTS:
            for raised in (False, True):
                action, reason = preflop.chart_action(label, chart, raised)
                assert action in ACTIONS and reason


def test_reason_shows_the_range():
    assert (
        preflop.chart_action("AJo", "UTG", False)[1]
        == "Raise: AJo is in the UTG opening range (top 14% of hands)."
    )


def test_strength_table_reads_the_csv(tmp_path):
    path = tmp_path / "preflop_equity.csv"
    path.write_text(
        "hand_label,opponents,win,margin\nAA,1,0.852,0.001\nAA,2,0.734,0.001\nAA,3,0.639,0.001\n"
    )
    table = preflop.strength_table("AA", 2, table=preflop.load_equity_table(path))
    assert table == {1: Equity(0.852, 0.001), 2: Equity(0.734, 0.001)}


def test_strength_table_shape():
    table = preflop.strength_table("AA", 3)
    assert sorted(table) == [1, 2, 3]
    assert all(isinstance(e, Equity) for e in table.values())


@pytest.mark.parametrize(
    ("position", "raised", "big_blind", "to_call", "size"),
    [
        ("CO", False, 2, None, (5.0, 2.5)),  # open to 2.5 big blinds
        ("SB", False, 2, None, (6.0, 3.0)),  # the small blind opens to 3
        ("CO", False, None, None, (None, 2.5)),  # no big blind entered: big blinds only
        ("CO", True, 2, 6, (18.0, 9.0)),  # in position: 3x a raise to 6
        # out of position: 4x; 1 chip already posted, so facing 6
        ("SB", True, 2, 5, (24.0, 12.0)),
        # 2 chips already posted, so facing 6
        ("BB", True, 2, 4, (24.0, 12.0)),
        # chips are enough for a seat that posted nothing
        ("CO", True, None, 6, (18.0, None)),
        # a blind needs the big blind to know what it posted
        ("BB", True, None, 4, (None, None)),
        # before your turn the raise you face isn't known
        ("CO", True, 2, None, (None, None)),
    ],
)
def test_raise_size(position, raised, big_blind, to_call, size):
    assert preflop.raise_size(position, raised, big_blind, to_call) == size


def _advice(position, hole, raised_before=False, **turn):
    state = HandState(
        hole=hole,
        board=[],
        table_size=6,
        position=position,
        players_in=6,
        raised_before=raised_before,
        **turn,
    )
    return preflop.preflop_advice(state, cards.hand_label(hole), 5)


def test_reason_leads_with_the_size():
    action, reason, _, chips, bb = _advice("CO", ["Ah", "Jd"], big_blind=2)
    assert (action, chips, bb) == ("raise", 5.0, 2.5)
    assert (
        reason
        == "Raise to 2.5 BB (5 chips): AJo is in the CO opening range (top 25% of hands)."
    )
    reason = _advice("BTN", ["Qs", "Qd"], True, big_blind=2, to_call=6)[1]
    assert reason.startswith("Re-raise to 9 BB (18 chips): QQ")


def test_no_size_unless_raising():
    for hole, raised in ((["7c", "2d"], False), (["10h", "10d"], True)):  # fold, call
        assert _advice("CO", hole, raised, big_blind=2, to_call=6)[3:] == (None, None)


def test_sizes_are_always_floats():
    chips, bb = preflop.raise_size("BTN", True, 2, 6)
    assert isinstance(chips, float) and isinstance(bb, float)


@pytest.mark.parametrize(
    ("size", "before", "seat"),
    [
        (6, 0, "LJ"),
        (6, 2, "CO"),
        (6, 5, "BB"),
        (9, 0, "UTG"),
        (9, 6, "BTN"),
        (3, 0, "BTN"),
        (2, 0, "BTN"),
        (2, 1, "BB"),
    ],
)
def test_seat_from_players_before(size, before, seat):
    assert preflop.seat_from_players_before(size, before) == seat


def test_every_count_maps_to_its_seat():
    for size, seats in preflop.POSITIONS.items():
        assert [preflop.seat_from_players_before(size, n) for n in range(size)] == seats


@pytest.mark.parametrize(("size", "before"), [(6, 6), (6, -1), (10, 0), (1, 0)])
def test_impossible_counts_are_rejected(size, before):
    with pytest.raises(InvalidHand):
        preflop.seat_from_players_before(size, before)


def test_every_seat_has_a_full_name():
    for seats in preflop.POSITIONS.values():
        assert all(seat in preflop.SEAT_NAMES for seat in seats)


def test_describe_seat():
    assert preflop.describe_seat("CO", 6) == "You're in the CO (cutoff)."
    assert (
        preflop.describe_seat("BTN", 2)
        == "You're in the BTN (button, which also posts the small blind)."
    )
