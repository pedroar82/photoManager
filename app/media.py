"""Reading photos/videos: metadata (date, GPS, camera) and thumbnails."""
import io
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path

import exifread
from PIL import Image, ImageOps

import pillow_heif

pillow_heif.register_heif_opener()
Image.MAX_IMAGE_PIXELS = 400_000_000

PHOTO_EXTS = {".jpg", ".jpeg", ".png", ".heic", ".heif", ".webp", ".tif", ".tiff",
              ".gif", ".bmp", ".avif"}
RAW_EXTS = {".dng", ".cr2", ".cr3", ".nef", ".arw", ".raf", ".orf", ".rw2", ".pef", ".srw"}
VIDEO_EXTS = {".mov", ".mp4", ".m4v", ".avi", ".mkv", ".3gp", ".webm"}
ALL_EXTS = PHOTO_EXTS | RAW_EXTS | VIDEO_EXTS

THUMB_SHORT_SIDE = 360   # grid tiles (cropped square in the UI)
PREVIEW_LONG_SIDE = 2048  # full-screen viewer

# File-browser-friendly formats that the browser can show directly at full resolution
BROWSER_NATIVE = {"JPEG", "MPO", "PNG", "WEBP", "GIF", "BMP"}


def kind_for(path: str) -> str | None:
    ext = os.path.splitext(path)[1].lower()
    if ext in VIDEO_EXTS:
        return "video"
    if ext in PHOTO_EXTS or ext in RAW_EXTS:
        return "photo"
    return None


# ---------------------------------------------------------------- image opening

def _is_jpeg(path) -> bool:
    with open(path, "rb") as fh:
        return fh.read(3) == b"\xff\xd8\xff"


def open_image(path: str, max_side: int | None = None) -> tuple[Image.Image, str]:
    """Open any supported image, upright, optionally downscaled cheaply.

    Detects the real format from content (e.g. JPEGs saved with a .DNG name).
    Returns (image, format_name).
    """
    ext = os.path.splitext(path)[1].lower()
    if ext in RAW_EXTS and not _is_jpeg(path):
        try:
            return _open_raw(path), "RAW"
        except Exception:
            pass  # fall back to Pillow (e.g. TIFF-based DNG preview)
    im = Image.open(path)
    fmt = im.format or ext.strip(".").upper()
    if max_side and fmt in ("JPEG", "MPO"):
        # JPEG DCT scaling: decoding a 48MP photo at 1/4 or 1/8 size is far faster
        im.draft("RGB", (max_side, max_side))
    im = ImageOps.exif_transpose(im)
    if im.mode not in ("RGB", "L"):
        im = im.convert("RGB")
    return im, fmt


def _open_raw(path: str) -> Image.Image:
    import rawpy
    with rawpy.imread(path) as raw:
        try:
            th = raw.extract_thumb()
            if th.format == rawpy.ThumbFormat.JPEG:
                im = Image.open(io.BytesIO(th.data))
                return ImageOps.exif_transpose(im).convert("RGB")
            if th.format == rawpy.ThumbFormat.BITMAP:
                return Image.fromarray(th.data)
        except Exception:
            pass
        rgb = raw.postprocess(half_size=True, use_camera_wb=True)
        return Image.fromarray(rgb)


def make_thumbs(path: str, thumb_out: Path, preview_out: Path) -> tuple[int, int, str]:
    """Write grid thumbnail + viewer preview. Returns (width, height, fmt) of the original."""
    # Read real dimensions without decoding pixels
    width = height = None
    fmt = None
    try:
        with Image.open(path) as probe:
            width, height = probe.size
            fmt = probe.format
            orient = probe.getexif().get(0x0112, 1)
            if orient in (5, 6, 7, 8):
                width, height = height, width
    except Exception:
        pass

    im, fmt2 = open_image(path, max_side=PREVIEW_LONG_SIDE)
    fmt = fmt if fmt and fmt2 != "RAW" else fmt2
    if not width:
        width, height = im.size

    thumb_out.parent.mkdir(parents=True, exist_ok=True)
    prev = im.copy()
    prev.thumbnail((PREVIEW_LONG_SIDE, PREVIEW_LONG_SIDE), Image.LANCZOS)
    prev.save(preview_out, "JPEG", quality=85, optimize=True)

    _save_thumb(prev, thumb_out)
    return width, height, fmt


