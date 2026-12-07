"""Fine-tune the quick model on train_v1 (synthetic + crops of session_02_Owen), then score it on Matteo's frames.

train_v1 is built by notebooks/04_build_train_v1.ipynb. Starting from the quick model's weights means it already knows the
synthetic cards; this run teaches it our real deck. Afterwards it runs scripts/eval_cards.py on session_04_Matteo,
so the result can be compared with the quick model's baseline in runs/eval/quick_train/session_04_Matteo/.

Run from the Final_Project folder:
    python scripts/train_v1.py
"""

from pathlib import Path

from eval_cards import main as eval_cards
from quick_train import disable_pin_memory

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/derived/train_v1/data.yaml"
START = ROOT / "runs/quick_train/weights/best.pt"
NAME = "train_v1"
EPOCHS = 30
SEED = 0


def main():
    from ultralytics import YOLO

    disable_pin_memory()
    model = YOLO(str(START))
    model.train(
        data=str(DATA),
        epochs=EPOCHS,
        imgsz=640,  # our crops are already 640 and their corners already the size seen at prediction time
        batch=16,
        workers=0,  # Windows: each dataloader worker is a separate ~1 GB process (see quick_train.py)
        seed=SEED,
        # augmentations, chosen for cards
        fliplr=0.0,  # mirrored rank/suit glyphs never happen on real cards
        degrees=10.0,  # small tilts, like cards on a table or in a hand (default 0)
        perspective=0.0005,  # slight viewing-angle changes (default 0)
        # left at their defaults: hsv_h/s/v (color, brightness), translate 0.1, scale 0.5, mosaic 1.0
        project=str(ROOT / "runs"),
        name=NAME,
        exist_ok=True,
        plots=True,
    )
    eval_cards(ROOT / "data/raw/own/session_04_Matteo", ROOT / "runs" / NAME / "weights" / "best.pt")


if __name__ == "__main__":  # needed on Windows: dataloader workers re-import this file
    main()
