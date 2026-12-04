"""The shapes of data passed between the poker files: the contract the whole team agreed on.

Change this file only after the whole team agrees, because every other file depends on it.

Shared rules:
- Card names are text: rank then suit, ranks A K Q J 10 9 8 7 6 5 4 3 2, suits s h d c (e.g. "Ah", "10h").
  Only cards.py converts them to eval7's format.
- "pot" is everything in the middle before you act, including bets made this street.
  Example: the pot was 60 and an opponent bets 20, so pot = 80 and to_call = 20.
- Equity is the chance of winning, with ties counted as half a win, as a decimal from 0 to 1.
- Bad input raises InvalidHand with a plain message the app can show as is.
"""

from __future__ import annotations

from dataclasses import dataclass, field

ACTIONS = ("fold", "check", "call", "bet", "raise")
STREETS = ("preflop", "flop", "turn", "river")
MAX_OPPONENTS = 8  # equity tables cover 1 to 8 opponents (a 9-player table)


class InvalidHand(ValueError):
    """Bad input, e.g. a card that appears twice. The message is shown to the player as is."""


@dataclass
class HandState:
    """Everything the engine needs about one hand at one moment. Fields after `players_in` are filled at your turn."""

    hole: list[str]  # your 2 cards, e.g. ["Ah", "Kd"]
    board: list[str]  # 0, 3, 4 or 5 board cards, e.g. ["7c", "8c", "2h"]
    table_size: int  # players dealt in, 2 to 9
    position: str  # your seat, one of preflop.POSITIONS[table_size], e.g. "CO"
    players_in: int  # players who started this street, including you
    # opponents still in at your turn; None until your turn
    opponents_now: int | None = None
    raised_before: bool = False  # preflop only: did anyone raise before you?
    pot: float | None = None  # see the pot rule above; None until your turn
    to_call: float | None = None  # 0 if nobody bet; None until your turn
    # the big blind in chips; entered once per game; without it raise sizes are given in big blinds only
    big_blind: float | None = None
    # opponents who showed strength this hand (raised or bet big); equity deals them only strong hands
    # (see ranges.py) instead of random ones. 0 = everyone random
    strong_opponents: int = 0


@dataclass(frozen=True)
class Equity:
    """Chance of winning, e.g. Equity(0.41, 0.004) = 41% +- 0.4%."""

    win: float
    margin: float


@dataclass
class Draw:
    """A way the next card could improve your hand, e.g. Draw("Flush draw", 9, ["2c", "3c", ...])."""

    name: str
    outs: int
    cards: list[str] = field(default_factory=list)


@dataclass
class Analysis:
    """What analyze() returns. Fields stay None (or empty) until they apply; see the notes on each line."""

    street: str  # always: "preflop", "flop", "turn" or "river"
    hand_label: str  # always: starting-hand label, e.g. "AKo", "QQ", "T9s"
    hand_name: str | None = None  # flop, turn, river: e.g. "Two pair, kings and sixes"
    draws: list[Draw] = field(default_factory=list)  # flop and turn
    # always: one entry per opponent count, 1 up to players_in - 1
    equity_by_opponents: dict[int, Equity] = field(default_factory=dict)
    chart_action: str | None = None  # preflop: what the starting-hand chart says
    equity_needed: float | None = None  # once pot and to_call are entered
    ev_call: float | None = None  # once pot and to_call are entered
    action: str | None = None  # at your turn: one of ACTIONS
    # at your turn, when action is "raise" or "bet": the total to put in (for a raise, not the extra on top),
    # in chips and in big blinds; either is None when it can't be worked out (e.g. chips without a big_blind)
    raise_to: float | None = None
    raise_to_bb: float | None = None
    # at your turn: e.g. "Call: you need 20%, you have 31% against 2 opponents"
    reason: str | None = None
    # e.g. the random-hands assumption
    warnings: list[str] = field(default_factory=list)
