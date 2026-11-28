"""Background library indexer: scan folders -> metadata + thumbnails -> places -> AI embeddings."""
import os
import threading
import time
import traceback
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

from . import ai, db, dupes, faces, geo, media

SKIP_DIRS = {"$recycle.bin", "system volume information", ".thumbnails", "@eadir", ".trash"}


class Indexer:
    def __init__(self):
        self._thread = None
        self._again = threading.Event()
        self.status = {"state": "idle", "done": 0, "total": 0, "message": "", "error": None}

    # ------------------------------------------------------------------ control
    def start(self):
        """Run an index pass now (or right after the current one finishes)."""
        if self._thread and self._thread.is_alive():
            self._again.set()
            return
        self._thread = threading.Thread(target=self._run, daemon=True, name="indexer")
        self._thread.start()

    def busy(self) -> bool:
        return bool(self._thread and self._thread.is_alive())

    def _set(self, state, message="", done=0, total=0):
        self.status.update(state=state, message=message, done=done, total=total)

    def _run(self):
        while True:
            self._again.clear()
            try:
                self.status["error"] = None
                self.scan()
                self.process()
                self.pair_live_photos()
                self.backfill_dhash()
                self.embed()
                self.find_faces()
                self._set("idle", "Up to date")
            except Exception as e:  # keep the app alive, surface the error
                traceback.print_exc()
                self.status["error"] = str(e)
                self._set("idle", "Indexing stopped with an error")
            if not self._again.is_set():
                break

    # ------------------------------------------------------------------ 1. scan
    def scan(self):
        self._set("scanning", "Looking for photos…")
        found = {}
        for root in db.get_roots():
            if not os.path.isdir(root):
                continue
            for dirpath, dirnames, filenames in os.walk(root):
                dirnames[:] = [d for d in dirnames
                               if not d.startswith(".") and d.lower() not in SKIP_DIRS]
                for fn in filenames:
                    if fn.startswith("._") or not media.kind_for(fn):
                        continue
                    p = os.path.normpath(os.path.join(dirpath, fn))
                    try:
                        st = os.stat(p)
                    except OSError:
                        continue
                    found[p] = (st.st_size, st.st_mtime)
                self.status["message"] = f"Looking for photos… {len(found):,} found"

        with db.ro() as con:
            known = {r["path"]: r for r in con.execute(
                "SELECT id, path, size, mtime, filename, taken_at FROM photos")}

        new_paths = [p for p in found if p not in known]
        changed = [p for p, (size, mtime) in found.items()
                   if p in known and (known[p]["size"] != size or abs((known[p]["mtime"] or 0) - mtime) > 1)]
        missing = [r for p, r in known.items() if p not in found]

        with db.tx() as con:
            # A file that disappeared and reappeared elsewhere with the same name and size was
            # moved outside the app: keep its id so albums and favorites survive.
            by_key = {(r["filename"].lower(), r["size"]): r for r in missing}
            moved = set()
            for p in list(new_paths):
                size, mtime = found[p]
                r = by_key.pop((os.path.basename(p).lower(), size), None)
                if r:
                    con.execute("UPDATE photos SET path=?, folder=?, filename=?, mtime=? WHERE id=?",
                                (p, os.path.dirname(p), os.path.basename(p), mtime, r["id"]))
                    moved.add(r["id"])
                    new_paths.remove(p)
            gone = [r["id"] for r in missing if r["id"] not in moved]
            for pid in gone:
                remove_faces(con, pid)
                con.execute("DELETE FROM photos WHERE id=?", (pid,))
                con.execute("UPDATE photos SET live_video=NULL WHERE live_video=?", (pid,))
                for k in ("t", "p"):
                    db.thumb_path(pid, k).unlink(missing_ok=True)
            for p in new_paths:
                size, mtime = found[p]
                con.execute("INSERT INTO photos(path, folder, filename, size, mtime, kind) VALUES(?,?,?,?,?,?)",
                            (p, os.path.dirname(p), os.path.basename(p), size, mtime, media.kind_for(p)))
            for p in changed:
                pid = known[p]["id"]
                con.execute("UPDATE photos SET size=?, mtime=?, processed=0, embedded=0, faces_done=0, "
                            "dhash=NULL, sha1=NULL, error=NULL WHERE id=?", (*found[p], pid))
                con.execute("DELETE FROM embeddings WHERE photo_id=?", (pid,))
                remove_faces(con, pid)
        if gone or changed:
            ai.index.invalidate()

    # ------------------------------------------------------------------ 2. metadata + thumbnails
    def process(self):
        with db.ro() as con:
            rows = [dict(r) for r in con.execute(
                "SELECT id, path, kind FROM photos WHERE processed=0 ORDER BY id")]
        if not rows:
            return
        total = len(rows)
        self._set("processing", "Reading photos and creating thumbnails…", 0, total)
        workers = max(2, min(6, (os.cpu_count() or 4) - 1))
        done = 0
        pending_geo = []
        with ThreadPoolExecutor(workers) as pool:
            for chunk_start in range(0, total, 64):
                chunk = rows[chunk_start:chunk_start + 64]
                results = list(pool.map(self._process_one, chunk))
                with db.tx() as con:
                    for r in results:
                        cols = ", ".join(f"{k}=?" for k in r if k != "id")
                        con.execute(f"UPDATE photos SET {cols} WHERE id=?",
                                    [v for k, v in r.items() if k != "id"] + [r["id"]])
                        if r.get("lat") is not None:
                            pending_geo.append((r["id"], r["lat"], r["lon"]))
                done += len(chunk)
                self._set("processing", "Reading photos and creating thumbnails…", done, total)
        self.geocode(pending_geo)

    def _process_one(self, row) -> dict:
        pid, path = row["id"], row["path"]
        out = {"id": pid, "processed": 1, "error": None}
        t_out, p_out = db.thumb_path(pid, "t"), db.thumb_path(pid, "p")
        try:
            if row["kind"] == "video":
                meta = media.video_metadata(path)
                media.video_thumbs(path, meta.get("duration"), t_out, p_out)
                out["fmt"] = os.path.splitext(path)[1].strip(".").upper()
            else:
                meta = media.photo_metadata(path)
                w, h, fmt = media.make_thumbs(path, t_out, p_out)
                meta.update(width=w, height=h)
                out["fmt"] = fmt
            out["dhash"] = dupes.dhash(t_out) or ""
            out.update({k: meta.get(k) for k in
                        ("taken_at", "lat", "lon", "make", "model", "lens", "width", "height", "duration")})
        except Exception as e:
            out["error"] = f"{type(e).__name__}: {e}"[:300]
        if not out.get("taken_at"):
            try:
                out["taken_at"] = media.file_date(path)
            except OSError:
                pass
        if out.get("taken_at"):
            out["year"], out["month"] = int(out["taken_at"][:4]), int(out["taken_at"][5:7])
        return out

    def geocode(self, items):
        if not items:
            return
        self._set("places", "Finding places…", 0, len(items))
        places = geo.lookup_many([(lat, lon) for _, lat, lon in items])
        with db.tx() as con:
            for (pid, _, _), pl in zip(items, places):
                con.execute("UPDATE photos SET city=?, region=?, country=? WHERE id=?",
                            (pl["city"], pl["region"], pl["country"], pid))

    # ------------------------------------------------------------------ 3. Live Photos
    def pair_live_photos(self):
        """IMG_1234.HEIC + IMG_1234.MOV (short clip) in the same folder = one Live Photo."""
        with db.tx() as con:
            rows =con.execute("SELECT id, folder, filename, kind, duration, live_video FROM photos").fetchall()
            photos, videos = {}, {}
            for r in rows:
                key = (r["folder"].lower(), os.path.splitext(r["filename"])[0].lower())
                if r["kind"] == "photo":
                    photos[key] = r
                elif (r["duration"] or 0) <= 4.5:
                    videos[key] = r
            for key, v in videos.items():
                p = photos.get(key)
                if p and p["live_video"] != v["id"]:
                    con.execute("UPDATE photos SET live_video=? WHERE id=?", (v["id"], p["id"]))
                    con.execute("UPDATE photos SET hidden=1 WHERE id=?", (v["id"],))

    # ------------------------------------------------------------------ 4. AI embeddings
    def embed(self):
        with db.ro() as con:
            rows = con.execute("SELECT id FROM photos WHERE embedded=0 AND processed=1 AND hidden=0 "
                               "AND error IS NULL ORDER BY taken_at DESC").fetchall()
        ids = [r["id"] for r in rows]
        if not ids:
            return
        total = len(ids)
        self._set("analyzing", "Loading AI model (first time downloads ~600 MB)…", 0, total)
        ai.load()
        done = 0
        batch = 16
        t0 = time.time()
        for i in range(0, total, batch):
            chunk = ids[i:i + batch]
            images, ok_ids = [], []
            for pid in chunk:
                try:
                    with Image.open(db.thumb_path(pid, "t")) as im:
                        images.append(im.convert("RGB"))
                    ok_ids.append(pid)
                except Exception:
                    pass
            vecs = ai.embed_images(images) if images else []
            with db.tx() as con:
                for pid, v in zip(ok_ids, vecs):
                    con.execute("INSERT OR REPLACE INTO embeddings(photo_id, model, vec) VALUES(?,?,?)",
                                (pid, ai.MODEL_ID, v.tobytes()))
                con.executemany("UPDATE photos SET embedded=1 WHERE id=?", [(p,) for p in chunk])
            done += len(chunk)
            rate = done / max(0.1, time.time() - t0)
            self._set("analyzing", f"Analyzing photo content… ({rate:.1f}/s)", done, total)
        ai.index.invalidate()

    # ------------------------------------------------------------------ 5. duplicates prep
    def backfill_dhash(self):
        with db.ro() as con:
            ids = [r[0] for r in con.execute(
                "SELECT id FROM photos WHERE processed=1 AND error IS NULL AND dhash IS NULL AND hidden=0")]
        if not ids:
            return
        self._set("duplicates", "Preparing duplicate detection…", 0, len(ids))
        for i in range(0, len(ids), 200):
            chunk = ids[i:i + 200]
            # flat images get no hash: store '' so they are not retried every time
            vals = [(dupes.dhash(db.thumb_path(pid, "t")) or "", pid) for pid in chunk]
            with db.tx() as con:
                con.executemany("UPDATE photos SET dhash=? WHERE id=?", vals)
            self._set("duplicates", "Preparing duplicate detection…", i + len(chunk), len(ids))

    # ------------------------------------------------------------------ 6. people
    def find_faces(self):
        with db.ro() as con:
            ids = [r[0] for r in con.execute(
                "SELECT id FROM photos WHERE kind='photo' AND processed=1 AND error IS NULL "
                "AND hidden=0 AND faces_done=0 ORDER BY taken_at DESC")]
        if ids:
            total = len(ids)
            self._set("faces", "Finding people…", 0, total)
            t0 = time.time()
            for i in range(0, total, 16):
                chunk = ids[i:i + 16]
                found = {}
                for pid in chunk:
                    try:
                        found[pid] = faces.detect(pid)
                    except Exception:
                        traceback.print_exc()
                        found[pid] = []
                with db.tx() as con:
                    for pid, fl in found.items():
                        remove_faces(con, pid)
                        con.executemany(
                            "INSERT INTO faces(photo_id, x, y, w, h, score, vec) VALUES(?,?,?,?,?,?,?)",
                            [(pid, f["x"], f["y"], f["w"], f["h"], f["score"], f["vec"].tobytes()) for f in fl])
                        con.execute("UPDATE photos SET faces_done=1 WHERE id=?", (pid,))
                done = i + len(chunk)
                rate = done / max(0.1, time.time() - t0)
                self._set("faces", f"Finding people… ({rate:.1f}/s)", done, total)
        self._set("faces", "Grouping people…")
        faces.cluster()


def remove_faces(con, photo_id):
    for (fid,) in con.execute("SELECT id FROM faces WHERE photo_id=?", (photo_id,)).fetchall():
        db.face_path(fid).unlink(missing_ok=True)
    con.execute("DELETE FROM faces WHERE photo_id=?", (photo_id,))


indexer = Indexer()
