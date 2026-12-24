#!/usr/bin/env python3
"""Builds every page of hungryblr.in.

To publish a newsletter issue: upload its HTML file into the issues/ folder on GitHub
(name must contain IssueNN, for example HUNGRYBLR_Newsletter_Issue17_2027-01-10.html).
To add an answer: add a file to tools/answers/ (copy an existing one).
A GitHub Action runs this script, the site updates, and the Google Script emails subscribers.
"""
import hashlib, html, json, re, sys
from datetime import datetime
from pathlib import Path
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://hungryblr.in"
EM = "\u2014"
V = hashlib.md5(b"".join((ROOT / f).read_bytes() for f in ("assets/site.css", "assets/site.js"))).hexdigest()[:8]
NUMBERS = {1: "45%", 2: "10%", 3: "10,000", 4: "120", 5: "₹3", 6: "10%", 7: "₹22,624 Cr", 8: "1 nutrient", 9: "3 days",
           10: "$7Bn to $3Bn", 11: "₹2,000", 12: "94.4%", 13: "17%", 14: "0.4%", 15: "10–15%", 16: "+46%"}
esc = lambda t: html.escape(t, quote=True)


# ---------- newsletter files from the content routine ----------
def no_dashes(t):
    return re.sub(r"\s*" + EM + r"\s*(\S)", lambda m: (". " if m[1].isupper() else ", ") + m[1], t).replace(EM, ",")


def convert(path):
    """Turn one newsletter HTML file into a record."""
    s = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
    m = re.search(r"Issue\s+(\d+)\W+([A-Z][a-z]+ \d{1,2}, \d{4})", s.select_one(".issue-date").get_text(" ", strip=True))
    if not m:
        sys.exit(f"{path.name}: could not find 'Issue NN' and a date like January 10, 2027")
    out, first = [], ""
    for sec in s.select("main .section"):
        part = []
        for c in sec.find_all(recursive=False):
            cls = c.get("class", [])
            inner = c.decode_contents()
            if c.name == "span" and "tag" in cls:
                part.append(f'<span class="nl-tag">{c.get_text(strip=True)}</span>')
            elif c.name == "h2":
                first = first or c.get_text(strip=True)
                part.append(f"<h3>{inner}</h3>")
            elif c.name == "p":
                part.append(f"<p>{inner}</p>")
            elif "stat-row" in cls:
                part.append('<div class="nl-stat-row">' + "".join(
                    f'<div class="nl-stat"><span class="nl-stat-num">{x.select_one(".num").decode_contents()}</span>'
                    f'<span class="nl-stat-label">{x.select_one(".label").decode_contents()}</span></div>' for x in c.select(".stat")) + "</div>")
            elif "trend" in cls:
                h = c.find("h3")
                part.append('<div class="nl-trend">' + (f"<h4>{h.decode_contents()}</h4>" if h else "") + "".join(
                    "<p>" + p.decode_contents().replace('class="verdict"', 'class="nl-verdict"') + "</p>" for p in c.find_all("p")) + "</div>")
            elif c.name == "div":
                k = "nl-correction" if "correction" in cls else "nl-watch-box"
                part.append(f'<div class="{k}">{inner}</div>')
            else:
                part.append(str(c))
        body = "\n".join(part)
        cls = sec.get("class", [])
        out.append(f'<div class="nl-takeaway-box">{body}</div>' if "takeaway" in cls else
                   f'<div class="nl-ask-box">{body}</div>' if "ask" in cls else body)
    src = s.select_one(".disclaimer")
    rec = {"IssueNumber": int(m[1]), "Date": m[2], "Title": s.select_one(".hero h1").get_text(strip=True), "Subtitle": first,
           "BodyHTML": "\n<hr>\n".join(out), "Sources": src.get_text(" ", strip=True) if src else ""}
    return {k: no_dashes(v) if isinstance(v, str) else v for k, v in rec.items()}


def big_number(i):
    if i["IssueNumber"] in NUMBERS:
        return NUMBERS[i["IssueNumber"]]
    for x in BeautifulSoup(i["BodyHTML"], "html.parser").select(".nl-stat-num"):
        t = x.get_text(strip=True).replace("~", "")
        if re.search(r"\d", t) and len(t) <= 10:
            return t
    return f'No. {i["IssueNumber"]}'


