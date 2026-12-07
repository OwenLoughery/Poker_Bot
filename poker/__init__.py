"""NN Gambit poker engine: turns the cards the camera read into poker advice.

The app only needs analyze() and the shapes in contract.py:
    from poker import analyze, HandState
See docs/POKER_ENGINE_PLAN.md for how the files fit together and who owns which.
"""

from poker.contract import Analysis, Draw, Equity, HandState, InvalidHand
from poker.engine import analyze

__all__ = ["Analysis", "Draw", "Equity", "HandState", "InvalidHand", "analyze"]
