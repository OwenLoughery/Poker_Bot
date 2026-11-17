"""Draft corner boxes for a session's frames, to be corrected by hand in a labeling tool.

The quick model often puts boxes on real card corners but names them wrong (often right rank, wrong suit).
We know each frame's cards from cards.csv, listed left to right, so we keep the model's boxes and
re-name them:
  1. run the model at two input sizes and merge the boxes (same spot found twice -> keep one)
  2. sort the boxes left to right; corners of card 1 come before corners of card 2, and so on
  3. pick the left-to-right assignment of boxes to cards that best agrees with what the model read
     (exact name > same rank > same suit), with at most 2 corners per card; boxes that fit nowhere are dropped
The result is a YOLO label file per frame (class x_center y_center width height, all 0-1).

Run from the Final_Project folder:
    python scripts/draft_boxes.py data/raw/own/<session> [weights]
Drafts go to data/derived/drafts_<session>/labels/<frame>.txt, plus classes.txt and summary.csv.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from ultralytics import YOLO

ROOT = Path(__file__).resolve().parents[1]
WEIGHTS = ROOT / "runs" / "quick_train" / "weights" / "best.pt"
SIZES = [1280, 2560]
CONF = 0.25
SAME_SPOT_IOU = 0.5  # two boxes overlapping this much are the same corner
MAX_CORNERS = 2  # index corners per card (top-left and bottom-right)


def rank(card):
    return card[:-1]


def suit(card):
    return card[-1]


def agreement(read, card):
    """How well what the model read fits a true card."""
    if read == card:
        return 3.0
    if rank(read) == rank(card):
        return 2.0
    if suit(read) == suit(card):
        return 1.0
    return 0.5  # nothing in common, but a box on a real corner is still worth keeping


def iou(a, b):
    x1, y1, x2, y2 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, x2 - x1) * max(0, y2 - y1)
    return inter / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter)


def merge(boxes, truth):
    """Boxes found more than once (at both sizes, or with two names) -> one box.
    Prefer a box whose name is a true card, then the more confident one."""
    boxes = sorted(boxes, key=lambda b: (b["name"] in truth, b["conf"]), reverse=True)
    kept = []
    for b in boxes:
        if all(iou(b["xyxy"], k["xyxy"]) < SAME_SPOT_IOU for k in kept):
            kept.append(b)
    return kept


def assign(boxes, truth):
    """Boxes sorted left to right -> card index for each (or None = drop).
    Dynamic programming over (box, card, corners used on that card); card indices never go down."""
    boxes = sorted(boxes, key=lambda b: (b["xyxy"][0] + b["xyxy"][2]) / 2)
    n, k = len(boxes), len(truth)
    NEG = -1e9
    # best[i][c][u]: best score after the first i boxes, current card c, u corners used on card c
    best = np.full((n + 1, k, MAX_CORNERS + 1), NEG)
    back = {}
    best[0, 0, 0] = 0.0
    for i, b in enumerate(boxes):
        for c in range(k):
            for u in range(MAX_CORNERS + 1):
                s = best[i, c, u]
                if s == NEG:
                    continue
                moves = [((c, u), s, None)]  # drop this box
                for c2 in range(c, k):  # give it to card c2 (same card or one further right)
                    u2 = (u if c2 == c else 0) + 1
                    if u2 <= MAX_CORNERS:
                        moves.append(((c2, u2), s + agreement(b["name"], truth[c2]), c2))
                for (c2, u2), score, chosen in moves:
                    if score > best[i + 1, c2, u2]:
                        best[i + 1, c2, u2] = score
                        back[(i + 1, c2, u2)] = (c, u, chosen)
    c, u = np.unravel_index(np.argmax(best[n]), best[n].shape)
    chosen = [None] * n
    for i in range(n, 0, -1):
        c, u, chosen[i - 1] = back[(i, c, u)]
    return boxes, chosen


def main(session, weights=WEIGHTS):
    session = Path(session)
    out = ROOT / "data" / "derived" / f"drafts_{session.name}"
    (out / "labels").mkdir(parents=True, exist_ok=True)
    model = YOLO(str(weights))
    names = [model.names[i] for i in range(len(model.names))]
    class_id = {n: i for i, n in enumerate(names)}
    (out / "classes.txt").write_text("\n".join(names) + "\n")

    cards = pd.read_csv(session / "cards.csv")
    frames = pd.read_csv(session / "frames" / "keyframes.csv").merge(cards[["file", "cards"]], left_on="video", right_on="file")
    rows = []
    for r in frames.itertuples():
        truth = r.cards.split()
        boxes = []
        for size in SIZES:
            pred = model.predict(str(session / r.frame), imgsz=size, conf=CONF, verbose=False)[0]
            h, w = pred.orig_shape
            for c, conf, xyxy in zip(pred.boxes.cls.tolist(), pred.boxes.conf.tolist(), pred.boxes.xyxy.tolist()):
                boxes.append(dict(name=names[int(c)], conf=conf, xyxy=xyxy))
        boxes, chosen = assign(merge(boxes, set(truth)), truth)

        lines, renamed = [], 0
        for b, c in zip(boxes, chosen):
            if c is None:
                continue
            x1, y1, x2, y2 = b["xyxy"]
            lines.append(f"{class_id[truth[c]]} {(x1 + x2) / 2 / w:.6f} {(y1 + y2) / 2 / h:.6f} "
                         f"{(x2 - x1) / w:.6f} {(y2 - y1) / h:.6f}")
            renamed += b["name"] != truth[c]
        (out / "labels" / f"{Path(r.frame).stem}.txt").write_text("\n".join(lines) + ("\n" if lines else ""))
        rows.append(dict(frame=r.frame, angle=r.angle, cards=len(truth), boxes=len(lines), renamed=renamed,
                         dropped=sum(c is None for c in chosen)))
        print(f"{Path(r.frame).stem:24s} cards {len(truth)}  boxes {len(lines)}  (renamed {renamed})", flush=True)

    summary = pd.DataFrame(rows)
    summary.to_csv(out / "summary.csv", index=False)
    print(f"\n{summary['boxes'].sum()} draft boxes for {len(summary)} frames "
          f"({(summary['boxes'] == 0).sum()} frames with none) -> {out}")


if __name__ == "__main__":
    main(sys.argv[1], *sys.argv[2:3])