def _save_thumb(im: Image.Image, out: Path):
    w, h = im.size
    scale = THUMB_SHORT_SIDE / min(w, h)
    if scale < 1:
        im = im.resize((max(1, round(w * scale)), max(1, round(h * scale))), Image.LANCZOS)
    im.save(out, "JPEG", quality=82, optimize=True)


# ---------------------------------------------------------------- photo metadata

def _ratio(v) -> float:
    try:
        return float(v)
    except Exception:
        return v.num / v.den if v.den else 0.0


def _dms(tag, ref) -> float | None:
    if not tag:
        return None
    vals = tag.values
    if len(vals) < 3:
        return None
    deg = _ratio(vals[0]) + _ratio(vals[1]) / 60 + _ratio(vals[2]) / 3600
    if ref and str(ref).strip().upper() in ("S", "W"):
        deg = -deg
    return deg


def _parse_exif_date(s: str | None) -> str | None:
    if not s:
        return None
    s = str(s).strip().replace("\x00", "")
    for fmt in ("%Y:%m:%d %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y:%m:%d %H:%M", "%Y-%m-%dT%H:%M:%S"):
        try:
            d = datetime.strptime(s[:19], fmt)
            if d.year < 1900:
                return None
            return d.strftime("%Y-%m-%dT%H:%M:%S")
        except ValueError:
            continue
    return None


def photo_metadata(path: str) -> dict:
    meta = {}
    try:
        with open(path, "rb") as fh:
            tags = exifread.process_file(fh, details=False)
    except Exception:
        tags = {}
    if not isinstance(tags, dict):
        tags = {}
    meta["taken_at"] = (_parse_exif_date(tags.get("EXIF DateTimeOriginal"))
                        or _parse_exif_date(tags.get("EXIF DateTimeDigitized"))
                        or _parse_exif_date(tags.get("Image DateTime")))
    lat = _dms(tags.get("GPS GPSLatitude"), tags.get("GPS GPSLatitudeRef"))
    lon = _dms(tags.get("GPS GPSLongitude"), tags.get("GPS GPSLongitudeRef"))
    if lat is not None and lon is not None and not (abs(lat) < 1e-6 and abs(lon) < 1e-6):
        meta["lat"], meta["lon"] = lat, lon
    for key, tag in (("make", "Image Make"), ("model", "Image Model"), ("lens", "EXIF LensModel")):
        if tags.get(tag):
            meta[key] = str(tags[tag]).strip()
    if not meta.get("taken_at") or "lat" not in meta:
        for k, v in _pillow_metadata(path).items():
            if not meta.get(k):
                meta[k] = v
    return meta


def _pillow_metadata(path: str) -> dict:
    """Fallback reader (exifread chokes on some HEIC files)."""
    meta = {}
    try:
        with Image.open(path) as im:
            ex = im.getexif()
    except Exception:
        return meta
    sub = ex.get_ifd(0x8769)
    meta["taken_at"] = (_parse_exif_date(sub.get(0x9003)) or _parse_exif_date(sub.get(0x9004))
                        or _parse_exif_date(ex.get(0x0132)))
    gps = ex.get_ifd(0x8825)

    def conv(vals, ref):
        try:
            d = float(vals[0]) + float(vals[1]) / 60 + float(vals[2]) / 3600
        except Exception:
            return None
        return -d if str(ref).strip().upper() in ("S", "W") else d

    if gps.get(2) and gps.get(4):
        lat, lon = conv(gps[2], gps.get(1)), conv(gps[4], gps.get(3))
        if lat is not None and lon is not None and not (abs(lat) < 1e-6 and abs(lon) < 1e-6):
            meta["lat"], meta["lon"] = lat, lon
    for key, tag in (("make", 0x010F), ("model", 0x0110)):
        if ex.get(tag):
            meta[key] = str(ex[tag]).strip().strip("\x00")
    if sub.get(0xA434):
        meta["lens"] = str(sub[0xA434]).strip().strip("\x00")
    return {k: v for k, v in meta.items() if v is not None}


