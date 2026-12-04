"""analyze(): the one function the app calls. Owner: Teammate A.

It checks the input, works out the street, and calls the other files; it never decides anything itself.
The app calls it twice per street:
  1. when the street's cards are read, with opponents_now / pot / to_call left as None -> the equity table
  2. at your turn, with those three filled in -> pot odds and the suggested action
Equity is cached, so the second call is instant.
"""

from functools import lru_cache

from poker import cards, equity, evaluate, odds, postflop, preflop, ranges
from poker.contract import MAX_OPPONENTS, Analysis, InvalidHand

RANDOM_HANDS_WARNING = "Equity assumes opponents hold random hands; players who stay in usually hold stronger ones."
STRONG_HANDS_WARNING = (
    "Equity deals the {n} opponent{s} who showed strength only hands from a tight raising range "
    "(PokerSkill's UTG range, top {share:.0%}); everyone else holds random hands."
)


@lru_cache(maxsize=512)
def _equity(hole, board, opponents, strong=0):
    return equity.equity(list(hole), list(board), opponents, strong=strong)


def _equity_table(state, max_opponents):
    """{1: Equity, 2: ...}; the strong opponents count against the first opponents in each row."""
    key = (tuple(state.hole), tuple(state.board))
    return {
        n: _equity(*key, n, min(state.strong_opponents, n))
        for n in range(1, max_opponents + 1)
    }


def _check_numbers(state):
    if not 2 <= state.table_size <= 9:
        raise InvalidHand(
            f"Table size must be between 2 and 9, not {state.table_size}."
        )
    if state.position not in preflop.POSITIONS[state.table_size]:
        seats = ", ".join(preflop.POSITIONS[state.table_size])
        raise InvalidHand(
            f"'{state.position}' isn't a seat at a {state.table_size}-player table ({seats})."
        )
    if not 2 <= state.players_in <= state.table_size:
        raise InvalidHand(
            f"Players in must be between 2 and {state.table_size}, not {state.players_in}."
        )
    if state.opponents_now is not None:
        if not 1 <= state.opponents_now <= state.players_in - 1:
            raise InvalidHand(
                f"Opponents now must be between 1 and {state.players_in - 1}."
            )
        if state.pot is None or state.to_call is None:
            raise InvalidHand(
                "At your turn, enter the pot and the amount to call (0 if nobody bet)."
            )
    for name in ("pot", "to_call"):
        value = getattr(state, name)
        if value is not None and value < 0:
            raise InvalidHand(f"{name} can't be negative.")
    if state.big_blind is not None and state.big_blind <= 0:
        raise InvalidHand("The big blind must be more than 0.")
    strong = state.strong_opponents
    most = state.players_in - 1 if state.opponents_now is None else state.opponents_now
    if (
        isinstance(strong, bool)
        or not isinstance(strong, int)
        or not 0 <= strong <= most
    ):
        raise InvalidHand(
            f"Opponents who showed strength must be between 0 and {most}, not {strong}."
        )


def analyze(state):
    """HandState -> Analysis. Raises InvalidHand on bad input."""
    cards.validate(state.hole, state.board)
    _check_numbers(state)

    result = Analysis(
        street=cards.street(state.board), hand_label=cards.hand_label(state.hole)
    )
    max_opponents = min(state.players_in - 1, MAX_OPPONENTS)
    your_turn = state.opponents_now is not None

    if result.street == "preflop":
        action, reason, table, raise_to, raise_to_bb = preflop.preflop_advice(
            state, result.hand_label, max_opponents
        )
        result.chart_action = action
        # The saved preflop table assumes random opponents, so compute it live when someone showed strength
        result.equity_by_opponents = (
            _equity_table(state, max_opponents) if state.strong_opponents else table
        )
        if your_turn:
            result.action, result.reason = action, reason
            result.raise_to, result.raise_to_bb = raise_to, raise_to_bb
    else:
        result.hand_name = evaluate.hand_name(state.hole, state.board)
        if result.street != "river":
            result.draws = postflop.find_draws(state.hole, state.board)
        result.equity_by_opponents = _equity_table(state, max_opponents)

    if state.pot is not None and state.to_call is not None:
        result.equity_needed = odds.equity_needed(state.pot, state.to_call)
        if your_turn:
            win = result.equity_by_opponents[state.opponents_now].win
            result.ev_call = odds.ev_call(win, state.pot, state.to_call)
            if result.street != "preflop":
                result.action, result.reason = postflop.postflop_advice(
                    win,
                    result.equity_needed,
                    state.opponents_now,
                    state.to_call,
                    big_blind=state.big_blind,
                    pot=state.pot,
                )
                if result.action == "raise":
                    result.raise_to, result.raise_to_bb = postflop.raise_size(
                        state.to_call, state.big_blind
                    )
                elif result.action == "bet":
                    result.raise_to, result.raise_to_bb = postflop.bet_size(
                        state.pot, state.big_blind
                    )

    if state.strong_opponents:
        n = state.strong_opponents
        result.warnings.append(
            STRONG_HANDS_WARNING.format(
                n=n, s="" if n == 1 else "s", share=ranges.strong_share()
            )
        )
    else:
        result.warnings.append(RANDOM_HANDS_WARNING)
    stubs = [
        m.__name__.split(".")[-1]
        for m in (evaluate, equity, preflop, postflop)
        if m.IS_STUB
    ]
    if stubs:
        result.warnings.append(f"Placeholder results from: {', '.join(stubs)}.")
    return result
