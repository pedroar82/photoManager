"""HTTP API + static UI. Bound to 127.0.0.1 only: your library is never exposed to the network."""
import os
import shutil
import subprocess
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import ai, db, dupes, faces, media, search
from .indexer import indexer, remove_faces

STATIC_DIR = db.ROOT_DIR / "static"

app = FastAPI(title="Photos")
DESKTOP = {"window": None}  # set by app.desktop when running as a Windows program


@app.middleware("http")
async def _no_stale_ui(request, call_next):
    resp = await call_next(request)
    if request.url.path.startswith("/static/"):
        resp.headers["Cache-Control"] = "no-cache"  # revalidate so UI updates show up immediately
    return resp


@app.on_event("startup")
def _startup():
    db.init()
    if db.get_roots():
        indexer.start()
    # Warm up the AI model in the background so the first search is instant
    import threading
    threading.Thread(target=lambda: (ai.load(), ai.index.count()), daemon=True).start()


# ---------------------------------------------------------------- helpers

COMPACT = "id, taken_at, width, height, kind, favorite, live_video, duration, city, country"


def compact(rows):
    return [{"id": r["id"], "t": r["taken_at"], "w": r["width"], "h": r["height"],
             "v": 1 if r["kind"] == "video" else 0, "f": r["favorite"],
             "l": 1 if r["live_video"] else 0, "d": r["duration"],
             "p": r["city"] or r["country"]} for r in rows]


def get_photo(con, pid):
    r = con.execute("SELECT * FROM photos WHERE id=?", (pid,)).fetchone()
    if not r:
        raise HTTPException(404, "Photo not found")
    return r


def inside_roots(path: str) -> bool:
    p = os.path.normcase(os.path.abspath(path))
    for root in db.get_roots():
        r = os.path.normcase(os.path.abspath(root))
        if p == r or p.startswith(r.rstrip("\\/") + os.sep):
            return True
    return False


class Ids(BaseModel):
    ids: list[int]


class FavBody(Ids):
    value: bool


class MoveBody(Ids):
    folder: str


class NameBody(BaseModel):
    name: str


class AlbumPatch(BaseModel):
    name: str | None = None
    cover_id: int | None = None


class NewFolder(BaseModel):
    parent: str
    name: str


class RootsBody(BaseModel):
    roots: list[str]


# ---------------------------------------------------------------- library

@app.get("/api/status")
def status():
    with db.ro() as con:
        counts = con.execute(
            "SELECT SUM(error IS NULL) total, SUM(kind='photo' AND error IS NULL) photos, "
            "SUM(kind='video' AND error IS NULL) videos, SUM(embedded AND error IS NULL) embedded, "
            "SUM(error IS NOT NULL) errors FROM photos WHERE hidden=0").fetchone()
    return {"indexer": indexer.status, "busy": indexer.busy(), "roots": db.get_roots(),
            "counts": dict(counts)}


@app.get("/api/photos")
def list_photos(favorites: bool = False, videos: bool = False, live: bool = False,
                album: int | None = None, folder: str | None = None,
                year: int | None = None, month: int | None = None,
                city: str | None = None, region: str | None = None, country: str | None = None,
                recursive: bool = False, person: int | None = None):
    where, args = ["p.hidden=0", "p.error IS NULL"], []
    join = ""
    order = "p.taken_at DESC"
    if favorites:
        where.append("p.favorite=1")
    if videos:
        where.append("p.kind='video'")
    if live:
        where.append("p.live_video IS NOT NULL")
    if album is not None:
        join = "JOIN album_photos ap ON ap.photo_id=p.id"
        where.append("ap.album_id=?"); args.append(album)
        order = "p.taken_at ASC"
    if folder is not None:
        if recursive:
            where.append("(p.folder=? OR p.folder LIKE ?)")
            args += [folder, folder.rstrip("\\") + "\\%"]
        else:
            where.append("p.folder=?"); args.append(folder)
    if person is not None:
        where.append("p.id IN (SELECT photo_id FROM faces WHERE person_id=?)"); args.append(person)
    for col, v in (("year", year), ("month", month), ("city", city), ("region", region),
                   ("country", country)):
        if v is not None:
            where.append(f"p.{col}=?"); args.append(v)
    sql = (f"SELECT {', '.join('p.' + c.strip() for c in COMPACT.split(','))} FROM photos p {join} "
           f"WHERE {' AND '.join(where)} ORDER BY {order}")
    with db.ro() as con:
        return compact(con.execute(sql, args).fetchall())


