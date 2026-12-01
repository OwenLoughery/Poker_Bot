"""Flop, turn and river advice: draws, outs, and fold / check / call / bet / raise. Owner: Teammate C.

STUB: find_draws and postflop_advice return placeholder answers so the engine works end to end now.
Replace them with real versions, then set IS_STUB = False.

Real version:
- find_draws: try each card in cards.unseen() as the next board card, keep the ones that move your hand into
  a better category (evaluate.hand_type), then name the pattern: flush draw, open-ended straight draw,
  gutshot, improving to two pair or trips. Empty on the river.
- postflop_advice, with fair share = 1 / (opponents + 1):
    facing a bet (to_call > 0):
      fold  if win < needed
      raise if win >= needed + RAISE_MARGIN and win >= RAISE_SHARE * fair share
      call  otherwise
    no bet (to_call == 0):
      bet   if win >= BET_SHARE * fair share
      check otherwise
  The reason always shows the numbers, e.g. "Call: you need 20%, you have 31% against 2 opponents".
Tests to add: a flush draw has 9 outs, an open-ended straight draw 8; every advice branch,
exactly breaking even, and to_call == 0.
"""

IS_STUB = True

# Starting values to tune with the worked examples; they're guesses, not established numbers.
RAISE_MARGIN = 0.15
RAISE_SHARE = 1.5
BET_SHARE = 1.3


def find_draws(hole, board):
    """(['Ah', '5h'], ['Kh', '9h', '2c']) -> [Draw('Flush draw', 9, [...])]. STUB: always no draws."""
    return []


def postflop_advice(win, needed, opponents, to_call):
    """(0.31, 0.20, 2, 20) -> ('call', 'Call: you need 20%, you have 31% against 2 opponents').
    Returns one of contract.ACTIONS and a one-line reason. STUB: check when there's no bet, otherwise call."""
    if to_call == 0:
        return "check", "Placeholder: postflop advice isn't written yet."
    return (
        "call",
        f"Placeholder: postflop advice isn't written yet (you need {needed:.0%}, you have {win:.0%}).",
    )
