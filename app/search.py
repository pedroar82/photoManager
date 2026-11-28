"""Natural search: "beach lisbon 2024", "dog", "videos august", "porto"...

Dates, places, media type and filenames become exact filters; whatever words remain are
matched against photo content with the AI model."""
import re
import unicodedata

from . import ai, db

MONTHS = {
    "january": 1, "jan": 1, "janeiro": 1, "february": 2, "feb": 2, "fevereiro": 2, "fev": 2,
    "march": 3, "mar": 3, "marco": 3, "april": 4, "apr": 4, "abril": 4, "abr": 4,
    "may": 5, "maio": 5, "mai": 5, "june": 6, "jun": 6, "junho": 6, "july": 7, "jul": 7, "julho": 7,
    "august": 8, "aug": 8, "agosto": 8, "ago": 8, "september": 9, "sep": 9, "sept": 9, "setembro": 9,
    "set": 9, "october": 10, "oct": 10, "outubro": 10, "out": 10, "november": 11, "nov": 11,
    "novembro": 11, "december": 12, "dec": 12, "dezembro": 12, "dez": 12,
}
# Short ambiguous words only count as months when next to a year ("may 2024")
AMBIGUOUS_MONTHS = {"mar", "may", "set", "out", "mai", "jan", "dez"}
VIDEO_WORDS = {"video", "videos", "vídeo", "vídeos", "movie", "movies"}
FAV_WORDS = {"favorite", "favorites", "favourite", "favourites", "favorito", "favoritos", "favoritas"}
LIVE_WORDS = {"live"}
STOPWORDS = {"in", "at", "from", "on", "of", "the", "a", "an", "photos", "photo", "pictures", "picture",
             "pics", "pic", "images", "em", "de", "do", "da", "no", "na", "dos", "das", "fotos", "foto",
             "and", "e", "with", "com", "my", "minhas", "meus"}


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def _place_names(con):
    names = {}
    for col in ("city", "region", "country"):
        for (v,) in con.execute(f"SELECT DISTINCT {col} FROM photos WHERE {col} IS NOT NULL"):
            names.setdefault(norm(v), (col, v))
    return names


def parse(q: str, con) -> dict:
    text = " " + re.sub(r"\s+", " ", norm(q)).strip() + " "
    f = {"year": None, "month": None, "places": [], "people": [], "kind": None, "favorite": False,
         "live": False, "filename": None, "text": ""}

    m = re.search(r"\b(img|dsc|pxl|mvi)[_-]?\d{2,}\w*", text)
    if m:
        f["filename"] = m[0].strip()
        text = text.replace(m[0], " ")

    m = re.search(r"\b(19[5-9]\d|20[0-4]\d)\b", text)
    if m:
        f["year"] = int(m[1])
        text = text.replace(m[0], " ", 1)

    for word, num in sorted(MONTHS.items(), key=lambda kv: -len(kv[0])):
        if re.search(rf"\b{word}\b", text):
            if word in AMBIGUOUS_MONTHS and not f["year"]:
                continue
            f["month"] = num
            text = re.sub(rf"\b{word}\b", " ", text, count=1)
            break

    # People by name
    people = {norm(n): (pid, n) for pid, n in con.execute(
        "SELECT id, name FROM persons WHERE name IS NOT NULL")}
    for key, (pid, name) in sorted(people.items(), key=lambda kv: -len(kv[0])):
        if len(key) >= 2 and re.search(rf"(?<!\w){re.escape(key)}(?!\w)", text):
            f["people"].append((pid, name))
            text = re.sub(rf"(?<!\w){re.escape(key)}(?!\w)", " ", text, count=1)

    # Places: longest names first so "new york" beats "york"
    for key, (col, value) in sorted(_place_names(con).items(), key=lambda kv: -len(kv[0])):
        if len(key) < 3:
            continue
        if re.search(rf"(?<!\w){re.escape(key)}(?!\w)", text):
            f["places"].append((col, value))
            text = re.sub(rf"(?<!\w){re.escape(key)}(?!\w)", " ", text, count=1)

    words = []
    for w in text.split():
        if w in VIDEO_WORDS:
            f["kind"] = "video"
        elif w in FAV_WORDS:
            f["favorite"] = True
        elif w in LIVE_WORDS and len(text.split()) <= 2:
            f["live"] = True
        elif w not in STOPWORDS:
            words.append(w)
    # Keep original wording (accents etc.) for the AI query when possible
    f["text"] = " ".join(words)
    return f


def run(q: str) -> dict:
    with db.ro() as con:
        f = parse(q, con)
        where, args = ["hidden=0", "error IS NULL"], []
        if f["year"]:
            where.append("year=?"); args.append(f["year"])
        if f["month"]:
            where.append("month=?"); args.append(f["month"])
        for col, value in f["places"]:
            where.append(f"{col}=?"); args.append(value)
        for pid, _ in f["people"]:
            where.append("id IN (SELECT photo_id FROM faces WHERE person_id=?)"); args.append(pid)
        if f["kind"]:
            where.append("kind=?"); args.append(f["kind"])
        if f["favorite"]:
            where.append("favorite=1")
        if f["live"]:
            where.append("live_video IS NOT NULL")
        if f["filename"]:
            where.append("lower(filename) LIKE ?"); args.append(f"%{f['filename']}%")
        rows = con.execute(f"SELECT id FROM photos WHERE {' AND '.join(where)} "
                           "ORDER BY taken_at DESC", args).fetchall()
    ids = [r["id"] for r in rows]

    semantic = False
    text = f["text"]
    if text:
        # Plain word that could also be a filename/folder hit is handled by the AI anyway
        if ai.index.count() == 0:
            ids = []
        else:
            semantic = True
            scores = ai.index.scores(text)
            ranked = ai.select_relevant([(i, scores[i]) for i in ids if i in scores])
            ids = [i for i, _ in ranked]

    chips = []
    if f["year"]:
        chips.append(str(f["year"]))
    if f["month"]:
        chips.append(["January", "February", "March", "April", "May", "June", "July", "August",
                      "September", "October", "November", "December"][f["month"] - 1])
    chips += [n for _, n in f["people"]]
    chips += [v for _, v in f["places"]]
    if f["kind"]:
        chips.append("Videos")
    if f["favorite"]:
        chips.append("Favorites")
    if f["live"]:
        chips.append("Live Photos")
    if f["filename"]:
        chips.append(f["filename"].upper())
    if text:
        chips.append(f"“{text}”")
    return {"ids": ids, "chips": chips, "semantic": semantic}
