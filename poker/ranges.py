"""Hands an opponent who showed strength is likely to hold. Owner: Teammate B; used by equity.py.

A player who raised or bet big usually holds a strong hand, so treating them as holding any two cards makes
your equity look too high. equity.py instead deals those opponents hands only from the strong range:
PokerSkill's UTG opening range (22+, ATs+, A5s-A2s, KTs+, QTs+, JTs, T9s, 98s, AJo+, KQo), the tightest
published raising range in data/preflop_chart.csv at 14.3% of starting hands (190 card combinations).
Every combination in the range is equally likely.
"""

from functools import cache

from poker import cards, preflop

# which chart range a player who showed strength is dealt from
STRONG_RANGE_CHART = ("UTG", "raise")


def label_combos(label):
    """Every 2-card combination for a starting-hand label: 'QQ' -> 6, 'AKs' -> 4, 'AKo' -> 12."""
    high, low = ("10" if r == "T" else r for r in label[:2])
    if high == low:
        return [
            (high + s1, high + s2)
            for i, s1 in enumerate(cards.SUITS)
            for s2 in cards.SUITS[i + 1 :]
        ]
    if label.endswith("s"):
        return [(high + s, low + s) for s in cards.SUITS]
    return [
        (high + s1, low + s2) for s1 in cards.SUITS for s2 in cards.SUITS if s1 != s2
    ]


@cache
def strong_combos():
    """All 190 combinations a strong opponent can hold, e.g. ('Ah', 'Kh'), as a tuple."""
    labels, _ = preflop.load_chart()[STRONG_RANGE_CHART]
    return tuple(combo for label in sorted(labels) for combo in label_combos(label))


def strong_share():
    """Share of all starting hands in the strong range: 190 / 1326 = 0.143."""
    return len(strong_combos()) / preflop.TOTAL_COMBOS