url_of = lambda n: f"newsletter/issue-{n:02d}.html"


# ---------- photos ----------
# name: (small file, large file, width, height, alt text)
PHOTOS = {
    "restaurant": ("restaurant-700", "restaurant-1400", 1400, 893, "Long wooden tables under warm bulbs in a Bengaluru restaurant"),
    "coffee": ("coffee-560", "coffee-1100", 1100, 1320, "Three tumblers of filter coffee in Bengaluru"),
    "cloud": ("cloud-560", "cloud-1100", 1100, 733, "Hands closing the lids on takeaway meals"),
    "jars": ("jars-560", "jars-1100", 1100, 1302, "Jars of pickle with handwritten tags on a shelf"),
    "sweets": ("sweets-560", "sweets-1100", 1100, 1467, "Indian sweets in a shop counter"),
    "chai": ("chai-700", "chai-1400", 1400, 933, "Hands making chai over a steaming pot"),
    "griddle": ("griddle-700", "griddle-1400", 1400, 964, "Hands turning rotis on a hot griddle"),
    "shelf": ("shelf-700", "shelf-1400", 1400, 933, "A grocery aisle with full shelves on both sides"),
    "bakery": ("bakery-560", "bakery-1100", 1100, 1075, "Fresh croissants on a rack"),
    "cook": ("cook-700", "cook-1400", 1400, 1034, "A cook tossing a pan over a high flame"),
    "spices": ("spices-700", "spices-1400", 1400, 1050, "Open sacks of spices at a market"),
    "market": ("market-900", "market-1800", 1800, 1120, "Flower sellers at KR Market in Bengaluru, seen from above"),
}
TOPICS = [(r"commission|delivery|swiggy|zomato|ownly|refund", "cloud"), (r"gas|lpg|menu price|kitchen", "cook"), (r"zepto|blinkit|instamart|quick commerce|shelf|fmcg", "shelf"),
          (r"label|fssai|nutrient|court", "jars"), (r"upi|payment|fee", "coffee"), (r"tea|café|coffee", "chai")]


def photo(name, sizes, lazy=True, cls=""):
    s, l, w, h, alt = PHOTOS[name]
    sw = int(s.rsplit("-", 1)[1])
    return (f'<img{f" class={cls}" if cls else ""} src="/assets/img/{l}.webp" srcset="/assets/img/{s}.webp {sw}w,/assets/img/{l}.webp {w}w" sizes="{sizes}" '
            f'alt="{esc(alt)}" width="{w}" height="{h}"{" loading=lazy" if lazy else " fetchpriority=high"}>')


def topic_photo(text):
    return next((p for rx, p in TOPICS if re.search(rx, text, re.I)), "restaurant")


# dishes on the table. x and y are pixels from the middle and the top, s is the size.
# phones: mx, my (or mb from the bottom), ms in hundredths of the screen width
DISHES = [
    ("dosa", -800, 44, 400, dict(mx=-62, my=-20, ms=52)), ("coffee", -469, -7, 118, dict(mx=-9.5, my=11.5, ms=17)), ("nankhatai", -818, 457, 236, {}),
    ("chutney", -470, 420, 100, dict(mx=-4.5, mb=12, ms=15)), ("biryani", -600, 590, 300, dict(mx=-55, mb=-22, ms=50)), ("jam", -985, 372, 124, {}),
    ("idliplate", -1130, -30, 300, {}), ("salad", -1120, 560, 280, {}),
    ("thali", 405, 85, 430, dict(mx=8, my=-24, ms=54)), ("snacks", 375, -155, 250, {}), ("lime", 348, 80, 100, {}), ("curry", 535, 515, 290, dict(mx=10, mb=-20, ms=46)),
    ("lentil", 380, 500, 118, {}), ("vada", 315, 655, 230, {}), ("idli", 820, -50, 280, {}), ("jam", 842, 648, 112, {}), ("nankhatai", 850, 345, 250, {}),
]


