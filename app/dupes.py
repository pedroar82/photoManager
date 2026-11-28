"""Duplicate finder.

- Exact duplicates: identical file content (same size, then same SHA-1).
- Visual duplicates: the same picture saved differently (resized, re-compressed, HEIC vs JPG).
  Found with a 64-bit "difference hash" of the thumbnail; candidates are confirmed with the
  AI embedding so plain/blank images (e.g. white screenshots) don't get grouped by accident.
Burst shots and similar-but-different photos are deliberately NOT treated as duplicates."""
import hashlib

import numpy as np
from PIL import Image

from . import ai, db

MAX_BITS = 3          # dHash bits allowed to differ (4 bands x 16 bits => guaranteed recall)
MIN_CLIP_SIM = 0.93   # AI confirmation for visual matches
MAX_COLOR_DIFF = 6.0  # mean per-pixel difference (0-255) of tiny color thumbnails: rejects edits
COPY_MARKERS = (" copy", "- copy", "(1)", "(2)", "(3)", "_copy", " cópia", "- cópia")
FORMAT_RANK = {"RAW": 5, "HEIF": 4, "HEIC": 4, "PNG": 3, "TIFF": 3, "JPEG": 2, "MPO": 2, "WEBP": 1}


def dhash(thumb_path) -> str | None:
    try:
        with Image.open(thumb_path) as im:
            g = np.asarray(im.convert("L").resize((9, 8), Image.LANCZOS), dtype=np.int16)
    except Exception:
        return None
    bits = (g[:, 1:] > g[:, :-1]).flatten()
    # Flat images (all same) give 0 or near-0 hashes that would match each other: skip them
    if bits.sum() <= 2 or bits.sum() >= 62:
        return None
    return f"{int(''.join('1' if b else '0' for b in bits), 2):016x}"


def _sha1(path) -> str | None:
    h = hashlib.sha1()
    try:
        with open(path, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
    except OSError:
        return None
    return h.hexdigest()


class _UF:
    def __init__(self):
        self.p = {}

    def find(self, a):
        self.p.setdefault(a, a)
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.p[max(ra, rb)] = min(ra, rb)


def find_groups() -> list[list[int]]:
    with db.ro() as con:
        rows = [dict(r) for r in con.execute(
            "SELECT id, path, size, kind, duration, dhash, sha1 FROM photos "
            "WHERE hidden=0 AND error IS NULL AND processed=1")]
        ignored = {(r[0], r[1]) for r in con.execute("SELECT a, b FROM dup_ignored")}
    by_id = {r["id"]: r for r in rows}
    uf = _UF()
    edges = []

    # 1) exact copies: same size -> compare content hash (cached in DB)
    by_size: dict[int, list] = {}
    for r in rows:
        if r["size"]:
            by_size.setdefault(r["size"], []).append(r)
    new_hashes = []
    for same in by_size.values():
        if len(same) < 2:
            continue
        by_hash: dict[str, list] = {}
        for r in same:
            if not r["sha1"]:
                r["sha1"] = _sha1(r["path"])
                if r["sha1"]:
                    new_hashes.append((r["sha1"], r["id"]))
            if r["sha1"]:
                by_hash.setdefault(r["sha1"], []).append(r["id"])
        for ids in by_hash.values():
            edges += [(ids[0], i) for i in ids[1:]]
    if new_hashes:
        with db.tx() as con:
            con.executemany("UPDATE photos SET sha1=? WHERE id=?", new_hashes)

    # 2) visual copies: multi-index hashing on 4 bands of 16 bits
    hashed = [(r["id"], int(r["dhash"], 16)) for r in rows if r["dhash"]]
    buckets: dict[tuple, list] = {}
    for pid, h in hashed:
        for band in range(4):
            buckets.setdefault((band, (h >> (16 * band)) & 0xFFFF), []).append((pid, h))
    candidates = set()
    for items in buckets.values():
        if len(items) < 2 or len(items) > 400:  # huge buckets are featureless images
            continue
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                (a, ha), (b, hb) = items[i], items[j]
                if bin(ha ^ hb).count("1") <= MAX_BITS:
                    candidates.add((min(a, b), max(a, b)))
    if candidates:
        scores_needed = {i for pair in candidates for i in pair}
        vecs = _vectors(scores_needed)
        colors = {i: _color_sig(i) for i in scores_needed}
        for a, b in candidates:
            ra, rb = by_id[a], by_id[b]
            if ra["kind"] != rb["kind"]:
                continue
            if ra["kind"] == "video" and abs((ra["duration"] or 0) - (rb["duration"] or 0)) > 1:
                continue
            if a in vecs and b in vecs and float(vecs[a] @ vecs[b]) < MIN_CLIP_SIM:
                continue
            ca, cb = colors.get(a), colors.get(b)
            if ca is None or cb is None or float(np.abs(ca - cb).mean()) > MAX_COLOR_DIFF:
                continue
            edges.append((a, b))

    for a, b in edges:
        if (min(a, b), max(a, b)) not in ignored:
            uf.union(a, b)
    groups: dict[int, list] = {}
    for pid in {i for e in edges for i in e}:
        groups.setdefault(uf.find(pid), []).append(pid)
    out = []
    for g in groups.values():
        # drop members the user marked as "not a duplicate" of everyone else in the group
        g = [i for i in g if any((min(i, j), max(i, j)) not in ignored for j in g if j != i)]
        if len(g) > 1:
            out.append(sorted(g))
    return out


def _color_sig(photo_id):
    try:
        with Image.open(db.thumb_path(photo_id, "t")) as im:
            return np.asarray(im.convert("RGB").resize((8, 8), Image.BOX), dtype=np.float32)
    except Exception:
        return None


def _vectors(ids) -> dict[int, np.ndarray]:
    if not ids:
        return {}
    with db.ro() as con:
        rows = con.execute(f"SELECT photo_id, vec FROM embeddings WHERE model=? AND photo_id IN "
                           f"({','.join('?' * len(ids))})", (ai.MODEL_ID, *ids)).fetchall()
    return {r[0]: np.frombuffer(r[1], dtype=np.float16).astype(np.float32) for r in rows}


def best_first(items: list[dict]) -> list[dict]:
    """Order a group so the copy worth keeping comes first:
    most pixels, then best format (RAW/HEIC over JPEG), then has location, then biggest file."""
    def key(p):
        return (-(p["width"] or 0) * (p["height"] or 0),
                -FORMAT_RANK.get((p["fmt"] or "").upper(), 0),
                0 if p["lat"] is not None else 1,
                1 if any(m in p["filename"].lower() for m in COPY_MARKERS) else 0,
                -(p["size"] or 0),
                p["id"])
    return sorted(items, key=key)
