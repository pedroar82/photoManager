# Photos for Windows

An iPhone/Mac Photos–style app for the photos on your Windows PC.

**Start it:** use the **Photos** shortcut on your Desktop or in the Start Menu, or double-click `Photos.bat`.
It opens in its own window; closing the window quits the app. Starting it again while it's open brings the window to the front.
If the shortcuts are missing, run `install_shortcuts.ps1`.

## What it does

- **Library**: timeline grouped by day, plus Years and Months views
- **Search**: by content (“cat”, “beach”, “sunset”), person, place, year/month, “videos”, “favorites”, or filename, in any combination (“Maria beach 2024”). Content search uses a local AI model (CLIP) and works offline.
- **People**: faces are found and grouped automatically. Name someone, merge two groups, hide people, or use *Review Faces* to remove wrong matches or move them to another person. Typing an existing name merges the two people. A person appears once their face is found in 3+ photos.
- **Places**: map with photo pins, plus countries and cities from GPS (geocoded offline)
- **Favorites, Videos, Live Photos** (a HEIC/JPG and its short MOV are paired automatically)
- **Albums**: virtual collections that don't move files; drag photos onto an album in the sidebar
- **Folders**: your real folders. Create folders and move photos by dragging or with *Move to Folder*.
- **Duplicates**: finds exact copies and the same photo saved in another size or format. Edited versions and burst shots are not counted as duplicates. *Merge* keeps the best copy (most pixels, best format, has location, original name), carries its favorites and albums over, and moves the rest to the Recycle Bin. *Not Duplicates* is remembered.
- **Delete** always goes to the Windows Recycle Bin
- Formats: HEIC, JPG, PNG, DNG/RAW, MOV, MP4 and more. The real format is read from the file content.

## Keyboard

| Where | Keys |
|---|---|
| Grid | Ctrl/Shift+click select · Ctrl+A all · Del delete · F favorite · +/- zoom · Ctrl+F or / search · Esc clear |
| Viewer | ←/→ previous/next · F favorite · I info · Space play Live Photo · Del delete · click to zoom 100% · Esc close |

## How it works

| Part | Technology |
|---|---|
| Window | pywebview (Microsoft Edge WebView2, built into Windows 11) |
| Server | FastAPI on 127.0.0.1 only, running inside the app process |
| Content search | OpenCLIP ViT-B/32 on CPU |
| Faces | OpenCV YuNet (detection) + SFace (recognition), in `models/` |
| Duplicates | SHA-1 for exact copies; 64-bit difference hash + CLIP + color check for visual copies |
| Places | reverse_geocoder (offline GeoNames); map tiles from OpenStreetMap |

## Where things are stored

- `data/library.db`: index, albums, favorites, people (SQLite)
- `data/thumbs/`, `data/faces/`: thumbnails, previews and face crops
- `data/photos.log`: log file (the app has no console window)
- The CLIP model (~600 MB) is downloaded once to `%USERPROFILE%\.cache\huggingface`

Deleting `data/` resets the app, including albums and people names. Your photos are never touched by that.

## Options

- `Photos.bat --browser`: run it in your web browser instead of its own window
- `python -m app --port 9000 --no-browser`: run only the server on another port
- `PHOTOS_DATA_DIR` environment variable: keep the index somewhere else
- `python -m app.make_icon`: regenerate the icon
