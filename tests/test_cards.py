"""Tests for poker/cards.py (real already). Owner: Teammate A."""

import pytest
from poker import cards
from poker.contract import InvalidHand


def test_deck_has_52_distinct_cards():
    assert len(set(cards.DECK)) == 52
    assert "10h" in cards.DECK and "As" in cards.DECK


@pytest.mark.parametrize(
    ("hole", "board", "message"),
    [
        (["Ah"], [], "exactly 2"),
        (["Ah", "Kd", "Qs"], [], "exactly 2"),
        (["Ah", "Kd"], ["2c"], "0, 3, 4 or 5"),
        (["Ah", "Kd"], ["2c", "3c", "4c", "5c", "6c", "7c"], "0, 3, 4 or 5"),
        (["Ah", "Th"], [], "isn't a card name"),
        (["Ah", "1h"], [], "isn't a card name"),
        (["Ah", "Ah"], [], "more than once"),
        (["Ah", "Kd"], ["Kd", "2c", "3c"], "more than once"),
    ],
)
def test_validate_rejects_bad_input(hole, board, message):
    with pytest.raises(InvalidHand, match=message):
        cards.validate(hole, board)


def test_validate_accepts_every_street():
    for board in (
        [],
        ["2c", "3c", "4c"],
        ["2c", "3c", "4c", "10d"],
        ["2c", "3c", "4c", "10d", "Js"],
    ):
        cards.validate(["Ah", "Kd"], board)


def test_street():
    assert [cards.street(["2c"] * n) for n in (0, 3, 4, 5)] == [
        "preflop",
        "flop",
        "turn",
        "river",
    ]


@pytest.mark.parametrize(
    ("hole", "label"),
    [
        (["Ah", "Kd"], "AKo"),
        (["Kd", "Ah"], "AKo"),
        (["Qs", "Qh"], "QQ"),
        (["9h", "10h"], "T9s"),
        (["2c", "7d"], "72o"),
    ],
)
def test_hand_label(hole, label):
    assert cards.hand_label(hole) == label


def test_169_labels_and_round_trip():
    labels = cards.all_labels()
    assert len(labels) == len(set(labels)) == 169
    assert all(cards.hand_label(cards.example_hole(label)) == label for label in labels)


def test_unseen():
    left = cards.unseen(["Ah", "Kd"], ["2c", "3c", "4c"])
    assert len(left) == 47 and "Ah" not in left and "2c" not in left


def test_to_eval7():
    eval7 = pytest.importorskip("eval7")
    assert cards.to_eval7("10h") == eval7.Card("Th")
