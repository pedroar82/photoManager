"""People: face detection (YuNet), face fingerprints (SFace) and grouping into persons.

Both models are small ONNX files from the OpenCV model zoo and run on CPU, offline.
Grouping is incremental: new faces join an existing person when they match, so names
and manual corrections are never lost when new photos are added."""
import threading

import cv2
import numpy as np
from PIL import Image

from . import db

DETECTOR = "face_detection_yunet_2023mar.onnx"
RECOGNIZER = "face_recognition_sface_2021dec.onnx"

DETECT_LONG_SIDE = 1600    # detection resolution (preview is 2048)
MIN_FACE_PX = 40           # ignore tiny background faces (in preview pixels)
MIN_SCORE = 0.85           # detector confidence
MATCH_PERSON = 0.42        # cosine similarity to a person's average face to join them
MATCH_NEW = 0.45           # similarity to join a new group being formed
MIN_GROUP = 3              # a new person needs at least this many faces (like iPhone)

_lock = threading.Lock()
_det = None
_rec = None


def _models():
    global _det, _rec
    with _lock:
        if _det is None:
            _det = cv2.FaceDetectorYN.create(str(db.MODELS_DIR / DETECTOR), "", (320, 320),
                                             MIN_SCORE, 0.3, 5000)
            _rec = cv2.FaceRecognizerSF.create(str(db.MODELS_DIR / RECOGNIZER), "")
    return _det, _rec


def _read(path) -> np.ndarray | None:
    # np.fromfile + imdecode handles non-ASCII Windows paths (cv2.imread does not)
    data = np.fromfile(str(path), dtype=np.uint8)
    return cv2.imdecode(data, cv2.IMREAD_COLOR) if data.size else None


def detect(photo_id: int) -> list[dict]:
    """Find faces in a photo's preview image. Returns boxes (relative) + fingerprints."""
    img = _read(db.thumb_path(photo_id, "p"))
    if img is None:
        return []
    h, w = img.shape[:2]
    scale = min(1.0, DETECT_LONG_SIDE / max(h, w))
    small = cv2.resize(img, (round(w * scale), round(h * scale))) if scale < 1 else img
    det, rec = _models()
    with _lock:  # OpenCV DNN objects are not thread-safe
        det.setInputSize((small.shape[1], small.shape[0]))
        _, found = det.detect(small)
        if found is None:
            return []
        out = []
        for row in found:
            fx, fy, fw, fh = row[:4] / scale
            if min(fw, fh) < MIN_FACE_PX or row[14] < MIN_SCORE:
                continue
            full = row.copy()
            full[:14] = row[:14] / scale  # box + 5 landmarks back to preview coordinates
            aligned = rec.alignCrop(img, full)
            vec = rec.feature(aligned).flatten().astype(np.float32)
            vec /= np.linalg.norm(vec) + 1e-9
            out.append({"x": max(0.0, float(fx) / w), "y": max(0.0, float(fy) / h),
                        "w": float(fw) / w, "h": float(fh) / h,
                        "score": float(row[14]), "vec": vec})
    return out


def _centroids(con):
    rows = con.execute("SELECT person_id, vec FROM faces WHERE person_id IS NOT NULL").fetchall()
    groups: dict[int, list] = {}
    for r in rows:
        groups.setdefault(r[0], []).append(np.frombuffer(r[1], dtype=np.float32))
    ids = list(groups)
    if not ids:
        return [], np.zeros((0, 128), np.float32)
    mat = np.stack([np.mean(groups[i], axis=0) for i in ids])
    mat /= np.linalg.norm(mat, axis=1, keepdims=True) + 1e-9
    return ids, mat


def cluster() -> int:
    """Assign unassigned faces to people. Returns number of faces newly assigned."""
    with db.ro() as con:
        pids, cent = _centroids(con)
        rows = con.execute("SELECT id, vec, rejected_person FROM faces WHERE person_id IS NULL "
                           "ORDER BY score DESC").fetchall()
    if not rows:
        return 0
    ids = [r[0] for r in rows]
    rejected = [r[2] for r in rows]
    vecs = np.stack([np.frombuffer(r[1], dtype=np.float32) for r in rows])
    assign: dict[int, int] = {}

    # 1) join existing people
    leftover = []
    sims = vecs @ cent.T if len(pids) else None
    for k, fid in enumerate(ids):
        chosen = None
        if sims is not None:
            for j in np.argsort(-sims[k])[:3]:
                if sims[k, j] < MATCH_PERSON:
                    break
                if pids[j] != rejected[k]:
                    chosen = pids[j]
                    break
        if chosen is None:
            leftover.append(k)
        else:
            assign[fid] = chosen

    # 2) group the rest among themselves (leader clustering with running averages)
    groups: list[list[int]] = []
    sums = np.zeros((0, 128), np.float32)
    for k in leftover:
        v = vecs[k]
        if len(groups):
            c = sums / (np.linalg.norm(sums, axis=1, keepdims=True) + 1e-9)
            s = c @ v
            j = int(np.argmax(s))
            if s[j] >= MATCH_NEW:
                groups[j].append(k)
                sums[j] += v
                continue
        groups.append([k])
        sums = np.vstack([sums, v[None, :]])

    with db.tx() as con:
        for fid, pid in assign.items():
            con.execute("UPDATE faces SET person_id=? WHERE id=?", (pid, fid))
        new = 0
        for g in groups:
            if len(g) < MIN_GROUP:
                continue
            pid = con.execute("INSERT INTO persons(name) VALUES(NULL)").lastrowid
            con.executemany("UPDATE faces SET person_id=? WHERE id=?", [(pid, ids[k]) for k in g])
            new += len(g)
        # people left with no faces (e.g. after deletes) disappear unless named
        con.execute("DELETE FROM persons WHERE name IS NULL AND id NOT IN "
                    "(SELECT DISTINCT person_id FROM faces WHERE person_id IS NOT NULL)")
    return len(assign) + new


def face_crop(face_id: int):
    """Square crop around a face, cached on disk."""
    out = db.face_path(face_id)
    if out.exists():
        return out
    with db.ro() as con:
        r = con.execute("SELECT photo_id, x, y, w, h FROM faces WHERE id=?", (face_id,)).fetchone()
    if not r:
        return None
    with Image.open(db.thumb_path(r["photo_id"], "p")) as im:
        W, H = im.size
        cx, cy = (r["x"] + r["w"] / 2) * W, (r["y"] + r["h"] / 2) * H
        side = max(r["w"] * W, r["h"] * H) * 1.7
        box = (max(0, cx - side / 2), max(0, cy - side / 2), min(W, cx + side / 2), min(H, cy + side / 2))
        crop = im.crop(tuple(round(v) for v in box)).convert("RGB")
        crop.thumbnail((256, 256), Image.LANCZOS)
        out.parent.mkdir(parents=True, exist_ok=True)
        crop.save(out, "JPEG", quality=86)
    return out
