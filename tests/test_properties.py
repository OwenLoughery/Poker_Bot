"""Rules every answer must follow, checked on thousands of random situations.

These don't say what the right poker play is; they catch contradictions, like raising to less than the
bet you face or folding when calling is free. A fixed seed makes any failure repeatable: the failing
situation is printed, so it can be copied into a normal test.
"""

import random

import pytest
from poker import HandState, analyze, engine, equity, postflop, preflop
from poker.cards import DECK, unseen
from poker.contract import ACTIONS, MAX_OPPONENTS

SEED = 4620
SITUATIONS = 300
ADVICE_CHECKS = 5000
RANK = {"fold": 0, "call": 1, "raise": 2, "check": 0, "bet": 1}


@pytest.fixture
def fast_equity(monkeypatch):
    # Fewer samples than the app uses: these tests check the logic, not the precision
    real = equity.equity
    monkeypatch.setattr(
        equity, "equity", lambda *a, **k: real(*a, **{"samples": 300, **k})
    )
    engine._equity.cache_clear()
    yield
    engine._equity.cache_clear()


def random_situation(rng):
    table_size = rng.randint(2, 9)
    cards = rng.sample(DECK, 7)
    board = cards[2 : 2 + rng.choice([0, 3, 4, 5])]
    position = rng.choice(preflop.POSITIONS[table_size])
    players_in = rng.randint(2, table_size)
    big_blind = rng.choice([1, 2, 5, 10])
    state = HandState(
        hole=cards[:2],
        board=board,
        table_size=table_size,
        position=position,
        players_in=players_in,
        raised_before=not board and rng.random() < 0.3,
        big_blind=big_blind,
        strong_opponents=rng.randint(0, players_in - 1) if rng.random() < 0.3 else 0,
    )
    if rng.random() < 0.8:
        state.opponents_now = rng.randint(1, players_in - 1)
        state.strong_opponents = min(state.strong_opponents, state.opponents_now)
        state.pot = round(rng.uniform(1.5, 60) * big_blind, 2)
        if board:
            state.to_call = rng.choice([0, round(rng.uniform(0.2, 1.5) * state.pot, 2)])
        else:
            posted = preflop.BLINDS_POSTED.get(position, 0) * big_blind
            call_the_blind = big_blind - posted
            state.to_call = rng.choice(
                [call_the_blind, round(rng.uniform(2, 12) * big_blind - posted, 2)]
            )
    return state


def broken_rules(state, result):
    broken = []
    your_turn = state.opponents_now is not None
    if (
        result.street
        != ["preflop", "flop", "turn", "river"][[0, 3, 4, 5].index(len(state.board))]
    ):
        broken.append("wrong street")
    if your_turn != (result.action is not None):
        broken.append("an action only at your turn")
    if result.action and result.action not in ACTIONS:
        broken.append("unknown action")
    if your_turn and state.to_call == 0 and result.action in ("fold", "call"):
        broken.append(f"{result.action} when nothing to call")
    if your_turn and state.to_call > 0 and result.action in ("check", "bet"):
        broken.append(f"{result.action} when facing a bet")
    if result.action in ("raise", "bet"):
        if result.raise_to is None:
            broken.append(f"{result.action} without a size")
        elif result.raise_to <= state.to_call:
            broken.append(
                f"{result.action} to {result.raise_to}, not more than the {state.to_call} to call"
            )
    if your_turn:
        needed = state.to_call / (state.pot + state.to_call) if state.to_call else 0
        if abs(result.equity_needed - needed) > 1e-9:
            broken.append("equity needed doesn't match the pot odds")
        win = result.equity_by_opponents[state.opponents_now].win
        if (
            state.board
            and state.to_call
            and (result.action == "fold") != (win < needed)
        ):
            broken.append(f"{result.action} with {win:.1%} when {needed:.1%} is needed")
    table = result.equity_by_opponents
    if sorted(table) != list(range(1, min(state.players_in - 1, MAX_OPPONENTS) + 1)):
        broken.append("equity table has the wrong opponent counts")
    if any(not 0 <= e.win <= 1 for e in table.values()):
        broken.append("equity outside 0-1")
    if not state.strong_opponents and any(
        table[n + 1].win > table[n].win + 0.08 for n in list(table)[:-1]
    ):
        broken.append("equity rose with more opponents")
    if (result.hand_name is None) != (not state.board):
        broken.append("hand name only after the flop")
    if result.draws and len(state.board) not in (3, 4):
        broken.append("draws outside the flop and turn")
    for draw in result.draws:
        if len(draw.cards) != draw.outs or not set(draw.cards) <= set(
            unseen(state.hole, state.board)
        ):
            broken.append(f"{draw.name} outs aren't unseen cards")
    return broken


def test_random_situations_follow_the_rules(fast_equity):
    rng = random.Random(SEED)
    failures = []
    for _ in range(SITUATIONS):
        state = random_situation(rng)
        result = analyze(state)
        for rule in broken_rules(state, result):
            failures.append(
                f"{rule}\n    {state}\n    -> {result.action}: {result.reason}"
            )
    assert not failures, f"{len(failures)} broken rules, e.g.:\n" + "\n".join(
        failures[:5]
    )


def test_more_equity_or_a_better_price_never_means_a_weaker_action():
    rng = random.Random(SEED)
    for _ in range(ADVICE_CHECKS):
        opponents = rng.randint(1, MAX_OPPONENTS)
        to_call = rng.choice([0, rng.uniform(1, 50)])
        needed = 0 if to_call == 0 else rng.uniform(0.05, 0.6)
        low, high = sorted(rng.random() for _ in range(2))
        weaker = postflop.postflop_advice(low, needed, opponents, to_call)[0]
        stronger = postflop.postflop_advice(high, needed, opponents, to_call)[0]
        assert RANK[stronger] >= RANK[weaker], (low, high, needed, opponents, to_call)
        if to_call:
            cheaper = postflop.postflop_advice(
                low, needed * rng.random(), opponents, to_call
            )[0]
            assert RANK[cheaper] >= RANK[weaker], (low, needed, opponents, to_call)


def test_the_best_possible_hand_never_folds(fast_equity):
    state = HandState(
        hole=["As", "Ks"],
        board=["Qs", "Js", "10s", "2d", "3c"],
        table_size=6,
        position="CO",
        players_in=4,
        opponents_now=3,
        pot=40,
        to_call=30,
        big_blind=2,
    )
    result = analyze(state)
    assert result.equity_by_opponents[3].win == 1.0
    assert result.action == "raise"
