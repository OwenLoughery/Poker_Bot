"""Move a session's frames in and out of Label Studio, for drawing corner boxes.

    python scripts/label_studio.py setup  data/raw/own/<session>
        Creates a Label Studio project with every frame of the session, the cards (left to right) shown above
        each image, and the draft boxes from scripts/draft_boxes.py already drawn in.
    python scripts/label_studio.py export data/raw/own/<session>
        Saves the finished boxes as YOLO label files: <session>/labels/<frame>.txt (+ classes.txt).

Label Studio must be running, started with local file serving enabled and its document root set to
data/raw/own (see LABEL_STUDIO_LOCAL_FILES_* in Label Studio's docs). Set LABEL_STUDIO_URL (default
http://localhost:8080) and LABEL_STUDIO_TOKEN (your Personal Access Token from Account & Settings).
"""

import json
import os
import sys
import urllib.request
from pathlib import Path

import pandas as pd
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
URL = os.environ.get("LABEL_STUDIO_URL", "http://localhost:8080").rstrip("/")
TOKEN = os.environ.get("LABEL_STUDIO_TOKEN", "")
OWN = ROOT / "data" / "raw" / "own"  # Label Studio's local-files document root
SHOW_ORDER = [r + s for s in "shdc" for r in ["A", "K", "Q", "J", "10", "9", "8", "7", "6", "5", "4", "3", "2"]]
CLASSES = sorted(SHOW_ORDER)  # class numbers: same order as the model ('10c', '10d', ..., '9s', 'Ac', ..., 'Qs')


def send(method, path, body=None, auth=None):
    headers = {"Content-Type": "application/json"} | ({"Authorization": auth} if auth else {})
    req = urllib.request.Request(URL + path, method=method, headers=headers,
                                 data=None if body is None else json.dumps(body).encode())
    try:
        with urllib.request.urlopen(req) as r:
            return json.loads(r.read() or "null")
    except urllib.error.HTTPError as e:
        sys.exit(f"Label Studio said {e.code} to {method} {path}:\n{e.read().decode()[:2000]}")


_auth = None


def api(method, path, body=None):
    """Label Studio's personal access token is long-lived; each run trades it for a short-lived access key."""
    global _auth
    if _auth is None:
        _auth = "Bearer " + send("POST", "/api/token/refresh/", dict(refresh=TOKEN))["access"]
    return send(method, path, body, _auth)


def label_config():
    labels = "\n".join(f'    <Label value="{c}"/>' for c in SHOW_ORDER)
    return f"""<View>
  <Header value="$title"/>
  <Image name="image" value="$image" zoom="true" zoomControl="true"/>
  <RectangleLabels name="label" toName="image" showInline="true">
{labels}
  </RectangleLabels>
</View>"""


def setup(session):
    drafts = ROOT / "data" / "derived" / f"drafts_{session.name}" / "labels"
    cards = pd.read_csv(session / "cards.csv")
    frames = pd.read_csv(session / "frames" / "keyframes.csv").merge(cards[["file", "cards"]], left_on="video", right_on="file")

    title = f"Corners {session.name}"
    if any(p["title"] == title for p in api("GET", "/api/projects?page_size=1000")["results"]):
        sys.exit(f"a project called '{title}' already exists; it may hold your boxes, so nothing was changed")
    project = api("POST", "/api/projects", dict(title=title, label_config=label_config(),
                                                show_collab_predictions=True, model_version="draft"))
    # Label Studio only serves local files that sit inside a local storage it knows about
    api("POST", "/api/storages/localfiles", dict(project=project["id"], title="frames", use_blob_urls=True,
                                                 path=str((session / "frames").resolve())))
    tasks = []
    for r in frames.itertuples():
        path = session / r.frame
        w, h = Image.open(path).size
        result = []
        draft = drafts / f"{path.stem}.txt"
        for line in (draft.read_text().splitlines() if draft.exists() else []):
            c, xc, yc, bw, bh = line.split()
            xc, yc, bw, bh = (float(v) * 100 for v in (xc, yc, bw, bh))  # Label Studio uses percent of the image
            result.append(dict(from_name="label", to_name="image", type="rectanglelabels", original_width=w,
                               original_height=h, image_rotation=0,
                               value=dict(x=xc - bw / 2, y=yc - bh / 2, width=bw, height=bh, rotation=0,
                                          rectanglelabels=[CLASSES[int(c)]])))
        rel = path.resolve().relative_to(OWN.resolve()).as_posix()
        title = f"Cards, left to right:  {r.cards}      ({r.angle}, {path.stem})"
        tasks.append(dict(data=dict(image=f"/data/local-files/?d={rel}", title=title, cards=r.cards, angle=r.angle,
                                    frame=path.stem),
                          predictions=[dict(model_version="draft", result=result)] if result else []))
    api("POST", f"/api/projects/{project['id']}/import", tasks)
    print(f"project {project['id']}: {len(tasks)} frames, {sum(len(t['predictions'][0]['result']) for t in tasks if t['predictions'])} "
          f"draft boxes -> {URL}/projects/{project['id']}")


def export(session):
    title = f"Corners {session.name}"
    projects = [p for p in api("GET", "/api/projects?page_size=1000")["results"] if p["title"] == title]
    if not projects:
        sys.exit(f"no Label Studio project called '{title}'")
    tasks = api("GET", f"/api/projects/{projects[0]['id']}/export?exportType=JSON")
    out = session / "labels"
    out.mkdir(exist_ok=True)
    (out / "classes.txt").write_text("\n".join(CLASSES) + "\n", newline="\n")
    done = 0
    for t in tasks:
        anns = [a for a in t["annotations"] if not a.get("was_cancelled")]
        if not anns:
            continue  # not labeled yet: write nothing, so it can't pass for "no cards here"
        lines = []
        for r in anns[-1]["result"]:
            if r.get("type") != "rectanglelabels":
                continue
            v = r["value"]
            xc, yc = (v["x"] + v["width"] / 2) / 100, (v["y"] + v["height"] / 2) / 100
            lines.append(f"{CLASSES.index(v['rectanglelabels'][0])} {xc:.6f} {yc:.6f} {v['width'] / 100:.6f} {v['height'] / 100:.6f}")
        (out / f"{t['data']['frame']}.txt").write_text("\n".join(lines) + ("\n" if lines else ""), newline="\n")
        done += 1
    print(f"{done} labeled frames exported -> {out}  (skipped and unlabeled frames get no file)")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("setup", "export"):
        sys.exit(__doc__)
    if not TOKEN:
        sys.exit("set LABEL_STUDIO_TOKEN first (Label Studio: Account & Settings -> Personal Access Token)")
    {"setup": setup, "export": export}[sys.argv[1]](Path(sys.argv[2]))
