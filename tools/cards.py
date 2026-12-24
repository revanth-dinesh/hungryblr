"""Draws the picture people see when a page is shared on WhatsApp or LinkedIn."""
import hashlib, json, re
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONTS, IMG, OUT = ROOT / "tools/fonts", ROOT / "assets/img", ROOT / "assets/og"
W, H = 1200, 630
BUTTER, COFFEE, LEAF = "#FFE08F", "#2B1810", "#0F5B38"
SERIF, BODY, RUPEE = "youngserif_YoungSerif-Regular.ttf", "hindmysuru_HindMysuru-SemiBold.ttf", "rupee.ttf"
face = lambda name, size: ImageFont.truetype(str(FONTS / name), size)


def runs(text, size, font=SERIF):
    """Young Serif has no rupee sign, so that one character comes from another font."""
    return [(part, face(RUPEE if part == "₹" else font, size)) for part in re.split("(₹)", text) if part]


def width(text, size, font=SERIF):
    return sum(f.getlength(t) for t, f in runs(text, size, font))


def write(d, x, y, text, size, fill=COFFEE, font=SERIF):
    for t, f in runs(text, size, font):
        d.text((x, y), t, font=f, fill=fill, anchor="ls")
        x += f.getlength(t)


def wrap(text, size, room):
    lines, line = [], ""
    for word in text.split():
        if line and width(f"{line} {word}", size) > room:
            lines, line = lines + [line], word
        else:
            line = f"{line} {word}".strip()
    return lines + [line]


def plate(im, name, x, y, size):
    dish = Image.open(IMG / f"plate-{name}.webp").convert("RGBA").resize((size, size), Image.LANCZOS)
    mask = Image.new("L", (size * 2, size * 2), 0)
    ImageDraw.Draw(mask).ellipse((2, 2, size * 2 - 3, size * 2 - 3), fill=255)
    dish.putalpha(mask.resize((size, size), Image.LANCZOS))
    shadow = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).ellipse((x + 6, y + 22, x + size - 6, y + size + 18), fill=(92, 46, 0, 110))
    im.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(22)))
    im.alpha_composite(dish, (max(x, 0), max(y, 0)), (max(-x, 0), max(-y, 0)))


def cover(name, w, h):
    im = Image.open(IMG / f"{name}.webp").convert("RGBA")
    s = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def draw(title, plates=(), photo="", num="", note=""):
    im = Image.new("RGBA", (W, H), BUTTER)
    if photo:
        im.alpha_composite(cover(photo, 460, H), (740, 0))
    for p in plates:
        plate(im, *p)
    d = ImageDraw.Draw(im)
    room, big = 620 if photo else 600, 0
    if num:
        big = 118
        while width(num, big) > room:
            big -= 6
    head = round(big * .74) + 34 if num else 0
    tall = 392 - head - (46 if note else 0)
    size = next(s for s in range(84, 26, -2) if len(wrap(title, s, room)) * s * 1.14 <= tall)
    lines = wrap(title, size, room)
    while len(wrap(title, size, room - 10)) == len(lines) and max(width(w, size) for w in title.split()) < room - 10:
        room -= 10  # even out the line lengths
    lines = wrap(title, size, room)
    y = 58 + (392 - head - (46 if note else 0) - len(lines) * size * 1.14) / 2
    if num:
        write(d, 62, y + big * .74, num, big, LEAF)
    y += head + size * .8
    for line in lines:
        write(d, 64, y, line, size)
        y += size * 1.14
    if note:
        write(d, 64, y + 6, note, 29, "#67513F", BODY)
    logo = Image.open(FONTS / "logo.png").convert("RGBA")
    logo = logo.resize((250, round(logo.height * 250 / logo.width)), Image.LANCZOS)
    im.alpha_composite(logo, (64, H - 58 - logo.height))
    return im.convert("RGB")


def make(cards):
    """cards: {file name: settings for draw()}. Only redraws a picture when its words or photo changed."""
    OUT.mkdir(exist_ok=True)
    book = OUT / "made.json"
    old = json.loads(book.read_text()) if book.exists() else {}
    recipe = hashlib.md5(Path(__file__).read_bytes()).hexdigest()[:6]
    new = {n: recipe + hashlib.md5(json.dumps(c, sort_keys=True).encode()).hexdigest()[:10] for n, c in cards.items()}
    for n, c in cards.items():
        if old.get(n) != new[n] or not (OUT / f"{n}.jpg").exists():
            draw(**c).save(OUT / f"{n}.jpg", quality=84, progressive=True)
    for f in OUT.glob("*.jpg"):
        if f.stem not in new:
            f.unlink()
    book.write_text(json.dumps(new, indent=0, sort_keys=True))