def dishes():
    out = []
    for n, (name, x, y, s, m) in enumerate(DISHES):
        big = s > 200
        st = f"--x:{x};--y:{y};--s:{s};--i:{n % 9}" + "".join(f";--{k}:{v}" for k, v in m.items())
        src = f'src="/assets/img/plate-{name}.webp"' + (f' srcset="/assets/img/plate-{name}-s.webp 360w,/assets/img/plate-{name}.webp 720w" sizes="(max-width:860px) {m.get("ms", 1)}vw, {s}px"' if big else "")
        c = "dish " + ("l" if x < 0 else "r") + ("" if m else " off") + (" b" if "mb" in m else "")
        out.append(f'<img class="{c}" style="{st}" {src} alt="" width="{s}" height="{s}">')
    return "\n".join(out)


ASK = '''<div class="ask"><form class="box" role="search" action="/answers/"><input type="search" name="q" autocomplete="off" aria-label="What are you stuck on?" placeholder="What are you stuck on?"><button class="btn" type="submit"><span>Find an answer</span><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="m15.5 15.5 5 5"/></svg></button></form>
<div class="found" hidden></div></div>'''
CHIPS = '<div class="chips"><button type="button">Swiggy commission</button><button type="button">FSSAI licence</button><button type="button">Blinkit cost</button><button type="button">Finding a manufacturer</button></div>'

SUBSCRIBE = '''<div class="sub"><div><h3>Get the next one by email</h3><p>Free. Unsubscribe any time.</p></div>
<form class="subscribe"><input class="hp" name="hb_hp" tabindex="-1" autocomplete="off" aria-hidden="true">
<input type="email" name="email" required autocomplete="email" aria-label="Your email" placeholder="you@example.com">
<button class="btn" type="submit" data-busy="Subscribing">Subscribe</button><p class="msg" role="status"></p></form></div>'''

ICON = {
    "Home": '<path d="M4 11 12 4l8 7v8a1 1 0 0 1-1 1h-4v-6H9v6H5a1 1 0 0 1-1-1z"/>',
    "Answers": '<path d="M20 11.5a7.5 7.5 0 0 1-11 6.6L4 19.500l1.400-4.300A7.500 7.500 0 1 1 20 11.500z"/>',
    "Newsletter": '<path d="M5 4h11v16H7a2 2 0 0 1-2-2zM16 9h3v9a2 2 0 0 1-2 2M8.500 8.500h4M8.500 12h4M8.500 15.500h4"/>',
    "Join": '<path d="M7 3v18M7 13h10v8M7 5h3a7 7 0 0 1 7 7"/>',
}


