"""Split a labeled session into a working half ("dev") and a held-out half ("test"), by video.

Every frame of one video shows the same cards from different angles, so whole videos go to one half: frames of
the same cards on both sides would make the held-out half unfair. Boards and hands are split separately, and boards
by street (flop / turn / river), so both halves get a fair mix. The choice is random but fixed by SEED.

Run from the Final_Project folder:
    python scripts/split_session.py data/raw/own/<session>
Writes <session>/split.csv (columns: video, condition, street, split) and prints the frame counts.
It refuses to overwrite an existing split.csv: decide the split once, commit it, and never redo it after
looking at results.

Use dev while building and adjusting the card reader; run test once, at the end, for the reported number.
"""

import random
import sys
from pathlib import Path

import pandas as pd

SEED = 4620


def main(session):
    session = Path(session)
    out = session / "split.csv"
    if out.exists():
        sys.exit(f"{out} already exists; the split is decided once and never redone.")

    cards = pd.read_csv(session / "cards.csv")
    frames = pd.read_csv(session / "frames" / "keyframes.csv")
    rng = random.Random(SEED)

    rows = []
    for (condition, street), group in cards.groupby(["condition", "street"], sort=True):
        videos = sorted(group["file"])
        rng.shuffle(videos)
        for video in videos:
            rows.append(dict(video=video, condition=condition, street=street, split=None))
    # Alternate dev / test through the shuffled videos, so each condition and street is split evenly
    for condition in ("board", "hand"):
        mine = [r for r in rows if r["condition"] == condition]
        for i, row in enumerate(mine):
            row["split"] = "dev" if i % 2 == 0 else "test"

    split = pd.DataFrame(rows).sort_values(["split", "condition", "video"])
    split.to_csv(out, index=False)

    counts = frames.merge(split, on="video").groupby(["split", "condition"]).agg(
        videos=("video", "nunique"), frames=("frame", "count")
    )
    print(counts)
    print(f"wrote {out}")


if __name__ == "__main__":
    main(sys.argv[1])
