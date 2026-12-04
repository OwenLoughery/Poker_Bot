"""Tests for poker/postflop.py. Owner: Teammate C."""

import pytest
from poker import HandState, analyze, cards, postflop
from poker.contract import Draw, InvalidHand


def test_flush_draw():
    hole, board = ["Ah", "5h"], ["Kh", "9h", "2c"]
    expected = [card for card in cards.unseen(hole, board) if card.endswith("h")]
    assert postflop.find_draws(hole, board) == [Draw("Flush draw", 9, expected)]


@pytest.mark.parametrize(
    ("hole", "board", "name", "out_ranks"),
    [
        (["8h", "9c"], ["7d", "10s", "2c"], "Open-ended straight draw", {"6", "J"}),
        (["3h", "4c"], ["2d", "5s", "Qh"], "Open-ended straight draw", {"A", "6"}),
        (["8h", "9c"], ["6d", "10s", "2c"], "Gutshot", {"7"}),
        (["Ah", "Kc"], ["Qd", "Js", "2c"], "Single-ended straight draw", {"10"}),
        (["Jh", "9c"], ["7d", "5s", "8c"], "Double gutshot", {"6", "10"}),
    ],
)
def test_straight_draws(hole, board, name, out_ranks):
    expected = [card for card in cards.DECK if cards.rank(card) in out_ranks]
    assert postflop.find_draws(hole, board) == [
        Draw(name, len(out_ranks) * 4, expected)
    ]


def test_combination_draw_counts_shared_outs_in_both_draws():
    draws = postflop.find_draws(["8h", "9h"], ["7h", "10s", "2h"])
    by_name = {draw.name: draw for draw in draws}
    flush = by_name["Flush draw"]
    straight = by_name["Open-ended straight draw"]
    assert (flush.outs, straight.outs) == (9, 8)
    assert set(flush.cards) & set(straight.cards) == {"6h", "Jh"}


def test_pair_can_improve_to_two_pair_or_trips():
    hole, board = ["Ah", "Ad"], ["7c", "9s", "2d"]
    by_name = {draw.name: draw for draw in postflop.find_draws(hole, board)}
    two_pair_outs = [
        card
        for card in cards.unseen(hole, board)
        if cards.rank(card) in {"7", "9", "2"}
    ]
    assert by_name == {
        "Improving to two pair": Draw("Improving to two pair", 9, two_pair_outs),
        "Improving to trips": Draw("Improving to trips", 2, ["As", "Ac"]),
    }


def test_turn_straight_out_must_beat_a_shared_straight():
    board = ["4c", "5d", "6h", "7c"]
    assert not postflop.find_draws(["Ah", "Kd"], board)
    assert postflop.find_draws(["9h", "Kd"], board) == [
        Draw("Gutshot", 4, ["8s", "8h", "8d", "8c"])
    ]


def test_turn_board_flush_is_shared():
    board = ["2h", "4h", "7h", "9h"]
    assert not postflop.find_draws(["As", "Kd"], board)


def test_turn_flush_draw_with_one_suited_hole_card():
    hole, board = ["Ah", "Kd"], ["2h", "4h", "7h", "9c"]
    expected = [card for card in cards.unseen(hole, board) if card.endswith("h")]
    assert postflop.find_draws(hole, board) == [Draw("Flush draw", 9, expected)]


def test_made_hands_can_still_upgrade():
    draws = postflop.find_draws(["Ah", "Ad"], ["As", "9s", "2d"])
    assert {draw.name: draw.outs for draw in draws} == {
        "Improving to a full house": 6,
        "Improving to quads": 1,
    }
    assert postflop.find_draws(["6h", "7h"], ["8h", "9h", "Qh"]) == [
        Draw("Straight flush draw", 2, ["10h", "5h"])
    ]


def test_no_draws_before_the_flop():
    assert postflop.find_draws(["Ah", "5h"], []) == []


def test_no_draws_on_the_river():
    assert postflop.find_draws(["Ah", "5h"], ["Kh", "9h", "2c", "3d", "Js"]) == []


def test_duplicate_card_rejected():
    with pytest.raises(InvalidHand, match="Ah appears more than once"):
        postflop.find_draws(["Ah", "5h"], ["Ah", "9h", "2c"])


