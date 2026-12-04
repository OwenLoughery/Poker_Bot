"""Chance of winning against opponents. Owner: Teammate A.

Opponents hold random hands, except `strong` of them, who showed strength (raised or bet big) and hold only
hands from ranges.strong_combos(). With strong=0 the results are exactly the same as before strong existed.
"""

import itertools
import math
import random

from poker import cards, ranges
from poker.contract import MAX_OPPONENTS, Equity, InvalidHand

IS_STUB = False
SAMPLES = 20_000
MAX_DEAL_TRIES = 10_000  # attempts to find a strong-range hand that fits the cards already dealt


def _win_score(hole, board):
    import eval7
    return eval7.evaluate([cards.to_eval7(card) for card in hole + board])


def _villain_hands(unseen, range_combos, dead):
    """Every hand one opponent can hold: any 2 unseen cards, or the strong range minus cards already out."""
    if range_combos is None:
        return list(itertools.combinations(unseen, 2))
    return [c for c in range_combos if c[0] not in dead and c[1] not in dead]


def _deal_from_range(rng, range_combos, dead):
    """A random strong-range hand that doesn't use a dead card; adds its cards to dead."""
    for _ in range(MAX_DEAL_TRIES):
        combo = rng.choice(range_combos)
        if combo[0] not in dead and combo[1] not in dead:
            dead.update(combo)
            return list(combo)
    raise InvalidHand("No hand in the strong range fits the cards already dealt.")


def equity(hole, board, opponents, samples=SAMPLES, seed=0, strong=0):
    """Return equity against `opponents`, `strong` of whom hold only strong-range hands; the rest are random.
    Heads-up turn and river results are exact."""
    cards.validate(hole, board)
    if (
        isinstance(opponents, bool)
        or not isinstance(opponents, int)
        or not 1 <= opponents <= MAX_OPPONENTS
    ):
        raise InvalidHand(f"Opponents must be between 1 and {MAX_OPPONENTS}, not {opponents}.")
    if isinstance(samples, bool) or not isinstance(samples, int) or samples < 1:
        raise InvalidHand("Equity samples must be a positive integer.")
    if isinstance(strong, bool) or not isinstance(strong, int) or not 0 <= strong <= opponents:
        raise InvalidHand(f"Strong opponents must be between 0 and {opponents}, not {strong}.")

    unseen = cards.unseen(hole, board)
    remaining = 5 - len(board)
    known = set(hole) | set(board)
    range_combos = ranges.strong_combos() if strong else None

    # Heads-up river and turn are small enough to enumerate exactly.
    # Multi-opponent rivers are sampled: enumerating every disjoint set of up
    # to eight opponent hands would be prohibitively expensive.
    if len(board) == 5:
        if opponents == 1:
            combos = _villain_hands(unseen, range_combos, known)
            if not combos:
                raise InvalidHand("No hand in the strong range fits the cards already dealt.")
            wins = 0.0
            total = len(combos)
            hero = _win_score(hole, board)
            for combo in combos:
                villain = _win_score(list(combo), board)
                if hero > villain:
                    wins += 1.0
                elif hero == villain:
                    wins += 0.5
            win = wins / total
            return Equity(win, 0.0)
    elif len(board) == 4 and opponents == 1:
        wins = 0.0
        total = 0
        hero = _win_score(hole, board)
        for river in unseen:
            board_after_river = board + [river]
            rest = [c for c in unseen if c != river]
            for villain in _villain_hands(rest, range_combos, known | {river}):
                villain_score = _win_score(list(villain), board_after_river)
                hero_score = _win_score(hole, board_after_river)
                if hero_score > villain_score:
                    wins += 1.0
                elif hero_score == villain_score:
                    wins += 0.5
                total += 1
        if not total:
            raise InvalidHand("No hand in the strong range fits the cards already dealt.")
        return Equity(wins / total, 0.0)

    # Monte Carlo for preflop, flop, turn with multiple opponents, and
    # multi-opponent rivers. Deal disjoint hands and unknown board cards.
    # Strong opponents are dealt from their range first, then everything else from the shuffled rest.
    rng = random.Random(seed)
    wins = 0.0
    score_squares = 0.0

    for _ in range(samples):
        dead = set(known)
        strong_holes = [_deal_from_range(rng, range_combos, dead) for _ in range(strong)]
        deck = [card for card in cards.DECK if card not in dead]
        rng.shuffle(deck)

        dealt_board = list(board)
        cursor = 0
        for _ in range(remaining):
            dealt_board.append(deck[cursor])
            cursor += 1

        hero_score = _win_score(hole, dealt_board)
        opponent_scores = [_win_score(h, dealt_board) for h in strong_holes]
        for _ in range(opponents - strong):
            opponent_hole = deck[cursor:cursor + 2]
            cursor += 2
            opponent_scores.append(_win_score(opponent_hole, dealt_board))

        best_opponent = max(opponent_scores)
        if hero_score > best_opponent:
            score = 1.0
        elif hero_score == best_opponent:
            score = 0.5
        else:
            score = 0.0
        wins += score
        score_squares += score * score

    win = wins / samples
    # Ties count as half a win, so outcomes are 0, 0.5 or 1 rather than
    # Bernoulli trials. Use the observed outcome variance for the standard
    # error; this is also zero for a board that always ties.
    variance = max(0.0, score_squares / samples - win * win)
    margin = math.sqrt(variance / samples)
    return Equity(win, margin)
