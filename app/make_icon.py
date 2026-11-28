"""Generates the app icon (static/icon.png + app/photos.ico). Run: python -m app.make_icon"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
S = 1024


def draw() -> Image.Image:
    # Vertical gradient: sky blue -> violet
    grad = Image.new("RGB", (1, S))
    top, bottom = (46, 160, 255), (124, 77, 255)
    for y in range(S):
        t = y / (S - 1)
        grad.putpixel((0, y), tuple(round(a + (b - a) * t) for a, b in zip(top, bottom)))
    grad = grad.resize((S, S))

    art = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(art)
    # Sun with soft glow
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((600, 170, 860, 430), fill=(255, 220, 120, 180))
    art = Image.alpha_composite(art, glow.filter(ImageFilter.GaussianBlur(40)))
    d = ImageDraw.Draw(art)
    d.ellipse((630, 200, 830, 400), fill=(255, 214, 92, 255))
    # Mountains
    d.polygon([(70, 860), (370, 430), (520, 640), (610, 540), (950, 860)], fill=(255, 255, 255, 235))
    d.polygon([(300, 860), (610, 540), (950, 860)], fill=(255, 255, 255, 255))
    d.polygon([(370, 430), (430, 515), (395, 500), (350, 540), (320, 500)], fill=(210, 225, 255, 255))

    tile = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    tile.paste(grad, (0, 0))
    tile = Image.alpha_composite(tile, art)
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((40, 40, S - 40, S - 40), radius=220, fill=255)
    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    out.paste(tile, (0, 0), mask)
    return out


def main():
    img = draw()
    img.resize((256, 256), Image.LANCZOS).save(ROOT / "static" / "icon.png")
    img.save(ROOT / "app" / "photos.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("icon written")


if __name__ == "__main__":
    main()
