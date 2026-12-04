"""Postflop draws, outs, and recommendations. Owner: Teammate C."""

from collections import Counter, defaultdict

from poker import cards, evaluate
from poker.contract import Draw

IS_STUB = False

# Starting thresholds from the engine plan, to tune with worked examples.
RAISE_MARGIN = 0.15
RAISE_SHARE = 1.5
BET_SHARE = 1.3

# Match the preflop baseline when sizing from the wager faced.
RAISE_SIZE_MULTIPLIER = 3
# Bets with nothing to call: about two-thirds of the pot, a common rule of thumb (our choice, not from a chart).
BET_POT_FRACTION = 2 / 3

_HAND_TYPES = (
    "High Card",
    "Pair",
    "Two Pair",
    "Trips",
    "Straight",
    "Flush",
    "Full House",
    "Quads",
    "Straight Flush",
)
_UPGRADE_NAMES = {
    "Two Pair": "Improving to two pair",
    "Trips": "Improving to trips",
    "Full House": "Improving to a full house",
    "Quads": "Improving to quads",
}

# Five-rank windows ordered from the wheel to Broadway.
_STRAIGHT_RANKS = ("A", *reversed(cards.RANKS))
_STRAIGHTS = tuple(frozenset(_STRAIGHT_RANKS[i : i + 5]) for i in range(10))


_PAIRED_TYPES = ("Pair", "Two Pair", "Trips", "Full House", "Quads")


def _paired_strength(cards_):
    """Strength of the pairs alone in 4 or 5 cards, e.g. 7 7 2 7 -> Trips. Straights and flushes are ignored,
    since this only checks whether a pairing out helps the board as much as it helps you."""
    counts = sorted(
        Counter(cards.rank(card) for card in cards_).values(), reverse=True
    ) + [0]
    if counts[0] == 4:
        name = "Quads"
    elif counts[0] == 3:
        name = "Full House" if counts[1] >= 2 else "Trips"
    elif counts[0] == 2:
        name = "Two Pair" if counts[1] == 2 else "Pair"
    else:
        name = "High Card"
    return _HAND_TYPES.index(name)


def _straight_completions(known_ranks, board_ranks):
    """Map each out rank to the highest straight it completes above the board."""
    completions = {}
    for index, straight in enumerate(_STRAIGHTS):
        missing = straight - known_ranks
        if len(missing) == 1:
            (rank,) = missing
            completions[rank] = index
    return {
        rank: index
        for rank, index in completions.items()
        if not _STRAIGHTS[index] <= (board_ranks | {rank})
    }


def _straight_draw_name(out_cards, known_ranks, completions):
    out_ranks = {cards.rank(card) for card in out_cards}
    if len(out_ranks) == 1:
        (rank,) = out_ranks
        index = completions[rank]
        if rank in _STRAIGHT_RANKS[index + 1 : index + 4]:
            return "Gutshot"
        return "Single-ended straight draw"

    # Open-ended means both ranks complete the same four-card sequence.
    for lower, higher in zip(_STRAIGHTS, _STRAIGHTS[1:], strict=False):
        if (lower & higher) <= known_ranks and (lower ^ higher) <= out_ranks:
            return "Open-ended straight draw"
    return "Double gutshot"


def find_draws(hole, board):
    """Return flop or turn outs for straights, flushes, and upgrades to two pair or better."""
    cards.validate(hole, board)
    if len(board) not in (3, 4):
        return []

    known = [*hole, *board]
    current_type = evaluate.hand_type(known)
    current_strength = _HAND_TYPES.index(current_type)
    known_ranks = {cards.rank(card) for card in known}
    straight_completions = {}
    if current_strength < _HAND_TYPES.index("Straight"):
        straight_completions = _straight_completions(
            known_ranks,
            {cards.rank(card) for card in board},
        )

    outs = defaultdict(list)
    straight_outs = []
    for card in cards.unseen(hole, board):
        next_hand = [*known, card]
        next_type = evaluate.hand_type(next_hand)
        if _HAND_TYPES.index(next_type) <= current_strength:
            continue
        if len(board) == 4 and evaluate.hand_rank(next_hand) == evaluate.hand_rank(
            [*board, card]
        ):
            continue  # The completed board plays for everyone.
        if next_type in _PAIRED_TYPES and _HAND_TYPES.index(
            next_type
        ) <= _paired_strength([*board, card]):
            continue  # The card pairs the board, so everyone gets it, e.g. a third 7 on 7 7 2.

        # A card can complete both a straight and a flush.
        if cards.rank(card) in straight_completions:
            straight_outs.append(card)
        if next_type in ("Flush", "Straight Flush"):
            if current_strength < _HAND_TYPES.index("Flush"):
                outs["Flush draw"].append(card)
            else:
                outs["Straight flush draw"].append(card)
        elif next_type in _UPGRADE_NAMES:
            outs[_UPGRADE_NAMES[next_type]].append(card)

    if straight_outs:
        name = _straight_draw_name(straight_outs, known_ranks, straight_completions)
        outs[name] = straight_outs
    return [Draw(name, len(out_cards), out_cards) for name, out_cards in outs.items()]


def raise_size(to_call, big_blind=None):
    """Return a 3x raise target in chips and, when known, big blinds.

    The call amount represents the wager being faced on the player's first action.
    """
    chips = round(float(RAISE_SIZE_MULTIPLIER * to_call), 2)
    bb = round(chips / big_blind, 2) if big_blind else None
    return chips, bb


def bet_size(pot, big_blind=None):
    """Return a bet of BET_POT_FRACTION of the pot in chips and, when known, big blinds:
    pot 12, big blind 2 -> (8.0, 4.0). (None, None) without a pot."""
    if pot is None:
        return None, None
    chips = round(float(BET_POT_FRACTION * pot), 2)
    bb = round(chips / big_blind, 2) if big_blind else None
    return chips, bb


def postflop_advice(win, needed, opponents, to_call, big_blind=None, pot=None):
    """Apply the engine plan's thresholds to equity and return an action and reason."""
    fair_share = 1 / (opponents + 1)
    opponent_label = "opponent" if opponents == 1 else "opponents"
    equity = f"{win:.1%} equity against {opponents} {opponent_label}"

    if to_call == 0:
        bet_threshold = BET_SHARE * fair_share
        if win >= bet_threshold:
            chips, bb = bet_size(pot, big_blind)
            if chips is None:
                return "bet", f"Bet with {equity}. Betting needs {bet_threshold:.1%}."
            size = f"{chips:g} chips" if bb is None else f"{chips:g} chips ({bb:g} BB)"
            return (
                "bet",
                f"Bet {size}, about 2/3 of the pot. "
                f"You have {equity}. Betting needs {bet_threshold:.1%}.",
            )
        return "check", f"Check with {equity}. Betting needs {bet_threshold:.1%}."

    raise_threshold = max(needed + RAISE_MARGIN, RAISE_SHARE * fair_share)
    if win < needed:
        return "fold", f"Fold with {equity}. Calling needs {needed:.1%}."
    if win >= raise_threshold:
        chips, bb = raise_size(to_call, big_blind)
        size = f"{chips:g} chips" if bb is None else f"{bb:g} BB ({chips:g} chips)"
        extra = round(chips - to_call, 2)
        return (
            "raise",
            f"Raise to {size}. That's {extra:g} chips above the call. "
            f"You have {equity}. Raising needs {raise_threshold:.1%}.",
        )
    return "call", f"Call with {equity}. Calling needs {needed:.1%}."