@app.get("/api/photo/{pid}")
def photo_detail(pid: int):
    with db.ro() as con:
        r = dict(get_photo(con, pid))
        r["albums"] = [dict(a) for a in con.execute(
            "SELECT a.id, a.name FROM albums a JOIN album_photos ap ON ap.album_id=a.id "
            "WHERE ap.photo_id=? ORDER BY a.name", (pid,))]
        r["people"] = [dict(f) for f in con.execute(
            "SELECT f.id face_id, f.person_id, p.name FROM faces f LEFT JOIN persons p ON p.id=f.person_id "
            "WHERE f.photo_id=? ORDER BY f.x", (pid,))]
    r["native"] = (r.get("fmt") or "").upper() in media.BROWSER_NATIVE
    return r


def _thumb(pid: int, kind: str):
    p = db.thumb_path(pid, kind)
    if not p.exists():
        raise HTTPException(404)
    return FileResponse(p, media_type="image/jpeg",
                        headers={"Cache-Control": "public, max-age=604800, immutable"})


@app.get("/thumb/{pid}")
def thumb(pid: int):
    return _thumb(pid, "t")


@app.get("/preview/{pid}")
def preview(pid: int):
    return _thumb(pid, "p")


VIDEO_TYPES = {".mov": "video/quicktime", ".mp4": "video/mp4", ".m4v": "video/mp4",
               ".webm": "video/webm", ".mkv": "video/x-matroska", ".3gp": "video/3gpp", ".avi": "video/x-msvideo"}


@app.get("/original/{pid}")
def original(pid: int, download: bool = False):
    with db.ro() as con:
        r = get_photo(con, pid)
    if not os.path.exists(r["path"]):
        raise HTTPException(404, "File is missing on disk")
    ext = os.path.splitext(r["path"])[1].lower()
    # Serving .MOV as mp4 lets Chrome/Edge play iPhone videos (same container family)
    mt = "video/mp4" if ext == ".mov" else VIDEO_TYPES.get(ext)
    if not mt and (r["fmt"] or "").upper() in ("JPEG", "MPO"):
        mt = "image/jpeg"
    return FileResponse(r["path"], media_type=mt,
                        filename=r["filename"] if download else None)


@app.get("/live/{pid}")
def live(pid: int):
    with db.ro() as con:
        r = get_photo(con, pid)
    if not r["live_video"]:
        raise HTTPException(404)
    return original(r["live_video"])


@app.post("/api/photos/favorite")
def favorite(body: FavBody):
    with db.tx() as con:
        con.executemany("UPDATE photos SET favorite=? WHERE id=?",
                        [(1 if body.value else 0, i) for i in body.ids])
    return {"ok": True}


def _companions(con, ids):
    """Include the hidden video half of Live Photos in file operations."""
    rows = con.execute(f"SELECT * FROM photos WHERE id IN ({','.join('?' * len(ids))})", ids).fetchall()
    extra = [r["live_video"] for r in rows if r["live_video"]]
    if extra:
        rows += con.execute(f"SELECT * FROM photos WHERE id IN ({','.join('?' * len(extra))})", extra).fetchall()
    return rows


@app.post("/api/photos/delete")
def delete(body: Ids):
    """Moves files to the Windows Recycle Bin (recoverable), then forgets them."""
    from send2trash import send2trash
    if not body.ids:
        return {"deleted": 0}
    with db.ro() as con:
        rows = _companions(con, body.ids)
    deleted, errors = [], []
    for r in rows:
        try:
            if os.path.exists(r["path"]):
                send2trash(r["path"])
            deleted.append(r["id"])
        except Exception as e:
            errors.append(f"{r['filename']}: {e}")
    with db.tx() as con:
        for pid in deleted:
            remove_faces(con, pid)
            con.execute("DELETE FROM photos WHERE id=?", (pid,))
            con.execute("UPDATE albums SET cover_id=NULL WHERE cover_id=?", (pid,))
            for k in ("t", "p"):
                db.thumb_path(pid, k).unlink(missing_ok=True)
    ai.index.invalidate()
    return {"deleted": len(deleted), "errors": errors}


def _unique_target(folder, filename):
    target = os.path.join(folder, filename)
    stem, ext = os.path.splitext(filename)
    n = 1
    while os.path.exists(target):
        target = os.path.join(folder, f"{stem} ({n}){ext}")
        n += 1
    return target


