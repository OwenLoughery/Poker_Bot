"""Build poker/data/preflop_equity.csv: every starting hand's chance of winning against 1 to 8 random opponents.

Run once, after poker/equity.py is real (it refuses to run on the stub, so no fake numbers get saved):
    python scripts/build_preflop_equity.py [samples]
samples defaults to 200,000 per hand and opponent count (about +-0.1%). 169 hands x 8 opponent counts.
Owner: Teammate B. Check a few rows against DeucesCracked's published table afterwards.
"""

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from poker import cards, equity  # noqa: E402
from poker.contract import MAX_OPPONENTS  # noqa: E402
from poker.preflop import EQUITY_CSV  # noqa: E402


def main(samples=200_000):
    if equity.IS_STUB:
        sys.exit("poker/equity.py is still a stub; make it real first.")
    rows = []
    for i, label in enumerate(cards.all_labels(), 1):
        hole = cards.example_hole(label)
        for opponents in range(1, MAX_OPPONENTS + 1):
            result = equity.equity(hole, [], opponents, samples=samples, seed=0)
            rows.append(
                dict(
                    hand_label=label,
                    opponents=opponents,
                    win=round(result.win, 5),
                    margin=round(result.margin, 5),
                )
            )
        print(f"{i}/169 {label}", flush=True)
    with open(EQUITY_CSV, "w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=["hand_label", "opponents", "win", "margin"]
        )
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows to {EQUITY_CSV}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 200_000)