# ---------- page shell ----------
def page(title, desc, body, path="", image="assets/og/home.jpg", current="", index=True, ld=None, kind="website"):
    links = [("/answers/", "Answers"), ("/newsletter/", "Newsletter"), ("/#membership", "Membership"), ("/cofounder.html", "Co-founder")]
    cur = lambda n: ' aria-current="page"' if n == current else ""
    nav = "".join(f'<a href="{h}"{cur(n)}>{n}</a>' for h, n in links)
    dock = "".join(f'<a{" class=go" if n == "Join" else ""} href="{h}"{cur(n)}><svg viewBox="0 0 24 24" aria-hidden="true">{ICON[n]}</svg>{n}</a>'
                   for h, n in (("/", "Home"), ("/answers/", "Answers"), ("/newsletter/", "Newsletter"), ("/join.html", "Join")))
    url = f"{SITE}/{path}"
    meta = f'''<link rel="canonical" href="{url}">
<meta property="og:type" content="{kind}"><meta property="og:site_name" content="HUNGRYBLR"><meta property="og:url" content="{url}">
<meta property="og:title" content="{esc(title)}"><meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{SITE}/{image}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">''' if index else '<meta name="robots" content="noindex">'
    data = f'\n<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>' if ld else ""
    return f'''<!DOCTYPE html>
<html lang="en-IN">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
{meta}
<meta name="theme-color" content="#FFE08F"><link rel="icon" href="/assets/mark.svg" type="image/svg+xml"><link rel="apple-touch-icon" href="/assets/icon.png">
<link rel="preload" href="/assets/fonts/young-serif.woff2" as="font" type="font/woff2" crossorigin><link rel="preload" href="/assets/fonts/hind-400.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/assets/site.css?v={V}">{data}
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="nav"><div class="wrap">
<a class="brand" href="/"><img src="/assets/logo-light.svg" alt="HUNGRYBLR home" width="156" height="40"></a>
<nav aria-label="Main">{nav}</nav>
<a class="btn small" href="/join.html">Join</a>
</div></header>
<main id="main">
{body}
</main>
<footer class="on-dark"><div class="wrap">
<a class="brand" href="/"><img src="/assets/logo-dark.svg" alt="HUNGRYBLR home" width="180" height="46"></a>
<ul><li><a href="/join.html">Join</a></li><li><a href="/answers/">Answers</a></li><li><a href="/newsletter/">Newsletter</a></li></ul>
<ul><li><a href="/cofounder.html">Co-founder</a></li><li><a href="/partners.html">Partners</a></li><li><a href="/#founder">Why I started this</a></li></ul>
<ul><li><a href="https://wa.me/919019414130">WhatsApp 90194 14130</a></li><li><a href="mailto:hungryblr1@gmail.com">hungryblr1@gmail.com</a></li><li><a href="https://instagram.com/hungryblr">Instagram @hungryblr</a></li></ul>
<p class="tiny">HUNGRYBLR is run by Scoops N Swirls Ice Cream LLP, Bengaluru. No ad tracking on this site. <a href="/privacy.html">Privacy</a>, <a href="/terms.html">terms</a> and <a href="/photos.html">photo credits</a>.</p>
</div></footer>
<nav class="dock" aria-label="Quick links">{dock}</nav>
<script src="/assets/site.js?v={V}" defer></script>
</body>
</html>
'''


def rows(issues):
    return '<ul class="issues">' + "".join(
        f'<li><a href="/{url_of(i["IssueNumber"])}"><span class="n">{esc(big_number(i))}</span>'
        f'<span class="t">{esc(i["Title"])}<span class="d">Issue {i["IssueNumber"]}, {i["Date"]}</span></span></a></li>' for i in issues) + "</ul>"


def lead(i):
    return (f'<a class="lead" href="/{url_of(i["IssueNumber"])}">{photo(topic_photo(i["Title"]), "(max-width:860px) 100vw, 640px")}'
            f'<div><span class="num">{esc(big_number(i))}</span><h3>{esc(i["Title"])}</h3><p class="date">Issue {i["IssueNumber"]}, {i["Date"]}</p></div></a>')


def write(path, text):
    assert EM not in text, f"em dash in {path}"
    (ROOT / path).parent.mkdir(parents=True, exist_ok=True)
    (ROOT / path).write_text(text, encoding="utf-8")


def main():
    data = ROOT / "newsletters.json"
    issues = {i["IssueNumber"]: i for i in json.loads(data.read_text(encoding="utf-8"))}
    for f in sorted((ROOT / "issues").glob("*.html")):
        r = convert(f)
        issues[r["IssueNumber"]] = r
    issues = sorted(issues.values(), key=lambda i: -i["IssueNumber"])
    data.write_text(json.dumps(issues, indent=1, ensure_ascii=False), encoding="utf-8")

    fill = {"DISHES": dishes(), "ASK": ASK + CHIPS, "LEAD": lead(issues[0]), "ISSUES": rows(issues[1:4]), "COUNT": str(len(issues)), "SUBSCRIBE": SUBSCRIBE}
    for t in sorted((ROOT / "tools/pages").glob("*.html")):
        head, body = t.read_text(encoding="utf-8").split("\n---\n", 1)
        meta = dict(l.split(": ", 1) for l in head.splitlines())
        for k, v in fill.items():
            body = body.replace("{{" + k + "}}", v)
        write(t.name, page(meta["title"], meta["desc"], body, "" if t.name == "index.html" else t.name,
              meta.get("image", "assets/og/home.jpg"), meta.get("current", "Home" if t.name == "index.html" else ""), meta.get("index", "yes") == "yes"))
    print(f"Built {len(issues)} issues. Latest: {issues[0]['IssueNumber']}")


if __name__ == "__main__":
    main()
