"""Ranks a hand and names it. Owner: Teammate A.

Hand rank and category come from eval7. The readable name is based on the
best five-card combination, including the two cards or board cards that matter
for pairs, two-pair, trips, straights, flushes and kickers.
"""

import itertools

from poker import cards
from poker.contract import InvalidHand

IS_STUB = False

RANK_NAMES = {
    "A": "aces", "K": "kings", "Q": "queens", "J": "jacks",
    "10": "tens", "9": "nines", "8": "eights", "7": "sevens",
    "6": "sixes", "5": "fives", "4": "fours", "3": "threes",
    "2": "twos",
}


def _check_cards(cards_):
    cards_ = list(cards_)
    if not 5 <= len(cards_) <= 7:
        raise InvalidHand(f"A poker hand needs 5 to 7 cards, not {len(cards_)}.")
    from collections import Counter
    bad = [c for c in cards_ if c not in cards.DECK]
    if bad:
        raise InvalidHand(f"'{bad[0]}' isn't a card name. Use rank then suit, like Ah or 10h.")
    repeated = [c for c, n in Counter(cards_).items() if n > 1]
    if repeated:
        raise InvalidHand(f"{', '.join(repeated)} appears more than once.")
    return cards_


def hand_rank(cards_):
    """5 to 7 card names -> eval7 rank; higher beats lower."""
    cards_ = _check_cards(cards_)
    import eval7
    return eval7.evaluate([cards.to_eval7(card) for card in cards_])


def hand_type(cards_):
    """5 to 7 card names -> eval7 hand category."""
    cards_ = _check_cards(cards_)
    import eval7
    rank = eval7.evaluate([cards.to_eval7(card) for card in cards_])
    return eval7.handtype(rank)


def _best_five(cards_):
    cards_ = _check_cards(cards_)
    import eval7
    combinations = list(itertools.combinations(cards_, 5))
    return max(combinations, key=lambda combo: eval7.evaluate([
        cards.to_eval7(card) for card in combo
    ]))


def _rank(card):
    return card[:-1]


def _best_name(cards_):
    import eval7
    best = _best_five(cards_)
    rank = eval7.evaluate([cards.to_eval7(card) for card in best])
    category = eval7.handtype(rank)
    ranks = [_rank(card) for card in best]
    counts = {rank_name: ranks.count(rank_name) for rank_name in set(ranks)}

    if category == "Straight Flush":
        values = sorted((cards.LABEL_RANKS.index("T" if r == "10" else r) for r in set(ranks)), reverse=False)
        high = "A" if values == [0, 1, 2, 3, 12] else None
        if high:
            return "Straight flush, five high"
        ordered = sorted(set(ranks), key=lambda r: cards.RANKS.index(r))
        return f"Straight flush, {('ace' if ordered[0] == 'A' else ordered[0].lower())} high"
    if category == "Quads":
        four = next(r for r, count in counts.items() if count == 4)
        return f"Quads, {RANK_NAMES[four]}"
    if category == "Full House":
        three = next(r for r, count in counts.items() if count == 3)
        pair = next(r for r, count in counts.items() if count == 2)
        return f"Full house, {RANK_NAMES[three]} full of {RANK_NAMES[pair]}"
    if category == "Flush":
        high = sorted(set(ranks), key=lambda r: cards.RANKS.index(r))[0]
        return f"Flush, {('ace' if high == 'A' else high.lower())} high"
    if category == "Straight":
        unique = set(ranks)
        wheel = {"A", "2", "3", "4", "5"}
        if unique == wheel:
            return "Straight, five high"
        high = sorted(unique, key=lambda r: cards.RANKS.index(r))[0]
        return f"Straight, {('ace' if high == 'A' else high.lower())} high"
    if category == "Trips":
        three = next(r for r, count in counts.items() if count == 3)
        return f"Trips, {RANK_NAMES[three]}"
    if category == "Two Pair":
        pairs = sorted((r for r, count in counts.items() if count == 2), key=lambda r: cards.RANKS.index(r))
        return f"Two pair, {RANK_NAMES[pairs[0]]} and {RANK_NAMES[pairs[1]]}"
    if category == "Pair":
        pair = next(r for r, count in counts.items() if count == 2)
        return f"Pair of {RANK_NAMES[pair]}"
    high = sorted(set(ranks), key=lambda r: cards.RANKS.index(r))[0]
    return f"High card, {('ace' if high == 'A' else high.lower())}"


def hand_name(hole, board):
    """Return a readable name for the player's best hand on a flop, turn or river."""
    import eval7
    cards_ = [*hole, *board]
    if len(board) not in (3, 4, 5):
        raise InvalidHand("Hand name is available on the flop, turn or river.")
    cards.validate(hole, board)
    return _best_name(cards_)
