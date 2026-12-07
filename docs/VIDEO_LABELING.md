# Turning card videos into labeled frames (instructions for Claude)

You're helping a member of our DATA 4620 team (project "NN Gambit") turn their phone videos of playing cards
into labeled still frames. Work with them step by step, using this file as your instructions.

## What we're trying to get

We're training a YOLO model to read cards at a real poker table from a phone camera. It was trained on
synthetic card images and misreads real decks, so we need real frames of **our own decks, at the angles a
seated player actually sees**. Each session should end up with:

1. **One sharp, upright, full-resolution frame per camera angle per video**, showing the cards at that angle.
2. **A `cards.csv`** saying exactly which cards are in each video, **left to right**.

These frames become test and training data, so **a wrong frame is worse than a missing one.** A frame with no
cards in view, cards face down, or the wrong angle teaches the model the wrong thing. When in doubt, leave the
angle out.

## How the videos were recorded

All videos are vertical, shot from the player's seat looking straight at the cards (no side seats). Every
video follows a fixed route of camera angles, always in this order:

| Folder | Angles, in order | What each angle is |
|---|---|---|
| `video_board/` | natural, high, low, close | **natural:** normal seated view. **high:** phone raised and pointed down. **low:** phone low, cards still visible. **close:** normal angle, closer to the cards |
| `video_hand/` | held, flat, peek | **held:** two cards held up like you'd look at them. **flat:** cards tilted flatter in the hand. **peek:** cards face down with the edges lifted toward the player |

Board videos show 3, 4 or 5 cards in a row (flop, turn, river). Hand videos show 2 cards. Usually each of the
52 cards appears **once across all board videos** and **once across all hand videos**.

The camera keeps moving between angles, so finding the angles automatically doesn't work well (we tried, and
about a quarter came out wrong). **The person picks the times, and the scripts do the rest.**

## Ground rules

- **Don't commit or push anything.** At the end, tell the person exactly what to commit.
- **Never commit the `.MOV` videos.** They're too big; `.gitignore` already skips them.
- **Never delete or regenerate a pick notebook the person has started filling in.** The scripts refuse to
  overwrite one, so don't work around that.
- **Don't guess cards.** If you can't read a card, show the person the frame and ask.
- **Ask before installing packages.**

## Steps

Run everything from the `Final_Project` folder, with the person's Python environment. It needs
`opencv-python`, `numpy`, `pandas` and `nbformat`; check for these and ask before installing any that are missing.

### 1. Set up the session folder

Put the videos in `data/raw/own/session_<number>_<Name>/`, e.g. `session_03_<Name>` (use a number nobody
else has used):

```text
data/raw/own/session_03_<Name>/
├── video_board/   IMG_xxxx.MOV, ...
└── video_hand/    IMG_xxxx.MOV, ...
```

### 2. Make the pick notebook

```bash
python scripts/review_notebooks.py pick data/raw/own/session_03_<Name>
```

This writes `data/derived/pick_frames_session_03_<Name>.ipynb`, which Git ignores. For each video it shows a
filmstrip (a frame every 0.5 s, its time in the top-left corner) with a cell under it like:

```text
PICK IMG_2296 | natural:  | high:  | low:  | close:
```

### 3. The person fills in the times

Ask them to open the notebook, double-click each `PICK` cell, type the time of each angle, and **save**. They
don't need to run anything. For example:

```text
PICK IMG_2296 | natural: 1 | high: 4 | low: 8 | close: 12.5
```

- **Choose a good moment:** the camera is steady and the cards are clearly in view at that angle.
- **Skip an angle:** leave it blank (or write a note like `no close angle`); anything that isn't a number is skipped.

### 4. Extract the frames

```bash
python scripts/extract_keyframes.py data/raw/own/session_03_<Name>
```

This reads the times from the saved pick notebook, copies them into `frames/picks.json` (so frames can be
rebuilt later from Git alone), and keeps the sharpest full-resolution frame within ±0.25 s of each time:

```text
frames/board/IMG_2296_1_natural.jpg   frames/hand/IMG_2311_1_held.jpg   ...
frames/keyframes.csv                  frames/picks.json
```

Look at the output for `WARNING` lines (videos with no times, unknown angle names) and sort them out with the person.

### 5. Write `cards.csv`

Read the cards yourself from the extracted frames: use the **close** frame for boards (or **high** if there's
no close one) and the **held** frame for hands. Crop or zoom into a frame if a card is hard to read, saving any
crops outside the repo. Write `data/raw/own/session_03_<Name>/cards.csv` with **one row per video**:

```text
file,condition,seat,distance,hand,street,cards,note
video_board/IMG_2296.MOV,board,front,,b1,flop,4h 2h Qs,no close angle
video_board/IMG_2298.MOV,board,front,,b2,turn,4c 8c Kh Ks,
video_board/IMG_2299.MOV,board,front,,b3,river,As Jh Kd 3d 10h,
video_hand/IMG_2311.MOV,hand,,,,preflop,9h 5c,no flat angle
video_hand/IMG_2312.MOV,hand,,,,preflop,2d 7h,
```

- **Card names:** rank then suit, with ranks `A K Q J 10 9 8 7 6 5 4 3 2` and suits `s h d c`, e.g. `10h` or `Qs`.
- **Order:** left to right as the cards appear in the frame.
- **Board rows:** `condition` is `board`, `seat` is `front`, `hand` is `b1`, `b2`, … in video order, and `street` is `flop`, `turn` or `river` for 3, 4 or 5 cards.
- **Hand rows:** `condition` is `hand` and `street` is `preflop`; leave `seat`, `distance` and `hand` blank.
- **`note`:** anything odd, such as a skipped angle, a covered card, or a repeated board.

### 6. Have the person check everything

```bash
python scripts/review_notebooks.py check data/raw/own/session_03_<Name>
```

This writes `data/derived/check_session_03_<Name>.ipynb`, which shows every frame per video with its labels and
a zoomed view of the board cards. At the top it lists bad card names and any cards that are **missing or
repeated**; if every card was meant to appear once, missing and repeated should both say `none`. Ask the
person to scroll through it and note anything wrong in the last cell. Then fix it:

- **Bad frame:** change that time in the pick notebook, save, and rerun step 4.
- **Wrong label:** fix `cards.csv`.

Rerun step 6 after fixes. The previous check notebook is kept as `.old.ipynb`.

### 7. Tell the person what to commit

Only the session's frames and labels, nothing from `data/derived/` and no videos:

```bash
git add data/raw/own/session_03_<Name>/frames data/raw/own/session_03_<Name>/cards.csv
git status   # should show only .jpg files, keyframes.csv, picks.json and cards.csv
```

Once they've committed, the files in `data/derived/` for this session (pick and check notebooks) can be deleted.
