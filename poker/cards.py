"""Card names, input checks and starting-hand labels. Owner: Teammate A.

This is the only file that knows eval7's card format ("Th" for the ten of hearts); everything else uses our
names ("10h"), the same as the cards.csv files and the model's class names.
"""

from collections import Counter

from poker.contract import InvalidHand

# high to low
RANKS = ["A", "K", "Q", "J", "10", "9", "8", "7", "6", "5", "4", "3", "2"]
SUITS = ["s", "h", "d", "c"]
DECK = [rank + suit for suit in SUITS for rank in RANKS]
LABEL_RANKS = "AKQJT98765432"  # starting-hand labels use the standard T for ten ("ATs"), like published charts
BOARD_SIZES = {0: "preflop", 3: "flop", 4: "turn", 5: "river"}


def rank(card):
    return card[:-1]


def suit(card):
    return card[-1]


def to_eval7(card):
    """'10h' -> eval7.Card('Th'). eval7 is imported here so the rest of this file works without it."""
    import eval7

    return eval7.Card(("T" if rank(card) == "10" else rank(card)) + suit(card))


def validate(hole, board):
    """Raise InvalidHand unless there are exactly 2 hole cards, a 0/3/4/5-card board, real names and no repeats."""
    if len(hole) != 2:
        raise InvalidHand(f"You need exactly 2 cards in your hand, not {len(hole)}.")
    if len(board) not in BOARD_SIZES:
        raise InvalidHand(f"The board needs 0, 3, 4 or 5 cards, not {len(board)}.")
    for card in [*hole, *board]:
        if card not in DECK:
            raise InvalidHand(
                f"'{card}' isn't a card name. Use rank then suit, like Ah or 10h."
            )
    repeated = [card for card, n in Counter([*hole, *board]).items() if n > 1]
    if repeated:
        raise InvalidHand(f"{', '.join(repeated)} appears more than once.")


def street(board):
    """[] -> 'preflop', 3 cards -> 'flop', 4 -> 'turn', 5 -> 'river'."""
    if len(board) not in BOARD_SIZES:
        raise InvalidHand(f"The board needs 0, 3, 4 or 5 cards, not {len(board)}.")
    return BOARD_SIZES[len(board)]


def hand_label(hole):
    """['Ah', 'Kd'] -> 'AKo', ['Qs', 'Qh'] -> 'QQ', ['9h', '10h'] -> 'T9s'. Higher rank always comes first."""
    letters = sorted(
        ("T" if rank(c) == "10" else rank(c) for c in hole), key=LABEL_RANKS.index
    )
    if letters[0] == letters[1]:
        return letters[0] * 2
    return letters[0] + letters[1] + ("s" if suit(hole[0]) == suit(hole[1]) else "o")


def all_labels():
    """The 169 distinct starting hands: 13 pairs, 78 suited, 78 offsuit."""
    labels = []
    for i, high in enumerate(LABEL_RANKS):
        for low in LABEL_RANKS[i:]:
            labels += (
                [high * 2] if high == low else [high + low + "s", high + low + "o"]
            )
    return labels


def example_hole(label):
    """One pair of real cards for a label: 'AKs' -> ['Ah', 'Kh'], 'AKo' -> ['Ah', 'Kd'], 'QQ' -> ['Qh', 'Qd']."""
    if label not in all_labels():
        raise InvalidHand(f"'{label}' isn't a starting-hand label like AKo, QQ or T9s.")
    high, low = ("10" if r == "T" else r for r in label[:2])
    return [high + "h", low + ("h" if label.endswith("s") else "d")]


def unseen(hole, board):
    """Every card not in your hand or on the board, in DECK order."""
    seen = set(hole) | set(board)
    return [card for card in DECK if card not in seen]