# ---------------------------------------------------------------- video metadata

def _ffmpeg() -> str:
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def video_metadata(path: str) -> dict:
    """Parse `ffmpeg -i` output (ffprobe is not bundled)."""
    meta = {}
    try:
        out = subprocess.run([_ffmpeg(), "-hide_banner", "-i", path], capture_output=True,
                             text=True, encoding="utf-8", errors="replace", timeout=30,
                             creationflags=_NO_WINDOW).stderr
    except Exception:
        return meta
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", out)
    if m:
        meta["duration"] = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
    # Apple's local creation date carries the timezone of where it was shot
    m = re.search(r"com\.apple\.quicktime\.creationdate\s*:\s*(\S+)", out)
    if m:
        try:
            meta["taken_at"] = datetime.fromisoformat(m[1].replace("Z", "+00:00")).strftime("%Y-%m-%dT%H:%M:%S")
        except ValueError:
            pass
    if "taken_at" not in meta:
        m = re.search(r"creation_time\s*:\s*(\S+)", out)
        if m:
            try:
                d = datetime.fromisoformat(m[1].replace("Z", "+00:00"))
                if d.tzinfo:
                    d = d.astimezone()  # UTC -> this PC's local time
                if d.year > 1971:
                    meta["taken_at"] = d.strftime("%Y-%m-%dT%H:%M:%S")
            except ValueError:
                pass
    m = re.search(r"(?:location|ISO6709)\S*\s*:\s*([+-]\d+\.\d+)([+-]\d+\.\d+)", out)
    if m:
        meta["lat"], meta["lon"] = float(m[1]), float(m[2])
    m = re.search(r"com\.apple\.quicktime\.model\s*:\s*(.+)", out)
    if m:
        meta["model"] = m[1].strip()
    m = re.search(r"com\.apple\.quicktime\.make\s*:\s*(.+)", out)
    if m:
        meta["make"] = m[1].strip()
    m = re.search(r"Video:.*?(\d{2,5})x(\d{2,5})", out)
    if m:
        w, h = int(m[1]), int(m[2])
        rot = re.search(r"rotate\s*:\s*(-?\d+)|rotation of (-?\d+)", out)
        if rot and abs(int(rot[1] or rot[2])) in (90, 270):
            w, h = h, w
        meta["width"], meta["height"] = w, h
    return meta


def video_thumbs(path: str, duration: float | None, thumb_out: Path, preview_out: Path):
    thumb_out.parent.mkdir(parents=True, exist_ok=True)
    at = min(1.0, (duration or 0) / 3)
    subprocess.run([_ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-ss", f"{at:.2f}",
                    "-i", path, "-frames:v", "1",
                    "-vf", f"scale='min({PREVIEW_LONG_SIDE},iw)':-2", "-q:v", "3", str(preview_out)],
                   capture_output=True, timeout=60, check=True, creationflags=_NO_WINDOW)
    with Image.open(preview_out) as im:
        _save_thumb(im.convert("RGB"), thumb_out)


def file_date(path: str) -> str:
    st = os.stat(path)
    t = min(st.st_mtime, getattr(st, "st_birthtime", st.st_ctime) or st.st_mtime)
    return datetime.fromtimestamp(t).strftime("%Y-%m-%dT%H:%M:%S")