@app.post("/api/photos/move")
def move(body: MoveBody):
    folder = os.path.normpath(body.folder)
    if not inside_roots(folder) or not os.path.isdir(folder):
        raise HTTPException(400, "Destination must be a folder inside your library")
    with db.ro() as con:
        rows = _companions(con, body.ids)
    moved, errors = 0, []
    for r in rows:
        if os.path.normcase(r["folder"]) == os.path.normcase(folder):
            continue
        try:
            # A Live Photo's video keeps the same base name as its photo
            target = _unique_target(folder, r["filename"])
            shutil.move(r["path"], target)
            st = os.stat(target)
            with db.tx() as con:
                con.execute("UPDATE photos SET path=?, folder=?, filename=?, mtime=? WHERE id=?",
                            (target, folder, os.path.basename(target), st.st_mtime, r["id"]))
            moved += 1
        except Exception as e:
            errors.append(f"{r['filename']}: {e}")
    return {"moved": moved, "errors": errors}


@app.post("/api/photos/{pid}/reveal")
def reveal(pid: int):
    with db.ro() as con:
        r = get_photo(con, pid)
    subprocess.Popen(["explorer", "/select,", r["path"]])
    return {"ok": True}


# ---------------------------------------------------------------- years / places

@app.get("/api/years")
def years():
    with db.ro() as con:
        rows = con.execute("""
            SELECT year, COUNT(*) n,
                   (SELECT id FROM photos q WHERE q.year=p.year AND q.hidden=0 AND q.error IS NULL
                    ORDER BY q.favorite DESC, q.kind='photo' DESC, q.taken_at DESC LIMIT 1) cover
            FROM photos p WHERE hidden=0 AND error IS NULL AND year IS NOT NULL GROUP BY year ORDER BY year DESC""").fetchall()
    return [dict(r) for r in rows]


@app.get("/api/months")
def months(year: int | None = None):
    sql = """SELECT year, month, COUNT(*) n,
                    (SELECT id FROM photos q WHERE q.year=p.year AND q.month=p.month AND q.hidden=0
                     AND q.error IS NULL ORDER BY q.favorite DESC, q.kind='photo' DESC, q.taken_at DESC LIMIT 1) cover,
                    (SELECT COALESCE(city, country) FROM photos q WHERE q.year=p.year AND q.month=p.month
                     AND q.hidden=0 AND COALESCE(city, country) IS NOT NULL
                     GROUP BY COALESCE(city, country) ORDER BY COUNT(*) DESC LIMIT 1) place
             FROM photos p WHERE hidden=0 AND error IS NULL AND year IS NOT NULL {} GROUP BY year, month
             ORDER BY year DESC, month DESC"""
    with db.ro() as con:
        if year:
            rows = con.execute(sql.format("AND year=?"), (year,)).fetchall()
        else:
            rows = con.execute(sql.format("")).fetchall()
    return [dict(r) for r in rows]


@app.get("/api/geo")
def geo_points():
    with db.ro() as con:
        rows = con.execute("SELECT id, lat, lon FROM photos WHERE hidden=0 AND lat IS NOT NULL "
                           "ORDER BY taken_at DESC").fetchall()
    return [[r["id"], round(r["lat"], 5), round(r["lon"], 5)] for r in rows]


@app.get("/api/places")
def places():
    with db.ro() as con:
        rows = con.execute("""
            SELECT country, region, city, COUNT(*) n, MAX(id) cover, AVG(lat) lat, AVG(lon) lon
            FROM photos WHERE hidden=0 AND country IS NOT NULL
            GROUP BY country, region, city ORDER BY n DESC""").fetchall()
    return [dict(r) for r in rows]


@app.get("/api/search")
def do_search(q: str = Query(..., min_length=1)):
    res = search.run(q)
    with db.ro() as con:
        if res["ids"]:
            # Keep relevance order from the search
            placeholders = ",".join("?" * len(res["ids"]))
            rows = {r["id"]: r for r in con.execute(
                f"SELECT {COMPACT} FROM photos WHERE id IN ({placeholders})", res["ids"])}
            res["photos"] = compact([rows[i] for i in res["ids"] if i in rows])
        else:
            res["photos"] = []
    del res["ids"]
    return res


