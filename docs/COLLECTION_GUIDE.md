# Photo Collection Guide

We need photos of real card tables to test our model and to train it further. These photos teach the model to read cards at a real table, so please shoot them the way you'd actually use the app: sitting down, with your phone held upright.

Plan for about an hour per session.

## Before you start
- **iPhone:** Settings → Camera → Formats → **Most Compatible**, so photos save as JPEG.
- **Video:** set it to 4K (Settings → Camera → Record Video).
- **Camera:** use the normal 1x lens, with no zoom, Portrait mode or flash.
- **Light and lens:** turn on a good light and wipe the lens.

## What to shoot

| What | How many | How |
|---|---|---|
| Board | 60–80 | 10 boards, each shot from 3–4 seats, close and far |
| Held | 15 | Two cards held up toward the camera |
| Flat | 10 | Two cards face up on the table in front of you |
| Video | 1 | About 30 s from your seat while you deal the flop, turn and river |
| Single cards | 52 | One photo per card (see below), once per deck |

**Boards:** deal 3, 4 or 5 cards in a row, using a different number each time. Take two photos (one close, one farther back) from each of these seats:
- **front:** straight on, facing the row of cards
- **left / right:** at the side of the table, so the cards look turned
- **far:** at the far end of the table, if it's long enough

Then deal a new board. Don't put used cards back until the deck runs out, so every card shows up.

**Held and flat:** use cards that haven't come up much yet.

**Mix it up:** change how high and how tilted you hold the phone, the lighting, and how neatly the cards are laid out. Let cards overlap a little, cover one with a finger now and then, and include the deck in some shots.

**Skip:** photos looking straight down, photos taken from across the table, and anything too blurry to read.

## Single-card photos
Once per deck, take one photo of every card by itself:
- **Background:** a plain, dark one, such as a dark shirt or cloth.
- **Angle:** from directly above, with the whole card in the frame and some background showing around it.
- **Focus and light:** sharp, with no glare or strong shadows.
- **Order:** go through the cards in this order so we know which photo is which: **spades A, 2–10, J, Q, K**, then **hearts**, **diamonds** and **clubs** the same way. If you retake one, delete the bad photo.

## Write it down
Give each session its own folder, named with your name and a number, like `session_owen_1`:

```text
session_owen_1/
├── board/  held/  flat/  video/  single/
├── cards.csv
└── notes.txt
```

Make sure you are using your own **`cards.csv`** copy for your folder and then add a line for every photo and video, listing its cards **left to right as they look in the photo** (explain to claude or chat what we're doing and have it generate this for you then just make sure you confirm it is correct):

```text
file,condition,seat,distance,hand,street,cards,note
board/IMG_3001.JPG,board,front,close,b1,turn,4c Ah 3s Qd,
board/IMG_3002.JPG,board,front,far,b1,turn,4c Ah 3s Qd,
board/IMG_3003.JPG,board,left,close,b1,turn,4c Ah 3s Qd,
held/IMG_3050.JPG,held,,,,preflop,Qh Ah,slight blur
flat/IMG_3065.JPG,flat,,,,preflop,10d Ad,
video/IMG_3080.MOV,video,front,,v1,river,Ks 6c 9d 2c 10h,
```

- **Card names:** rank then suit: `A K Q J 10 9 … 2` with `s h d c`, e.g. `10h` or `Qs`.
- **`hand`:** the same label for every photo of one board (`b1`, `b2`, …).
- **`note`:** anything odd, such as a covered card or blur.
- **Single-card photos** don't need lines in `cards.csv`.

**`notes.txt`** is a few lines with the date, the table (wood, felt, …), the lighting, your phone model and your deck (brand and back color).

## Sending your photos
To be decided. Keep your session folder together for now.
