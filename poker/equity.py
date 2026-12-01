"""Chance of winning against random opponents. Owner: Teammate A."""

import itertools
import math
import random

from poker import cards
from poker.contract import MAX_OPPONENTS, Equity, InvalidHand

IS_STUB = False
SAMPLES = 20_000


def _win_score(hole, board):
    import eval7
    return eval7.evaluate([cards.to_eval7(card) for card in hole + board])


def equity(hole, board, opponents, samples=SAMPLES, seed=0):
    """Return equity against random opponents; heads-up turn and river results are exact."""
    cards.validate(hole, board)
    if (
        isinstance(opponents, bool)
        or not isinstance(opponents, int)
        or not 1 <= opponents <= MAX_OPPONENTS
    ):
        raise InvalidHand(f"Opponents must be between 1 and {MAX_OPPONENTS}, not {opponents}.")
    if isinstance(samples, bool) or not isinstance(samples, int) or samples < 1:
        raise InvalidHand("Equity samples must be a positive integer.")

    unseen = cards.unseen(hole, board)
    remaining = 5 - len(board)

    # Heads-up river and turn are small enough to enumerate exactly.
    # Multi-opponent rivers are sampled: enumerating every disjoint set of up
    # to eight opponent hands would be prohibitively expensive.
    if len(board) == 5:
        combos = list(itertools.combinations(unseen, 2 * opponents)) if opponents == 1 else None
        if combos is not None:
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
            for villain in itertools.combinations([c for c in unseen if c != river], 2):
                villain_score = _win_score(list(villain), board_after_river)
                hero_score = _win_score(hole, board_after_river)
                if hero_score > villain_score:
                    wins += 1.0
                elif hero_score == villain_score:
                    wins += 0.5
                total += 1
        return Equity(wins / total, 0.0)

    # Monte Carlo for preflop, flop, turn with multiple opponents, and
    # multi-opponent rivers. Deal disjoint hands and unknown board cards.
    rng = random.Random(seed)
    wins = 0.0
    score_squares = 0.0
    known = set(hole) | set(board)

    for _ in range(samples):
        deck = [card for card in cards.DECK if card not in known]
        rng.shuffle(deck)

        dealt_board = list(board)
        cursor = 0
        for _ in range(remaining):
            dealt_board.append(deck[cursor])
            cursor += 1

        hero_score = _win_score(hole, dealt_board)
        opponent_scores = []
        for _ in range(opponents):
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