@pytest.mark.parametrize(
    ("win", "needed", "opponents", "to_call", "expected"),
    [
        (0.10, 0.20, 2, 20, "fold"),
        (0.31, 0.20, 2, 20, "call"),
        (0.20, 0.20, 2, 20, "call"),  # Exactly breaks even.
        (0.49, 0.20, 2, 20, "call"),  # Meets the margin alone.
        (0.50, 0.20, 2, 20, "raise"),  # Exactly meets fair-share threshold.
        (0.59, 0.45, 2, 20, "call"),  # Meets the fair-share threshold alone.
        (0.60, 0.45, 2, 20, "raise"),  # Exactly meets the margin.
        (0.64, 0.0, 1, 0, "check"),
        (0.65, 0.0, 1, 0, "bet"),  # Exactly meets betting threshold.
        (0.50, 0.0, 2, 0, "bet"),
    ],
)
def test_advice(win, needed, opponents, to_call, expected):
    action, reason = postflop.postflop_advice(win, needed, opponents, to_call)
    assert action == expected
    assert reason.startswith(action.capitalize()) and f"{win:.1%}" in reason
    assert f"against {opponents} opponent" in reason
    assert reason.startswith("Raise to") == (expected == "raise")


@pytest.mark.parametrize(
    ("to_call", "big_blind", "size", "extra"),
    [
        (20, None, "60 chips", "40"),
        (20, 2, "30 BB (60 chips)", "40"),
        (8.75, 2, "13.12 BB (26.25 chips)", "17.5"),
    ],
)
def test_raise_reason_shows_total_and_amount_above_the_call(
    to_call, big_blind, size, extra
):
    action, reason = postflop.postflop_advice(0.8, 0.2, 2, to_call, big_blind)

    assert action == "raise"
    assert reason.startswith(f"Raise to {size}. That's {extra} chips above the call.")


def test_analyze_flop_returns_draws_and_advice_from_computed_equity():
    result = analyze(
        HandState(
            hole=["Ah", "5h"],
            board=["Kh", "9h", "2c"],
            table_size=6,
            position="CO",
            players_in=4,
            opponents_now=2,
            pot=80,
            to_call=20,
            big_blind=2,
        )
    )

    assert result.hand_name == "High card, ace"
    assert [(draw.name, draw.outs) for draw in result.draws] == [("Flush draw", 9)]
    assert sorted(result.equity_by_opponents) == [1, 2, 3]
    equity = result.equity_by_opponents[2].win
    assert equity == pytest.approx(0.53, abs=0.02)
    assert result.equity_needed == pytest.approx(0.20)
    assert result.action == "raise"
    assert (result.raise_to, result.raise_to_bb) == (60, 30)
    assert result.reason.startswith("Raise to 30 BB (60 chips).")
    assert f"{equity:.1%} equity against 2 opponents" in result.reason


def test_outs_that_only_pair_the_board_dont_count():
    # A third 7 gives everyone trips, and a 2 gives everyone two pair; only an ace or king helps you.
    draws = postflop.find_draws(["Ah", "Kd"], ["7c", "7s", "2h"])
    hole_ranks = [
        c
        for c in cards.unseen(["Ah", "Kd"], ["7c", "7s", "2h"])
        if cards.rank(c) in {"A", "K"}
    ]
    assert draws == [Draw("Improving to two pair", 6, hole_ranks)]


def test_turn_card_that_trips_the_board_doesnt_count():
    assert not any(
        d.name == "Improving to trips"
        for d in postflop.find_draws(["Ah", "Kd"], ["7c", "7s", "2h", "9d"])
    )


def test_set_still_fills_up_when_the_board_pairs():
    draws = {
        d.name: d.outs for d in postflop.find_draws(["8h", "8d"], ["8c", "Ks", "2d"])
    }
    assert draws == {"Improving to a full house": 6, "Improving to quads": 1}


@pytest.mark.parametrize(
    ("pot", "big_blind", "size"),
    [
        (12, 2, (8.0, 4.0)),
        (12, None, (8.0, None)),
        (10, 2, (6.67, 3.33)),
        (None, 2, (None, None)),
    ],
)
def test_bet_size_is_two_thirds_of_the_pot(pot, big_blind, size):
    assert postflop.bet_size(pot, big_blind) == size


def test_bet_reason_shows_the_size():
    action, reason = postflop.postflop_advice(0.84, 0.0, 1, 0, big_blind=2, pot=12)
    assert action == "bet"
    assert reason.startswith("Bet 8 chips (4 BB), about 2/3 of the pot.")


def test_analyze_fills_in_the_bet_size():
    result = analyze(
        HandState(
            hole=["Ah", "Jd"],
            board=["Jc", "8s", "2d"],
            table_size=6,
            position="CO",
            players_in=2,
            opponents_now=1,
            pot=12,
            to_call=0,
            big_blind=2,
        )
    )
    assert (result.action, result.raise_to, result.raise_to_bb) == ("bet", 8.0, 4.0)
