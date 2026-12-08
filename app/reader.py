"""Turns a photo into card names: your 2 hand cards, or the board from left to right."""

from pathlib import Path

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
WEIGHTS = ROOT / "runs" / "train_v2" / "weights" / "best.pt"
HAND_SIZE = 1280
BOARD_SIZE = 2560
CONF = 0.25


def load_model(weights=WEIGHTS):
    from ultralytics import YOLO

    return YOLO(str(weights))


def open_photo(file):
    return ImageOps.exif_transpose(Image.open(file)).convert("RGB")


def detect(model, img, size):
    """Every corner box the model finds as (card, confidence, center x), plus the photo with the boxes drawn on."""
    pred = model.predict(img, imgsz=size, conf=CONF, verbose=False)[0]
    boxes = [
        (model.names[int(c)], float(p), (x1 + x2) / 2)
        for c, p, (x1, _, x2, _) in zip(
            pred.boxes.cls, pred.boxes.conf, pred.boxes.xyxy.tolist(), strict=True
        )
    ]
    return boxes, Image.fromarray(pred.plot()[:, :, ::-1])


def best_cards(boxes):
    """One entry per card, since a card can show two corners: {card: (best confidence, average x)}."""
    found = {}
    for card, conf, x in boxes:
        found.setdefault(card, []).append((conf, x))
    return {
        card: (max(c for c, _ in seen), sum(x for _, x in seen) / len(seen))
        for card, seen in found.items()
    }


def read_hand(boxes):
    found = best_cards(boxes)
    return sorted(found, key=lambda card: found[card][0], reverse=True)[:2]


def read_board(boxes, count):
    found = best_cards(boxes)
    top = sorted(found, key=lambda card: found[card][0], reverse=True)[:count]
    return sorted(top, key=lambda card: found[card][1])


def read_hand_photo(model, file):
    boxes, drawn = detect(model, open_photo(file), HAND_SIZE)
    return read_hand(boxes), drawn


def read_board_photo(model, file, count):
    boxes, drawn = detect(model, open_photo(file), BOARD_SIZE)
    return read_board(boxes, count), drawn
