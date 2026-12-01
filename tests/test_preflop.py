"""Tests for poker/preflop.py. Owner: Teammate B.

The shape tests pass on the stub and must keep passing once it's real. Add the real tests listed in
preflop.py's docstring (chart answers for every hand, table matches DeucesCracked for a few hands).
"""

from poker import cards, preflop
from poker.contract import ACTIONS, Equity


def test_positions_cover_every_table_size():
    for size in range(2, 10):
        seats = preflop.POSITIONS[size]
        assert len(seats) == len(set(seats)) == size
        assert seats[-1] == "BB"


def test_every_seat_has_a_group():
    for size, seats in preflop.POSITIONS.items():
        for seat in seats:
            assert preflop.seat_group(seat, size) in preflop.GROUPS


def test_every_hand_has_a_chart_answer():
    for label in cards.all_labels():
        for group in preflop.GROUPS:
            for raised in (False, True):
                action, reason = preflop.chart_action(label, group, raised)
                assert action in ACTIONS and reason


def test_strength_table_shape():
    table = preflop.strength_table("AA", 3)
    assert sorted(table) == [1, 2, 3]
    assert all(isinstance(e, Equity) for e in table.values())