@app.get("/api/suggest")
def suggest():
    """Search suggestions: top places and years."""
    with db.ro() as con:
        pl = [r[0] for r in con.execute(
            "SELECT COALESCE(city, country) c FROM photos WHERE hidden=0 AND c IS NOT NULL "
            "GROUP BY c ORDER BY COUNT(*) DESC LIMIT 8")]
        yrs = [r[0] for r in con.execute(
            "SELECT DISTINCT year FROM photos WHERE year IS NOT NULL ORDER BY year DESC LIMIT 6")]
    return {"places": pl, "years": yrs}


# ---------------------------------------------------------------- albums

@app.get("/api/albums")
def albums():
    with db.ro() as con:
        rows = con.execute("""
            SELECT a.id, a.name, COUNT(ap.photo_id) n,
                   COALESCE(a.cover_id, (SELECT ap2.photo_id FROM album_photos ap2 JOIN photos p ON p.id=ap2.photo_id
                     WHERE ap2.album_id=a.id ORDER BY p.taken_at DESC LIMIT 1)) cover
            FROM albums a LEFT JOIN album_photos ap ON ap.album_id=a.id
            GROUP BY a.id ORDER BY a.name COLLATE NOCASE""").fetchall()
    return [dict(r) for r in rows]


@app.post("/api/albums")
def create_album(body: NameBody):
    name = body.name.strip()
    if not name:
        raise HTTPException(400, "Album name is required")
    with db.tx() as con:
        cur = con.execute("INSERT INTO albums(name) VALUES(?)", (name,))
        return {"id": cur.lastrowid, "name": name}


@app.patch("/api/albums/{aid}")
def update_album(aid: int, body: AlbumPatch):
    with db.tx() as con:
        if body.name is not None and body.name.strip():
            con.execute("UPDATE albums SET name=? WHERE id=?", (body.name.strip(), aid))
        if body.cover_id is not None:
            con.execute("UPDATE albums SET cover_id=? WHERE id=?", (body.cover_id, aid))
    return {"ok": True}


@app.delete("/api/albums/{aid}")
def delete_album(aid: int):
    """Deletes the album only; photos stay in the library."""
    with db.tx() as con:
        con.execute("DELETE FROM albums WHERE id=?", (aid,))
    return {"ok": True}


@app.post("/api/albums/{aid}/add")
def album_add(aid: int, body: Ids):
    with db.tx() as con:
        con.executemany("INSERT OR IGNORE INTO album_photos(album_id, photo_id) VALUES(?,?)",
                        [(aid, i) for i in body.ids])
    return {"ok": True}


@app.post("/api/albums/{aid}/remove")
def album_remove(aid: int, body: Ids):
    with db.tx() as con:
        con.executemany("DELETE FROM album_photos WHERE album_id=? AND photo_id=?",
                        [(aid, i) for i in body.ids])
        if body.ids:
            con.execute(f"UPDATE albums SET cover_id=NULL WHERE id=? AND cover_id IN "
                        f"({','.join('?' * len(body.ids))})", (aid, *body.ids))
    return {"ok": True}


# ---------------------------------------------------------------- folders

@app.get("/api/folders")
def folders():
    """Real folder tree of each library root, with photo counts."""
    with db.ro() as con:
        counts = {os.path.normcase(r[0]): r[1] for r in con.execute(
            "SELECT folder, COUNT(*) FROM photos WHERE hidden=0 AND error IS NULL GROUP BY folder")}

    def walk(path, depth=0):
        node = {"path": path, "name": os.path.basename(path.rstrip("\\/")) or path,
                "count": counts.get(os.path.normcase(path), 0), "children": []}
        if depth < 12:
            try:
                subs = sorted((e for e in os.scandir(path) if e.is_dir() and not e.name.startswith(".")
                               and not e.name.startswith("$")), key=lambda e: e.name.lower())
            except OSError:
                subs = []
            node["children"] = [walk(os.path.normpath(e.path), depth + 1) for e in subs]
        node["total"] = node["count"] + sum(c["total"] for c in node["children"])
        return node

    return [walk(os.path.normpath(r)) for r in db.get_roots() if os.path.isdir(r)]


@app.post("/api/folders")
def create_folder(body: NewFolder):
    name = body.name.strip()
    if not name or any(c in name for c in '\\/:*?"<>|') or name in (".", ".."):
        raise HTTPException(400, "Invalid folder name")
    parent = os.path.normpath(body.parent)
    if not inside_roots(parent):
        raise HTTPException(400, "Folder must be inside your library")
    path = os.path.join(parent, name)
    if os.path.exists(path):
        raise HTTPException(400, "A folder with that name already exists")
    os.makedirs(path)
    return {"path": path}


