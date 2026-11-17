"""Save one sharp frame per camera angle from our board / hand videos, at times a person picked.

Each video follows a fixed route of camera angles, in this order:
    board: natural, high (pointed down), low, close
    hand:  held, flat, peek
The times come from the PICK cells of the session's pick notebook (see scripts/review_notebooks.py),
which are copied into <session>/frames/picks.json. Around each picked time we keep the sharpest frame
within +-0.25 s, upright and at full resolution.

Run from the Final_Project folder:
    python scripts/extract_keyframes.py data/raw/own/<session> [pick notebook]
The pick notebook defaults to data/derived/pick_frames_<session>.ipynb. If it doesn't exist, the
session's frames/picks.json is used instead, so frames can be rebuilt from Git alone.
Frames go to <session>/frames/{board,hand}/<video>_<n>_<angle>.jpg, a summary to frames/keyframes.csv.
"""

import csv
import json
import sys
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
STOPS = {"video_board": ["natural", "high", "low", "close"], "video_hand": ["held", "flat", "peek"]}
PICK_WINDOW_S = 0.25  # search this far either side of a picked time for the sharpest frame


def videos(folder):
    return sorted(p for p in Path(folder).glob("*") if p.suffix.lower() in (".mov", ".mp4"))


def read_pick_notebook(path):
    """{video stem: {angle: seconds or None}} from cells like 'PICK IMG_2296 | natural: 1 | high: 4 | ...'.
    Anything that isn't a number (blank, or a note like 'no close angle') means: skip that angle."""
    picks = {}
    for cell in json.loads(Path(path).read_text(encoding="utf-8"))["cells"]:
        text = "".join(cell["source"]).strip()
        if cell["cell_type"] != "markdown" or not text.startswith("PICK "):
            continue
        head, *parts = [p.strip() for p in text.split("|")]
        stem = head.split()[1]
        picks[stem] = {}
        for part in parts:
            angle, _, value = (x.strip() for x in part.partition(":"))
            try:
                picks[stem][angle] = float(value)
            except ValueError:
                picks[stem][angle] = None
                if value:
                    print(f"  note: {stem} {angle} = '{value}' -> skipped")
    return picks


def sharpness(frame):
    small = cv2.cvtColor(cv2.resize(frame, (540, 960), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    return float(cv2.Laplacian(small, cv2.CV_64F).var())


def from_picks(video, times):
    """{angle: seconds} -> {angle: (frame index, frame, sharpness)}, plus the video's fps.
    Reads the video front to back, because seeking in phone videos isn't frame-accurate."""
    cap = cv2.VideoCapture(str(video))
    fps = cap.get(cv2.CAP_PROP_FPS)
    windows = {s: (round((t - PICK_WINDOW_S) * fps), round((t + PICK_WINDOW_S) * fps)) for s, t in times.items()}
    last = max(b for _, b in windows.values())
    best, i = {}, 0
    while i <= last and cap.grab():
        hits = [s for s, (a, b) in windows.items() if a <= i <= b]
        if hits:
            _, frame = cap.retrieve()  # upright: OpenCV applies the phone's rotation flag
            sh = sharpness(frame)
            for s in hits:
                if s not in best or sh > best[s][2]:
                    best[s] = (i, frame, sh)
        i += 1
    cap.release()
    return best, fps


def main(session, notebook=None):
    session = Path(session)
    picks_json = session / "frames" / "picks.json"
    notebook = Path(notebook) if notebook else ROOT / "data" / "derived" / f"pick_frames_{session.name}.ipynb"
    if notebook.exists():
        print(f"reading picks from {notebook}")
        picks = read_pick_notebook(notebook)
        if not any(t is not None for p in picks.values() for t in p.values()):
            sys.exit("the pick notebook has no times in it yet (was it saved?); nothing changed")
        picks_json.parent.mkdir(parents=True, exist_ok=True)
        picks_json.write_text(json.dumps(picks, indent=1))
    elif picks_json.exists():
        print(f"no pick notebook; using {picks_json}")
        picks = json.loads(picks_json.read_text())
    else:
        sys.exit(f"no picks found: make and fill in {notebook} first (scripts/review_notebooks.py pick)")

    rows = []
    for kind, angles in STOPS.items():
        out_dir = session / "frames" / kind.replace("video_", "")
        out_dir.mkdir(parents=True, exist_ok=True)
        for video in videos(session / kind):
            times = {a: t for a, t in picks.get(video.stem, {}).items() if t is not None}
            unknown = set(times) - set(angles)
            if unknown:
                print(f"  WARNING {video.stem}: unknown angle(s) {sorted(unknown)} ignored")
            times = {a: t for a, t in times.items() if a in angles}
            if not times:
                print(f"  WARNING {kind}/{video.name}: no picked times, skipped (old frames left as they were)")
                continue
            for old in out_dir.glob(f"{video.stem}_*.jpg"):
                old.unlink()
            found, fps = from_picks(video, times)
            for angle in angles:
                if angle not in found:
                    continue
                i, frame, sh = found[angle]
                out = out_dir / f"{video.stem}_{angles.index(angle) + 1}_{angle}.jpg"
                cv2.imwrite(str(out), frame, [cv2.IMWRITE_JPEG_QUALITY, 92])
                rows.append(dict(frame=out.relative_to(session).as_posix(), video=f"{kind}/{video.name}", angle=angle,
                                 picked_s=times[angle], time_s=round(i / fps, 2), sharpness=round(sh, 1)))
            print(f"{kind}/{video.name}: " + "  ".join(f"{a}@{found[a][0] / fps:.1f}s" for a in angles if a in found),
                  flush=True)

    if not rows:
        sys.exit("no frames saved: check that the PICK cells have times in them")
    with open(session / "frames" / "keyframes.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} frames -> {session / 'frames'}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
