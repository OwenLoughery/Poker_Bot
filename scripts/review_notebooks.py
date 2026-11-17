"""Notebooks for turning a session's videos into labeled frames. Both open ready to use, with no need to run them,
and live in data/derived/ (not tracked by Git).

    python scripts/review_notebooks.py pick  data/raw/own/<session>
        A filmstrip per video (a frame every 0.5 s, its time in the corner) with a PICK cell under it,
        where a person types the time of each camera angle. Never overwrites a pick notebook that exists,
        so filled-in times are safe; delete it by hand to start over.

    python scripts/review_notebooks.py check data/raw/own/<session>
        After scripts/extract_keyframes.py: every saved frame per video with its cards.csv labels,
        plus a check that the labels are valid card names and which cards are missing or repeated.
"""

import base64
import sys
from collections import Counter
from pathlib import Path

import cv2
import nbformat as nbf
import numpy as np
import pandas as pd

from extract_keyframes import ROOT, STOPS, videos

DERIVED = ROOT / "data" / "derived"
CARDS = [r + s for s in "shdc" for r in ["A", "K", "Q", "J", "10", "9", "8", "7", "6", "5", "4", "3", "2"]]
STEP_S, COLS, TW, TH = 0.5, 8, 216, 384  # filmstrip: a frame every 0.5 s, 8 per row, thumbnail size


def rel(path):
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def image_cell(jpg, width=1100):
    """A code cell that already holds its image output, so the notebook shows it without running."""
    cell = nbf.v4.new_code_cell("# picture saved in the notebook; no need to run")
    cell.outputs = [nbf.v4.new_output("display_data", data={"image/jpeg": base64.b64encode(jpg).decode()},
                                      metadata={"image/jpeg": {"width": width}})]
    return cell


def encode(img, quality=80):
    return cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, quality])[1].tobytes()


def label(img, text, scale=1.0):
    """Yellow text on a black bar in the top-left corner."""
    (w, h), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, scale, 2)
    cv2.rectangle(img, (0, 0), (w + 12, h + 18), (0, 0, 0), -1)
    cv2.putText(img, text, (6, h + 9), cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 255, 255), 2)
    return img


def filmstrip(video):
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    wanted = {round(k * STEP_S * fps): k * STEP_S for k in range(int(n / fps / STEP_S) + 1)}
    thumbs, i = [], 0
    while cap.grab():
        if i in wanted:
            thumb = cv2.resize(cap.retrieve()[1], (TW, TH), interpolation=cv2.INTER_AREA)
            thumbs.append(label(thumb, f"{wanted[i]:.1f}"))
        i += 1
    cap.release()
    thumbs += [np.zeros_like(thumbs[0])] * ((-len(thumbs)) % COLS)
    return np.vstack([np.hstack(thumbs[r:r + COLS]) for r in range(0, len(thumbs), COLS)])


def read_cards(session):
    path = session / "cards.csv"
    if not path.exists():
        return {}
    df = pd.read_csv(path, dtype=str).fillna("")
    return {Path(f).stem: row for f, row in zip(df["file"], df.to_dict("records"))}


def make_pick(session):
    out = DERIVED / f"pick_frames_{session.name}.ipynb"
    if out.exists():
        sys.exit(f"{out} already exists; it may hold filled-in times, so it was left alone. Delete it to start over.")
    cards = read_cards(session)
    cells = [nbf.v4.new_markdown_cell(f"""# Pick frames: {session.name}
Each video shows a frame every 0.5 s, with its time in the top-left corner.

**For each video:** double-click the `PICK` cell under it and type the time of each camera angle, e.g.
`PICK IMG_2296 | natural: 1 | high: 4 | low: 8 | close: 12.5`.
Pick a moment where the camera is steady and the cards are clearly in view. Leave an angle blank if the
video has no good frame for it. Press Esc after each cell and **save the notebook** at the end. No need to run anything.

- **Board angles:** natural, high (pointed down), low, close
- **Hand angles:** held, flat, peek

Then run `python scripts/extract_keyframes.py {rel(session)}`; it keeps the
sharpest frame within a quarter second of each time.""")]
    for kind, angles in STOPS.items():
        found = videos(session / kind)
        if not found:
            continue
        cells.append(nbf.v4.new_markdown_cell(f"## {kind.replace('video_', '').title()} videos"))
        for video in found:
            print(f"filmstrip {kind}/{video.name}", flush=True)
            known = f"   ({cards[video.stem]['cards']})" if video.stem in cards else ""
            cells.append(nbf.v4.new_markdown_cell(f"### {video.stem}{known}"))
            cells.append(image_cell(encode(filmstrip(video))))
            cells.append(nbf.v4.new_markdown_cell(f"PICK {video.stem} | " + " | ".join(f"{a}: " for a in angles)))
    write(cells, out)


