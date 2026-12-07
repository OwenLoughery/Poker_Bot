"""Fine-tune the quick model on train_v2 (synthetic + crops of session_02_Owen and session_04_Matteo).

Same recipe as scripts/train_v1.py, with twice the real data. train_v2 is built by notebooks/06_build_train_v2.ipynb.
Both labeled sessions are now training data, so there is no real-card check here: the final test is
scripts/eval_cards.py on session_03_Julien, run once, as its own step.

Run from the Final_Project folder:
    python scripts/train_v2.py
"""

from pathlib import Path

from quick_train import disable_pin_memory

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/derived/train_v2/data.yaml"
START = ROOT / "runs/quick_train/weights/best.pt"
NAME = "train_v2"
EPOCHS = 40  # train_v1 was still improving at its last epoch (30)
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
        # augmentations, same as train_v1
        fliplr=0.0,  # mirrored rank/suit glyphs never happen on real cards
        degrees=10.0,  # small tilts, like cards on a table or in a hand (default 0)
        perspective=0.0005,  # slight viewing-angle changes (default 0)
        # left at their defaults: hsv_h/s/v (color, brightness), translate 0.1, scale 0.5, mosaic 1.0
        project=str(ROOT / "runs"),
        name=NAME,
        exist_ok=True,
        plots=True,
    )


if __name__ == "__main__":  # needed on Windows: dataloader workers re-import this file
    main()
