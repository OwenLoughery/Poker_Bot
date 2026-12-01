"""Ranks a hand and names it. Owner: Teammate A.

STUB: the functions below return correctly shaped placeholder answers so other files can be built and tested now.
Replace them with real versions using eval7, then set IS_STUB = False.

Real version, roughly:
- hand_rank: eval7.evaluate([cards.to_eval7(c) for c in cards_]) (higher is better).
- hand_type: eval7.handtype(rank) gives the category, e.g. "Two Pair".
- hand_name: the category plus which ranks make it, e.g. "Two pair, kings and sixes".
Tests to add: the A-2-3-4-5 straight, a kicker deciding a tie, the board being the best hand,
a flush beating a straight.
"""

IS_STUB = True


def hand_rank(cards_):
    """5 to 7 cards -> a number where higher beats lower. STUB: always 0."""
    return 0


def hand_type(cards_):
    """5 to 7 cards -> category: 'High Card', 'Pair', 'Two Pair', 'Trips', 'Straight', 'Flush', 'Full House',
    'Quads' or 'Straight Flush' (eval7's names). STUB: always 'High Card'."""
    return "High Card"


def hand_name(hole, board):
    """Your best hand as a readable name, e.g. 'Two pair, kings and sixes' or 'Flush, ace high'.
    Only used once there's a board. STUB: a placeholder name."""
    return "Placeholder hand name"