def coverage(cards):
    """Markdown: bad card names, plus missing / repeated cards for board and hand videos separately."""
    lines = []
    for cond in ("board", "hand"):
        rows = [r for r in cards.values() if r["condition"] == cond]
        if not rows:
            continue
        seen = Counter(c for r in rows for c in r["cards"].split())
        bad = sorted(c for c in seen if c not in CARDS)
        missing = [c for c in CARDS if c not in seen]
        repeated = [f"{c} x{n}" for c, n in seen.items() if n > 1 and c in CARDS]
        lines.append(f"- **{cond}** ({len(rows)} videos): {sum(seen.values())} cards, {len(seen) - len(bad)} different"
                     f"<br>bad names: {', '.join(bad) or 'none'}"
                     f"<br>missing: {', '.join(missing) or 'none'}"
                     f"<br>repeated: {', '.join(repeated) or 'none'}")
    return "\n".join(lines)


def card_band(img):
    """Rows holding the board cards (bright, pale, card-shaped blobs), to show them larger."""
    h, w = img.shape[:2]
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    mask = ((hsv[..., 2] > 150) & (hsv[..., 1] < 125)).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    _, _, stats, _ = cv2.connectedComponentsWithStats(mask)
    ys = [(y, y + bh) for x, y, bw, bh, a in stats[1:]
          if 0.0008 < a / (h * w) < 0.06 and 0.3 < bw / max(bh, 1) < 3.5 and a > 0.4 * bw * bh and y > 0.25 * h]
    if not ys:
        return img[int(0.4 * h):int(0.7 * h)]
    y0 = max(0, min(a for a, _ in ys) - int(0.03 * h))
    y1 = min(h, max(b for _, b in ys) + int(0.03 * h), y0 + int(0.35 * h))
    return img[y0:y1]


def make_check(session):
    out = DERIVED / f"check_{session.name}.ipynb"
    cards = read_cards(session)
    if not cards:
        sys.exit(f"no {session / 'cards.csv'} yet")
    if out.exists():  # keep any notes written in the old one
        out.replace(out.with_suffix(".old.ipynb"))
        print(f"previous check notebook kept as {out.with_suffix('.old.ipynb').name}")
    cells = [nbf.v4.new_markdown_cell(f"""# Check frames and labels: {session.name}
Each video shows every saved frame, with its `cards.csv` labels (cards listed **left to right**) on top.
Board videos also show the cards zoomed in from the close frame (or the high frame if there's no close one).
Check that each frame shows the cards at that angle and that the labels match. Note problems in the last cell.

## Label check
{coverage(cards)}""")]
    for kind, angles in STOPS.items():
        frame_dir = session / "frames" / kind.replace("video_", "")
        found = videos(session / kind)
        if found:
            cells.append(nbf.v4.new_markdown_cell(f"## {kind.replace('video_', '').title()} videos"))
        for video in found:
            row = cards.get(video.stem)
            title = f"### {video.stem}   " + (f"**{row['cards']}**" if row else "**not in cards.csv**")
            if row and row["note"]:
                title += f"   (note: {row['note']})"
            cells.append(nbf.v4.new_markdown_cell(title))
            imgs = {}
            for a in angles:
                f = next(frame_dir.glob(f"{video.stem}_*_{a}.jpg"), None)
                imgs[a] = cv2.imread(str(f)) if f else None
            panels = []
            for a in angles:
                if imgs[a] is None:
                    panels.append(label(np.full((640, 360, 3), 60, np.uint8), f"{a}: none", 0.8))
                else:
                    panels.append(label(cv2.resize(imgs[a], (360, 640), interpolation=cv2.INTER_AREA), a, 0.8))
            cells.append(image_cell(encode(np.hstack(panels)), width=275 * len(angles)))
            zoom = next((imgs[a] for a in ("close", "high") if imgs.get(a) is not None), None)
            if kind == "video_board" and zoom is not None:
                band = card_band(zoom)
                band = cv2.resize(band, (1100, round(band.shape[0] * 1100 / band.shape[1])), interpolation=cv2.INTER_AREA)
                cells.append(image_cell(encode(band, 85)))
    cells.append(nbf.v4.new_markdown_cell("## Problems\nDouble-click and list anything wrong, e.g. `IMG_2303 low: cards cut off` "
                                          "or `IMG_2305: cards are Jd Js Kc Qh`.\n\n- "))
    write(cells, out)


def write(cells, out):
    nb = nbf.v4.new_notebook(cells=cells)
    nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
    out.parent.mkdir(parents=True, exist_ok=True)
    nbf.write(nb, out)
    print(f"wrote {out}  ({out.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("pick", "check"):
        sys.exit(__doc__)
    session = Path(sys.argv[2]).resolve()
    {"pick": make_pick, "check": make_check}[sys.argv[1]](session)
