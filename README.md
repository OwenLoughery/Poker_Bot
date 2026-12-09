# NN Gambit

DATA 4620 final project. A phone camera at a Texas Hold'em table reads the cards with a YOLO model, and a poker
engine turns them into advice: your hand, draws, chance of winning, pot odds, and what to do, with a raise or bet
size. It's an educational poker-training and computer-vision project, not a tool for real-money games.

## Status
- **Card reader: done.** The final model (train_v2) named every card in all 118 frames of a held-out test
  session. See `notebooks/07_final_test.ipynb`.
- **Poker engine: done.** `poker/`, with tests in `tests/`.
- **App: next.** A snapshot interface in `app/`: read your hand, then the board at each street, and show the advice.

## Folders
```text
poker/       the poker engine; the app calls poker.analyze()
app/         the snapshot app (in progress)
scripts/     data prep, training, evaluation, and building the preflop strength table
notebooks/   the project's analysis, numbered in the order it happened
tests/       pytest tests for the poker engine
docs/        plans and guides
data/        datasets: data/raw/own/ (our photos and labels) is in Git; downloads and generated files aren't
runs/        trained models and evaluation results; only the final model (train_v2/weights/best.pt) is in Git
```

### Notebooks
| Notebook | What it shows |
|---|---|
| `01_dataset_audit` | The synthetic datasets (Kaggle and Roboflow), and how they were checked and merged |
| `02_quick_test` | The first small model on our first real photos |
| `03_eval_session_02` | That model on our first labeled session |
| `04_build_train_v1` | Building training set v1 from crops of real frames |
| `05_compare_models` | The quick model vs train_v1 |
| `06_build_train_v2` | Building training set v2 with a second session |
| `07_final_test` | All three models on the held-out test session |

Each notebook's first code cell switches to the project folder, so paths like `data/raw/own/...` work.

### Docs
- `docs/POKER_ENGINE_PLAN.md`: how the poker engine is designed and split between the team.
- `docs/COLLECTION_GUIDE.md`: how to take photos and videos of cards.
- `docs/VIDEO_LABELING.md`: how card videos become labeled frames.

## Setup
Use **Python 3.12**: eval7, the hand evaluator, has no ready-made Mac or Windows installers for newer versions.
```bash
python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt    # with an NVIDIA GPU, install PyTorch with CUDA from pytorch.org first
pytest
```

**The final model is in Git** (`runs/train_v2/weights/best.pt`), so the app and `scripts/eval_reader.py` work after a pull.

**Not in Git, downloaded by hand:** the synthetic datasets in `data/raw/`, only needed for retraining; see `notebooks/01_dataset_audit.ipynb` for how to download them.
