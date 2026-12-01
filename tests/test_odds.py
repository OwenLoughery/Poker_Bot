"""Tests for poker/odds.py (real already). Owner: Teammate A."""

import pytest
from poker import odds


def test_equity_needed_uses_the_agreed_pot_rule():
    # pot was 60, opponent bets 20: pot = 80, to_call = 20 -> 20 / 100
    assert odds.equity_needed(80, 20) == pytest.approx(0.20)


def test_nothing_to_call_needs_nothing():
    assert odds.equity_needed(80, 0) == 0


def test_ev_call():
    assert odds.ev_call(0.31, 80, 20) == pytest.approx(11.0)
    # breaking even exactly at the needed equity
    assert odds.ev_call(odds.equity_needed(80, 20), 80, 20) == pytest.approx(0)
