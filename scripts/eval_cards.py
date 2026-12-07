"""How well does a model name the cards in a session's frames? No boxes needed.

Each frame's true cards come from the session's cards.csv. A card counts as found if the model names it
anywhere in the frame (same scoring as notebooks/03_eval_session_02.ipynb).

Run from the Final_Project folder:
    python scripts/eval_cards.py data/raw/own/<session> [weights]
weights defaults to runs/quick_train/weights/best.pt. Results go to runs/eval/<model>/<session>/:
detections.csv (every box, in full-frame pixels), per_frame.csv and summary.csv (by angle and size).
"""

import sys
from pathlib import Path

import pandas as pd
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[1]
WEIGHTS = ROOT / "runs" / "quick_train" / "weights" / "best.pt"
SIZES = [1280, 2560]  # input sizes to compare: the long side of the frame is shrunk to this
CONF = 0.25
ANGLES = ["natural", "high", "low", "close", "held", "flat", "peek"]


def main(session, weights=WEIGHTS):
    session, weights = Path(session), Path(weights)
    model_name = weights.parents[1].name + ("" if weights.stem == "best" else f"_{weights.stem}")  # last.pt -> train_v1_last
    out = ROOT / "runs" / "eval" / model_name / session.name  # e.g. runs/eval/quick_train/session_04_Matteo
    out.mkdir(parents=True, exist_ok=True)
    model = YOLO(str(weights))

    cards = pd.read_csv(session / "cards.csv")
    frames = pd.read_csv(session / "frames" / "keyframes.csv").merge(
        cards[["file", "condition", "cards"]], left_on="video", right_on="file")

    detections, results = [], []
    for size in SIZES:
        for row in frames.itertuples():
            pred = model.predict(str(session / row.frame), imgsz=size, conf=CONF, verbose=False)[0]
            names = [model.names[int(c)] for c in pred.boxes.cls]
            truth = set(row.cards.split())
            for name, conf, (x1, y1, x2, y2) in zip(names, pred.boxes.conf.tolist(), pred.boxes.xyxy.tolist()):
                detections.append(dict(frame=row.frame, size=size, name=name, conf=round(conf, 3), correct=name in truth,
                                       x1=round(x1), y1=round(y1), x2=round(x2), y2=round(y2)))
            found = truth & set(names)
            results.append(dict(frame=row.frame, video=row.video, condition=row.condition, angle=row.angle, size=size,
                                n_cards=len(truth), n_boxes=len(names), n_right=sum(n in truth for n in names),
                                recall=len(found) / len(truth), found=" ".join(sorted(found)),
                                missed=" ".join(sorted(truth - found)), wrong=" ".join(sorted(set(names) - truth))))
        print(f"size {size}: done", flush=True)

    results = pd.DataFrame(results)
    pd.DataFrame(detections).to_csv(out / "detections.csv", index=False)
    results.to_csv(out / "per_frame.csv", index=False)

    results["angle"] = pd.Categorical(results["angle"], categories=ANGLES, ordered=True)
    results["any_found"] = results["recall"] > 0
    summary = (results.groupby(["angle", "size"], observed=True)
               .agg(frames=("frame", "count"), recall=("recall", "mean"), any_found=("any_found", "mean"),
                    boxes=("n_boxes", "mean"), right=("n_right", "sum"), total=("n_boxes", "sum")))
    summary["right_boxes"] = summary["right"] / summary["total"]
    summary = summary.drop(columns=["right", "total"]).round(2)
    summary.to_csv(out / "summary.csv")
    overall = results.groupby(["condition", "size"]).agg(frames=("frame", "count"), recall=("recall", "mean")).round(2)

    print(f"\n{model_name} on {session.name}\n\n{summary}\n\n{overall}\n\n-> {out}")


if __name__ == "__main__":
    main(*sys.argv[1:3])
