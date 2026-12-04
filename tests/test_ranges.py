"""Tests for poker/ranges.py: the hands an opponent who showed strength can hold. Owner: Teammate B."""

from poker import cards, preflop, ranges


def test_label_combos_counts_and_suits():
    assert len(ranges.label_combos("QQ")) == 6
    assert ranges.label_combos("AKs") == [("A" + s, "K" + s) for s in cards.SUITS]
    offsuit = ranges.label_combos("T9o")
    assert len(offsuit) == 12 and all(a[-1] != b[-1] for a, b in offsuit)
    assert offsuit[0][0].startswith("10")


def test_strong_range_is_pokerskills_utg_range():
    combos = ranges.strong_combos()
    assert len(combos) == len(set(combos)) == 190
    assert all(a in cards.DECK and b in cards.DECK and a != b for a, b in combos)
    utg_labels = preflop.load_chart()[ranges.STRONG_RANGE_CHART][0]
    assert {cards.hand_label(list(c)) for c in combos} == utg_labels
    assert round(ranges.strong_share(), 3) == 0.143