# ---------------------------------------------------------------- people

class PersonPatch(BaseModel):
    name: str | None = None
    hidden: bool | None = None
    cover_face_id: int | None = None


class MergeBody(BaseModel):
    into: int


class FaceAssign(Ids):
    person_id: int | None = None   # None = "not this person"
    name: str | None = None        # create a new named person


@app.get("/api/people")
def people(hidden: bool = False):
    with db.ro() as con:
        rows = con.execute("""
            SELECT p.id, p.name, p.hidden, COUNT(DISTINCT f.photo_id) n,
                   COALESCE(p.cover_face_id, (SELECT f2.id FROM faces f2 WHERE f2.person_id=p.id
                            ORDER BY f2.score * f2.w DESC LIMIT 1)) cover
            FROM persons p JOIN faces f ON f.person_id=p.id
            JOIN photos ph ON ph.id=f.photo_id AND ph.error IS NULL
            WHERE p.hidden=? GROUP BY p.id
            ORDER BY p.name IS NULL, n DESC""", (1 if hidden else 0,)).fetchall()
        n_hidden = con.execute("SELECT COUNT(*) FROM persons WHERE hidden=1").fetchone()[0]
    return {"people": [dict(r) for r in rows], "hidden_count": n_hidden}


@app.get("/api/people/{pid}")
def person(pid: int):
    with db.ro() as con:
        r = con.execute("SELECT * FROM persons WHERE id=?", (pid,)).fetchone()
        if not r:
            raise HTTPException(404, "Person not found")
        faces_ = [dict(f) for f in con.execute(
            "SELECT f.id, f.photo_id FROM faces f JOIN photos p ON p.id=f.photo_id "
            "WHERE f.person_id=? ORDER BY p.taken_at DESC", (pid,))]
    return {**dict(r), "faces": faces_}


@app.patch("/api/people/{pid}")
def update_person(pid: int, body: PersonPatch):
    with db.tx() as con:
        if body.name is not None:
            name = body.name.strip() or None
            # Naming someone with an existing name merges them (same as iPhone)
            other = con.execute("SELECT id FROM persons WHERE name=? COLLATE NOCASE AND id<>?",
                                (name, pid)).fetchone() if name else None
            if other:
                _merge(con, pid, other[0])
                return {"merged_into": other[0]}
            con.execute("UPDATE persons SET name=? WHERE id=?", (name, pid))
        if body.hidden is not None:
            con.execute("UPDATE persons SET hidden=? WHERE id=?", (1 if body.hidden else 0, pid))
        if body.cover_face_id is not None:
            con.execute("UPDATE persons SET cover_face_id=? WHERE id=?", (body.cover_face_id, pid))
    return {"ok": True}


def _merge(con, src, dst):
    con.execute("UPDATE faces SET person_id=? WHERE person_id=?", (dst, src))
    con.execute("UPDATE faces SET rejected_person=NULL WHERE rejected_person=? ", (src,))
    con.execute("DELETE FROM persons WHERE id=?", (src,))


@app.post("/api/people/{pid}/merge")
def merge_person(pid: int, body: MergeBody):
    if pid == body.into:
        raise HTTPException(400, "Cannot merge a person into themselves")
    with db.tx() as con:
        _merge(con, pid, body.into)
    return {"ok": True}


@app.post("/api/faces/assign")
def assign_faces(body: FaceAssign):
    """Move faces to another person, a new named person, or mark 'not this person'."""
    with db.tx() as con:
        target = body.person_id
        if body.name:
            row = con.execute("SELECT id FROM persons WHERE name=? COLLATE NOCASE", (body.name.strip(),)).fetchone()
            target = row[0] if row else con.execute("INSERT INTO persons(name) VALUES(?)",
                                                    (body.name.strip(),)).lastrowid
        for fid in body.ids:
            if target is None:
                con.execute("UPDATE faces SET rejected_person=person_id, person_id=NULL, manual=1 WHERE id=?", (fid,))
            else:
                con.execute("UPDATE faces SET person_id=?, manual=1 WHERE id=?", (target, fid))
        con.execute("UPDATE persons SET cover_face_id=NULL WHERE cover_face_id IN (SELECT id FROM faces "
                    "WHERE person_id IS NULL OR person_id<>persons.id)")
        con.execute("DELETE FROM persons WHERE name IS NULL AND id NOT IN "
                    "(SELECT DISTINCT person_id FROM faces WHERE person_id IS NOT NULL)")
    return {"ok": True, "person_id": target}


