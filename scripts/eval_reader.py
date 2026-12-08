"""How often does app/reader.py get a frame's cards exactly right? Needs the model weights.

A hand frame counts as right if both cards are right; a board frame if every card is right and in order.
Use the dev half while working on the reader, and the test half once at the end.

Run from the Final_Project folder:
    python scripts/eval_reader.py data/raw/own/<session> dev|test [weights]
"""

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import reader  # noqa: E402


def main(session, half, weights=reader.WEIGHTS):
    session = Path(session)
    model = reader.load_model(weights)
    split = pd.read_csv(session / "split.csv")
    cards = pd.read_csv(session / "cards.csv")
    frames = pd.read_csv(session / "frames" / "keyframes.csv")
    frames = frames.merge(split[split["split"] == half], on="video").merge(
        cards[["file", "cards"]], left_on="video", right_on="file"
    )

    rows = []
    for row in frames.itertuples():
        truth = row.cards.split()
        photo = session / row.frame
        if row.condition == "hand":
            read = reader.read_hand_photo(model, photo)[0]
            right = sorted(read) == sorted(truth)
        else:
            read = reader.read_board_photo(model, photo, len(truth))[0]
            right = read == truth
        rows.append(
            dict(
                frame=row.frame,
                condition=row.condition,
                angle=row.angle,
                right=right,
                truth=" ".join(truth),
                read=" ".join(read),
            )
        )

    results = pd.DataFrame(rows)
    print(
        results.groupby(["condition", "angle"])["right"]
        .agg(["sum", "count", "mean"])
        .round(3)
    )
    print(
        f"\n{half}: {results['right'].sum()} of {len(results)} frames exactly right ({results['right'].mean():.1%})"
    )
    misses = results[~results["right"]]
    if len(misses):
        print("\nMisses:")
        print(misses[["frame", "truth", "read"]].to_string(index=False))


if __name__ == "__main__":
    main(*sys.argv[1:])
