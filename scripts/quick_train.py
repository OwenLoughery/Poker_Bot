"""Quick pipeline test, part 1: train a small YOLO on a subset of the merged synthetic data.

This is a smoke test, not one of the A/B/C experiments. It checks that the data,
config and GPU training all work end to end, and gives a rough model to run on
our session-01 photos (see notebooks/02_quick_test.ipynb).

Run from the Final_Project folder:
    python scripts/quick_train.py
"""

import os
import random
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
KAGGLE = ROOT / "data/raw/teogopk/data/synthetic_dataset"
ROBOFLOW = ROOT / "data/raw/roboflow"
SUBSET = ROOT / "data/derived/quick_subset"
RUNS = ROOT / "runs"

SEED = 0
# Same 2:1 Kaggle:Roboflow ratio as the full merged train split (14,000 : 7,070).
COUNTS = {
    "train": {"kaggle": 2667, "roboflow": 1333},
    "val": {"kaggle": 533, "roboflow": 267},
}
SOURCE_SPLIT = {"train": "train", "val": "valid"}  # our name -> folder name in both datasets


def build_subset():
    """Hard-link a fixed random subset of images + labels into data/derived/quick_subset/.

    Hard links take no extra disk space, and keep Ultralytics' label cache files
    out of the raw dataset folders. Files get a k_/r_ prefix so names can't collide.
    """
    rng = random.Random(SEED)
    for split, per_source in COUNTS.items():
        for sub in ("images", "labels"):
            (SUBSET / split / sub).mkdir(parents=True, exist_ok=True)
        for source, n in per_source.items():
            base = (KAGGLE if source == "kaggle" else ROBOFLOW) / SOURCE_SPLIT[split]
            images = sorted((base / "images").glob("*.jpg"))
            for img in rng.sample(images, n):
                lbl = base / "labels" / (img.stem + ".txt")
                for src, dst_dir in ((img, "images"), (lbl, "labels")):
                    dst = SUBSET / split / dst_dir / f"{source[0]}_{src.name}"
                    if not dst.exists():
                        os.link(src, dst)
        print(f"{split}: {len(list((SUBSET / split / 'images').iterdir()))} images")


def write_config():
    """Ultralytics config with absolute paths (relative ones resolve against its own datasets dir)."""
    names = yaml.safe_load((KAGGLE / "data.yaml").read_text())["names"]  # Kaggle naming, e.g. 10c
    cfg = {
        "path": SUBSET.as_posix(),
        "train": (SUBSET / "train/images").as_posix(),
        "val": (SUBSET / "val/images").as_posix(),
        "names": dict(enumerate(names)),
    }
    path = SUBSET / "data.yaml"
    path.write_text(yaml.safe_dump(cfg, sort_keys=False))
    return path


def disable_pin_memory():
    """Make Ultralytics' detection dataloaders skip pinned memory.

    On this Windows laptop, pinning validation batches crashed the first run with
    "CUDA error: resource already mapped". Ultralytics hard-codes pin_memory=True during
    training, so wrap build_dataloader where the detect trainer and validator import it.
    """
    from ultralytics.data import build as data_build
    from ultralytics.models.yolo.detect import train as det_train
    from ultralytics.models.yolo.detect import val as det_val

    def no_pin(*args, **kwargs):
        kwargs["pin_memory"] = False
        return data_build.build_dataloader(*args, **kwargs)

    det_train.build_dataloader = no_pin
    det_val.build_dataloader = no_pin


def main():
    from ultralytics import YOLO

    disable_pin_memory()

    build_subset()
    data = write_config()
    model = YOLO("yolo11n.pt")  # COCO-pretrained nano model, ~5 MB download
    model.train(
        data=str(data),
        epochs=15,
        imgsz=640,
        batch=16,
        # Each Windows dataloader worker is a separate process with its own copy of torch
        # (~1 GB committed memory each). workers=4 exhausted memory on this 16 GB laptop
        # (Windows error 1455), so load data in the main process instead.
        workers=0,
        seed=SEED,
        fliplr=0.0,  # mirrored rank/suit glyphs never happen on real cards
        project=str(RUNS),
        name="quick_train",
        exist_ok=True,
        plots=True,
    )


if __name__ == "__main__":  # needed on Windows: dataloader workers re-import this file
    main()