@app.get("/face/{fid}")
def face_image(fid: int):
    p = faces.face_crop(fid)
    if not p:
        raise HTTPException(404)
    return FileResponse(p, media_type="image/jpeg", headers={"Cache-Control": "public, max-age=604800"})


# ---------------------------------------------------------------- duplicates

class DupMerge(BaseModel):
    keep: int
    remove: list[int]


@app.get("/api/duplicates")
def duplicates():
    groups = dupes.find_groups()
    out, reclaim = [], 0
    with db.ro() as con:
        for g in groups:
            rows = [dict(r) for r in con.execute(
                f"SELECT id, filename, folder, size, width, height, fmt, kind, taken_at, lat, favorite, duration, sha1 "
                f"FROM photos WHERE id IN ({','.join('?' * len(g))})", g)]
            rows = dupes.best_first(rows)
            exact = len({r["sha1"] for r in rows}) == 1 and rows[0]["sha1"]
            reclaim += sum(r["size"] or 0 for r in rows[1:])
            for r in rows:
                r.pop("sha1")
            out.append({"items": rows, "exact": bool(exact)})
    out.sort(key=lambda g: g["items"][0]["taken_at"] or "", reverse=True)
    return {"groups": out, "reclaimable": reclaim}


@app.post("/api/duplicates/merge")
def merge_duplicates(body: DupMerge):
    """Keep one copy; it inherits favorites and album memberships; the rest go to the Recycle Bin."""
    remove = [i for i in body.remove if i != body.keep]
    if not remove:
        return {"deleted": 0, "errors": []}
    with db.tx() as con:
        fav = con.execute(f"SELECT MAX(favorite) FROM photos WHERE id IN ({','.join('?' * (len(remove) + 1))})",
                          (body.keep, *remove)).fetchone()[0]
        con.execute("UPDATE photos SET favorite=? WHERE id=?", (fav or 0, body.keep))
        con.execute(f"INSERT OR IGNORE INTO album_photos(album_id, photo_id) SELECT album_id, ? FROM album_photos "
                    f"WHERE photo_id IN ({','.join('?' * len(remove))})", (body.keep, *remove))
        con.execute(f"UPDATE albums SET cover_id=? WHERE cover_id IN ({','.join('?' * len(remove))})",
                    (body.keep, *remove))
    return delete(Ids(ids=remove))


@app.post("/api/duplicates/ignore")
def ignore_duplicates(body: Ids):
    with db.tx() as con:
        con.executemany("INSERT OR IGNORE INTO dup_ignored(a, b) VALUES(?, ?)",
                        [(min(a, b), max(a, b)) for a in body.ids for b in body.ids if a < b])
    return {"ok": True}


# ---------------------------------------------------------------- settings

@app.post("/api/settings/roots")
def set_roots(body: RootsBody):
    roots = []
    for r in body.roots:
        r = os.path.normpath(os.path.expandvars(r.strip().strip('"')))
        if not os.path.isdir(r):
            raise HTTPException(400, f"Folder not found: {r}")
        if r not in roots:
            roots.append(r)
    db.set_setting("roots", roots)
    indexer.start()
    return {"roots": roots}


@app.post("/api/pick-folder")
def pick_folder():
    """Opens the native Windows folder picker on this PC (the server runs locally)."""
    win = DESKTOP["window"]
    if win is not None:
        import webview
        res = win.create_file_dialog(webview.FileDialog.FOLDER)
        return {"path": os.path.normpath(res[0]) if res else None}
    import tkinter
    from tkinter import filedialog
    root = tkinter.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        path = filedialog.askdirectory(title="Choose a folder with your photos", mustexist=True)
    finally:
        root.destroy()
    return {"path": os.path.normpath(path) if path else None}


@app.post("/api/focus")
def focus():
    """A second launch asks the running app to come to the front."""
    win = DESKTOP["window"]
    if win is not None:
        win.restore()
        win.show()
        win.on_top = True
        win.on_top = False
    return {"ok": win is not None}


@app.post("/api/rescan")
def rescan():
    indexer.start()
    return {"ok": True}


@app.get("/api/errors")
def errors():
    with db.ro() as con:
        return [dict(r) for r in con.execute(
            "SELECT id, path, error FROM photos WHERE error IS NOT NULL ORDER BY path")]


# ---------------------------------------------------------------- UI

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html", headers={"Cache-Control": "no-cache"})
