"""SQLite storage. One connection per call keeps things simple and thread-safe."""
import json
import os
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("PHOTOS_DATA_DIR") or ROOT_DIR / "data")
THUMB_DIR = DATA_DIR / "thumbs"
DB_PATH = DATA_DIR / "library.db"

_write_lock = threading.RLock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS photos (
    id           INTEGER PRIMARY KEY,
    path         TEXT NOT NULL UNIQUE,
    folder       TEXT NOT NULL,
    filename     TEXT NOT NULL,
    size         INTEGER,
    mtime        REAL,
    kind         TEXT NOT NULL DEFAULT 'photo',   -- photo | video
    fmt          TEXT,
    width        INTEGER,
    height       INTEGER,
    taken_at     TEXT,                            -- local time, ISO 'YYYY-MM-DDTHH:MM:SS'
    year         INTEGER,
    month        INTEGER,
    lat          REAL,
    lon          REAL,
    city         TEXT,
    region       TEXT,
    country      TEXT,
    make         TEXT,
    model        TEXT,
    lens         TEXT,
    duration     REAL,
    live_video   INTEGER,                         -- id of paired Live Photo video
    hidden       INTEGER NOT NULL DEFAULT 0,      -- 1 = video half of a Live Photo
    favorite     INTEGER NOT NULL DEFAULT 0,
    processed    INTEGER NOT NULL DEFAULT 0,      -- metadata + thumbnails done
    embedded     INTEGER NOT NULL DEFAULT 0,      -- AI embedding done
    error        TEXT,
    added_at     TEXT DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS ix_photos_taken ON photos(taken_at);
CREATE INDEX IF NOT EXISTS ix_photos_folder ON photos(folder);
CREATE TABLE IF NOT EXISTS embeddings (
    photo_id INTEGER PRIMARY KEY REFERENCES photos(id) ON DELETE CASCADE,
    model    TEXT NOT NULL,
    vec      BLOB NOT NULL
);
CREATE TABLE IF NOT EXISTS albums (
    id         INTEGER PRIMARY KEY,
    name       TEXT NOT NULL,
    cover_id   INTEGER,
    created_at TEXT DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS album_photos (
    album_id INTEGER NOT NULL REFERENCES albums(id) ON DELETE CASCADE,
    photo_id INTEGER NOT NULL REFERENCES photos(id) ON DELETE CASCADE,
    added_at TEXT DEFAULT (datetime('now')),
    PRIMARY KEY (album_id, photo_id)
);
CREATE TABLE IF NOT EXISTS settings (
    key   TEXT PRIMARY KEY,
    value TEXT
);
CREATE TABLE IF NOT EXISTS persons (
    id            INTEGER PRIMARY KEY,
    name          TEXT,
    cover_face_id INTEGER,
    hidden        INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS faces (
    id              INTEGER PRIMARY KEY,
    photo_id        INTEGER NOT NULL REFERENCES photos(id) ON DELETE CASCADE,
    x REAL, y REAL, w REAL, h REAL,                 -- box, relative to image size (0..1)
    score           REAL,
    vec             BLOB NOT NULL,                  -- 128 float32, L2-normalized
    person_id       INTEGER REFERENCES persons(id) ON DELETE SET NULL,
    rejected_person INTEGER,                        -- user said "not this person"
    manual          INTEGER NOT NULL DEFAULT 0      -- assigned by the user: never auto-moved
);
CREATE INDEX IF NOT EXISTS ix_faces_photo ON faces(photo_id);
CREATE INDEX IF NOT EXISTS ix_faces_person ON faces(person_id);
CREATE TABLE IF NOT EXISTS dup_ignored (
    a INTEGER NOT NULL,
    b INTEGER NOT NULL,
    PRIMARY KEY (a, b)
);
"""

# Columns added after the first release: (table, column, definition)
MIGRATIONS = [
    ("photos", "faces_done", "INTEGER NOT NULL DEFAULT 0"),
    ("photos", "dhash", "TEXT"),
    ("photos", "sha1", "TEXT"),
]


def connect() -> sqlite3.Connection:
    con = sqlite3.connect(DB_PATH, timeout=30)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    return con


@contextmanager
def tx():
    """Serialized write transaction."""
    with _write_lock:
        con = connect()
        try:
            yield con
            con.commit()
        except Exception:
            con.rollback()
            raise
        finally:
            con.close()


@contextmanager
def ro():
    con = connect()
    try:
        yield con
    finally:
        con.close()


def init():
    DATA_DIR.mkdir(exist_ok=True)
    THUMB_DIR.mkdir(exist_ok=True)
    con = connect()
    con.execute("PRAGMA journal_mode = WAL")
    con.executescript(SCHEMA)
    for table, col, definition in MIGRATIONS:
        cols = {r[1] for r in con.execute(f"PRAGMA table_info({table})")}
        if col not in cols:
            con.execute(f"ALTER TABLE {table} ADD COLUMN {col} {definition}")
    con.commit()
    con.close()


def get_setting(key, default=None):
    with ro() as con:
        row = con.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return json.loads(row["value"]) if row else default


def set_setting(key, value):
    with tx() as con:
        con.execute(
            "INSERT INTO settings(key, value) VALUES(?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, json.dumps(value)),
        )


def get_roots() -> list[str]:
    return get_setting("roots", [])


FACE_DIR = DATA_DIR / "faces"
MODELS_DIR = ROOT_DIR / "models"


def face_path(face_id: int) -> Path:
    return FACE_DIR / str(face_id // 1000) / f"{face_id}.jpg"


def thumb_path(photo_id: int, kind: str) -> Path:
    """kind: 't' (grid thumbnail) or 'p' (large preview)."""
    return THUMB_DIR / str(photo_id // 1000) / f"{photo_id}_{kind}.jpg"
