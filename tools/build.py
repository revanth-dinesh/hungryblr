#!/usr/bin/env python3
"""Builds every page of hungryblr.in.

To publish a newsletter issue: upload its HTML file into the issues/ folder on GitHub
(name must contain IssueNN, for example HUNGRYBLR_Newsletter_Issue17_2027-01-10.html).
To add an answer: copy a file in tools/answers/, rename it and change the words.
A GitHub Action runs this script, the site updates, and the Google Script emails subscribers.
"""
import hashlib, html, json, re, sys
from datetime import datetime
from pathlib import Path
from urllib.parse import quote
from bs4 import BeautifulSoup
import cards

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://hungryblr.in"
EM = "\u2014"
V = hashlib.md5(b"".join((ROOT / f).read_bytes() for f in ("assets/site.css", "assets/site.js"))).hexdigest()[:8]
NUMBERS = {1: "45%", 2: "10%", 3: "10,000", 4: "120", 5: "₹3", 6: "10%", 7: "₹22,624 Cr", 8: "1 nutrient", 9: "3 days",
           10: "$7Bn to $3Bn", 11: "₹2,000", 12: "94.4%", 13: "17%", 14: "0.4%", 15: "10–15%", 16: "+46%"}
PICTURE = {16: "shelf", 15: "griddle", 14: "chai", 13: "spices", 12: "shelf", 11: "coffee", 10: "sweets", 9: "jars", 8: "bakery",
           7: "shelf", 6: "jars", 5: "spices", 4: "chai", 3: "cloud", 2: "restaurant", 1: "cloud"}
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


def photo_of(i):
    return PICTURE.get(i["IssueNumber"]) or next((p for rx, p in TOPICS if re.search(rx, i["Title"], re.I)), "restaurant")


# dishes on the table. x and y are pixels from the middle and the top, s is the size.
# phones: mx, my (or mb from the bottom), ms in hundredths of the screen width
DISHES = [
    ("dosa", -800, 44, 400, dict(mx=-62, my=-20, ms=52)), ("coffee", -469, -7, 118, dict(mx=-9.5, my=11.5, ms=17)), ("nankhatai", -818, 457, 236, {}),
    ("chutney", -470, 420, 100, dict(mx=-4.5, mb=12, ms=15)), ("biryani", -600, 590, 300, dict(mx=-55, mb=-22, ms=50)), ("jam", -985, 372, 124, {}),
    ("idliplate", -1130, -30, 300, {}), ("salad", -1120, 560, 280, {}),
    ("thali", 405, 85, 430, dict(mx=8, my=-24, ms=54)), ("snacks", 375, -155, 250, {}), ("lime", 348, 80, 100, {}), ("curry", 535, 515, 290, dict(mx=10, mb=-20, ms=46)),
    ("lentil", 380, 500, 118, {}), ("vada", 315, 655, 230, {}), ("idli", 820, -50, 280, {}), ("jam", 842, 648, 112, {}), ("nankhatai", 850, 345, 250, {}),
]


def plate(name, sizes, cls="round"):
    """One round dish, in the size the screen needs."""
    return (f'<img{f" class={cls}" if cls else ""} src="/assets/img/plate-{name}.webp" srcset="/assets/img/plate-{name}-s.webp 360w,/assets/img/plate-{name}.webp 720w" sizes="{sizes}" alt="" width="720" height="720"'
            f'{" fetchpriority=high" if cls == "round" else " loading=lazy"}>')


def dishes():
    out = []
    for n, (name, x, y, s, m) in enumerate(DISHES):
        big = s > 200
        st = f"--x:{x};--y:{y};--s:{s};--i:{n % 9}" + "".join(f";--{k}:{v}" for k, v in m.items())
        small = "-s" if not big and (ROOT / f"assets/img/plate-{name}-s.webp").exists() else ""
        # phones are told a slightly smaller size, so most of them pick the light file
        src = f'src="/assets/img/plate-{name}{small}.webp"' + (f' srcset="/assets/img/plate-{name}-s.webp 360w,/assets/img/plate-{name}.webp 720w" sizes="(max-width:860px) {round(m.get("ms", 1) * .85)}vw, {s}px"' if big else "")
        c = "dish " + ("l" if x < 0 else "r") + ("" if m else " off") + (" b" if "mb" in m else "")
        out.append(f'<img class="{c}" style="{st}" {src} alt="" width="{s}" height="{s}"{"" if m else " loading=lazy"}>')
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
    data = f'\n<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")}</script>' if ld else ""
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
<ul class="fine"><li><a href="/about.html">About us</a></li><li><a href="/pricing.html">Pricing</a></li><li><a href="/contact.html">Contact us</a></li><li><a href="/refunds.html">Refunds</a></li><li><a href="/shipping.html">Shipping</a></li><li><a href="/terms.html">Terms</a></li><li><a href="/privacy.html">Privacy</a></li><li><a href="/photos.html">Photo credits</a></li></ul>
<p class="tiny">HUNGRYBLR is run by Scoops N Swirls Ice Cream LLP, Bengaluru. No ad tracking on this site.</p>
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
    return (f'<a class="lead" href="/{url_of(i["IssueNumber"])}">{photo(photo_of(i), "(max-width:860px) 100vw, 640px")}'
            f'<div><span class="num">{esc(big_number(i))}</span><h3>{esc(i["Title"])}</h3><p class="date">Issue {i["IssueNumber"]}, {i["Date"]}</p></div></a>')


# ---------- answers ----------
def read_answers():
    out = []
    for f in sorted((ROOT / "tools/answers").glob("*.html")):
        parts = f.read_text(encoding="utf-8").split("\n---\n")
        if len(parts) != 3:
            sys.exit(f"{f.name}: needs three parts with a line of --- between them: details, the answer, sources")
        a = dict(l.split(": ", 1) for l in parts[0].strip().splitlines())
        miss = [k for k in ("order", "q", "title", "short", "who", "plate", "photo", "words", "checked") if k not in a]
        if miss:
            sys.exit(f"{f.name}: missing {', '.join(miss)}")
        a.update(url=f"answers/{f.name}", body=parts[1].strip(), src=[l.split(" | ") for l in parts[2].strip().splitlines()])
        out.append(a)
    return sorted(out, key=lambda a: int(a["order"]))


def share(title, url):
    return (f'<div class="share"><a class="btn small" href="https://wa.me/?text={quote(title + chr(10) + SITE + "/" + url)}" target="_blank" rel="noopener">Send on WhatsApp</a>'
            '<button class="btn line small copy" type="button">Copy link</button></div>')


SEAT = """<aside class="side"><div class="mini"><h2>Still stuck? Ask someone who has done it</h2><p>HUNGRYBLR is a private WhatsApp group of Bengaluru's food founders.</p>
<p class="row"><span>₹4,999</span> <small>a year</small></p><a class="btn" href="/join.html?as=member">Join the group</a></div></aside>"""


def next_up(items, here):
    """items: (address, photo name, title, small print). Never shows the same photo twice on a page."""
    seen, out = {here}, []
    for u, p, t, n in items:
        p = p if p not in seen else next(x for x in ("spices", "sweets", "chai", "restaurant", "bakery", "griddle") if x not in seen)
        seen.add(p)
        out.append((u, p, t, n))
    return '<ul class="next">' + "".join(f'<li><a href="/{u}">{photo(p, "(max-width:700px) 34vw, 380px")}<span><b>{esc(t)}</b>{esc(n)}</span></a></li>' for u, p, t, n in out) + "</ul>"


issue_card = lambda i: (url_of(i["IssueNumber"]), photo_of(i), i["Title"], f'Newsletter, {i["Date"]}')
answer_card = lambda a: (a["url"], a["photo"], a["q"], a["who"])
PUBLISHER = {"@type": "Organization", "name": "HUNGRYBLR", "url": SITE + "/", "logo": SITE + "/assets/icon.png"}


def article(kind, title, desc, url, image, date):
    return {"@context": "https://schema.org", "@type": kind, "headline": title[:110], "description": desc, "url": f"{SITE}/{url}", "image": f"{SITE}/{image}",
            "datePublished": date, "dateModified": date, "author": {"@type": "Person", "name": "Revanth Dinesh", "url": "https://revanthdinesh.info"}, "publisher": PUBLISHER}


def answer_page(a, answers, issues):
    names = lambda k: [x.strip() for x in a.get(k, "").split(",") if x.strip()]
    more = [answer_card(x) for n in names("answers") for x in answers if x["url"] == f"answers/{n}.html"]
    more += [issue_card(i) for n in names("issues") for i in issues if i["IssueNumber"] == int(n)]
    src = "".join(f'<li><a href="{esc(u)}" rel="noopener">{esc(n)}</a></li>' for n, u in a["src"])
    pic = f'assets/og/{a["url"][8:-5]}.jpg'
    body = f"""<article>
<header class="top"><div class="wrap"><div class="say"><p class="back"><a href="/answers/">All answers</a></p><h1>{esc(a["q"])}</h1><p class="short">{esc(a["short"])}</p></div>
{plate(a["plate"], "(max-width:860px) 49vw, 540px")}</div></header>
<div class="wrap body"><div class="read">{a["body"]}
<div class="sources"><p><b>Checked on {a["checked"]}.</b> Something out of date? <a href="https://wa.me/919019414130">Tell us</a>.</p><ul>{src}</ul></div>
{share(a["q"], a["url"])}</div>
{SEAT}</div>
<section class="band news"><div class="wrap"><h2>Read next</h2>{next_up(more[:3], a["photo"])}{SUBSCRIBE}</div></section></article>"""
    date = datetime.strptime(a["checked"], "%d %B %Y").strftime("%Y-%m-%d")
    write(a["url"], page(f'{a["title"]} | HUNGRYBLR', a["short"], body, a["url"], pic, "Answers", ld=article("Article", a["q"], a["short"], a["url"], pic, date), kind="article"))


def answers_index(answers):
    items = "".join(f'<li><a href="/{a["url"]}">{plate(a["plate"], "136px", "")}<span><b>{esc(a["q"])}</b>{esc(a["short"])}</span></a></li>' for a in answers)
    body = f"""<section class="top find"><div class="wrap"><h1>What are you stuck on?</h1><p class="short">Straight answers for people building food businesses in Bengaluru. Every one is checked, dated and free.</p>
{ASK.replace('<input type="search"', '<input id="q" type="search"')}</div>
{plate("thali", "(max-width:860px) 49vw, 540px")}</section>
<section class="band"><div class="wrap"><div class="results" hidden><h2 tabindex="-1"></h2><ul class="hits"></ul></div>
<h2 class="every">Every answer so far</h2><ul class="served all">{items}</ul></div></section>
<section class="band news" id="send"><div class="wrap split"><div><h2>Not here? Send it to us</h2><p class="lede">We write up the questions people ask most, and we will email you if we answer yours.</p>
<p class="lede">Need to know today? <a class="link" href="/join.html?as=member">Join the group</a> and ask people who have done it.</p></div>
<form id="question" class="card"><input class="hp" name="hb_hp" tabindex="-1" autocomplete="off" aria-hidden="true">
<label class="field"><span>Your question</span><textarea name="question" required maxlength="600"></textarea></label>
<label class="field"><span>Email</span><input type="email" name="email" required autocomplete="email"></label>
<button class="btn" type="submit">Send my question</button><p class="msg" role="alert"></p></form></div></section>"""
    write("answers/index.html", page("Answers for food founders in Bengaluru | HUNGRYBLR", "Commissions, licences, rent, quick commerce, manufacturers. Short, checked answers for people building restaurants, cafés and food brands.",
          body, "answers/", "assets/og/answers.jpg", "Answers"))


# ---------- newsletter ----------
def with_anchors(i):
    """Gives every story heading an address, so search can point straight at it."""
    s, stories = BeautifulSoup(i["BodyHTML"], "html.parser"), []
    for t in s.select(".nl-tag"):
        t.string = re.sub(r"\s*·\s*", ", ", t.get_text())
    for n, h in enumerate(s.find_all("h3"), 1):
        h["id"] = f"s{n}"
        p = h.find_next("p")
        stories.append((h.get_text(" ", strip=True), p.get_text(" ", strip=True) if p else "", f's{n}'))
    return str(s), stories


def issue_page(i, k, issues, answers, body):
    n, pic = i["IssueNumber"], f'assets/og/issue-{i["IssueNumber"]:02d}.jpg'
    near = [x for x in issues[max(0, k - 1):k + 3] if x is not i][:2]
    match = max(answers, key=lambda a: (str(n) in re.split(r"\D+", a.get("issues", "")), -int(a["order"])))
    src = f'<div class="sources"><p>{esc(i["Sources"])}</p></div>' if i.get("Sources") else ""
    html_ = f"""<article>
<header class="top issue"><div class="wrap"><div class="say"><p class="back"><a href="/newsletter/">The Founder's Table</a></p><p class="num">{esc(big_number(i))}</p><h1>{esc(i["Title"])}</h1><p class="date">Issue {n}, {i["Date"]}</p></div></div>
{photo(photo_of(i), "(max-width:860px) 100vw, 46vw", lazy=False, cls="half")}</header>
<div class="wrap body"><div class="read letter">{body}{src}
{share(i["Title"], url_of(n))}</div>
{SEAT}</div>
<section class="band news"><div class="wrap"><h2>Read next</h2>{next_up([answer_card(match)] + [issue_card(x) for x in near], photo_of(i))}{SUBSCRIBE}</div></section></article>"""
    date = datetime.strptime(i["Date"], "%B %d, %Y").strftime("%Y-%m-%d")
    write(url_of(n), page(f'{i["Title"]} | HUNGRYBLR', i["Subtitle"] or i["Title"], html_, url_of(n), pic, "Newsletter", ld=article("NewsArticle", i["Title"], i["Subtitle"], url_of(n), pic, date), kind="article"))


def newsletter_index(issues):
    body = f"""<section class="top paper"><div class="wrap"><div><h1>The Founder's Table</h1><p class="short">What changed in Indian food business, what it means for yours, and one thing to do about it. All {len(issues)} issues are free.</p></div>
{SUBSCRIBE}</div></section>
<section class="band"><div class="wrap">{lead(issues[0])}{rows(issues[1:])}</div></section>"""
    write("newsletter/index.html", page("The Founder's Table, the HUNGRYBLR newsletter", "Platform economics, regulation, funding and food trends for Bengaluru's food and FMCG founders. Every issue is free to read.",
          body, "newsletter/", "assets/og/newsletter.jpg", "Newsletter"))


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
    answers = read_answers()

    # search looks through this: [title, line under it, address, extra words, 1 for an answer]
    find = [[a["q"], a["short"], "/" + a["url"], f'{a["words"]} {a["who"]}', 1] for a in answers]
    for k, i in enumerate(issues):
        body, stories = with_anchors(i)
        issue_page(i, k, issues, answers, body)
        find += [[h, p if len(p) < 130 else p[:130].rsplit(" ", 1)[0] + "...", f'/{url_of(i["IssueNumber"])}#{at}', i["Date"], 0] for h, p, at in stories]
    write("search.json", json.dumps(find, ensure_ascii=False, separators=(",", ":")))
    for a in answers:
        answer_page(a, answers, issues)
    answers_index(answers)
    newsletter_index(issues)
    write("newsletter.html", '<!DOCTYPE html><html lang="en"><meta charset="UTF-8"><title>Newsletter | HUNGRYBLR</title><meta name="robots" content="noindex">'
          "<script>var m=location.hash.match(/issue-(\\d+)/);location.replace('/newsletter/'+(m?'issue-'+m[1].padStart(2,'0')+'.html':''))</script>"
          '<meta http-equiv="refresh" content="1;url=/newsletter/"><a href="/newsletter/">The newsletter has moved here</a></html>')

    fill = {"DISHES": dishes(), "ASK": ASK + CHIPS, "LEAD": lead(issues[0]), "ISSUES": rows(issues[1:4]), "COUNT": str(len(issues)), "SUBSCRIBE": SUBSCRIBE,
            "MENU": (ROOT / "tools/menu.html").read_text(encoding="utf-8").strip()}  # the prices, on the home and pricing pages
    home = [{"@context": "https://schema.org", **PUBLISHER, "email": "hungryblr1@gmail.com", "sameAs": ["https://instagram.com/hungryblr"], "areaServed": "Bengaluru"},
            {"@context": "https://schema.org", "@type": "WebSite", "name": "HUNGRYBLR", "url": SITE + "/"}]
    for t in sorted((ROOT / "tools/pages").glob("*.html")):
        head, body = t.read_text(encoding="utf-8").split("\n---\n", 1)
        meta = dict(l.split(": ", 1) for l in head.splitlines())
        for k, v in fill.items():
            body = body.replace("{{" + k + "}}", v)
        first = t.name == "index.html"
        write(t.name, page(meta["title"], meta["desc"], body, "" if first else t.name, meta.get("image", "assets/og/home.jpg"),
              meta.get("current", "Home" if first else ""), meta.get("index", "yes") == "yes", home if first else None))

    pics = {"home": dict(title="Someone at this table has already solved it.", plates=[("thali", 700, -60, 640), ("coffee", 628, 440, 170)]),
            "answers": dict(title="What are you stuck on?", plates=[("dosa", 690, 0, 630)]),
            "newsletter": dict(title="The Founder's Table", photo="chai-1400", note="A free newsletter for food founders"),
            "join": dict(title="Take a seat", plates=[("idliplate", 690, 0, 630)], note="₹4,999 a year for founders"),
            "cofounder": dict(title="I am looking for a co-founder", photo="revanth", note="Bengaluru, 20 hours a week or more")}
    pics.update({a["url"][8:-5]: dict(title=a["q"], plates=[(a["plate"], 700, 10, 610)], note=f'Checked on {a["checked"]}') for a in answers})
    pics.update({f'issue-{i["IssueNumber"]:02d}': dict(title=i["Title"], photo=PHOTOS[photo_of(i)][1], num=big_number(i)) for i in issues})
    cards.make(pics)

    top = issues[0]
    write("latest.json", json.dumps({"number": top["IssueNumber"], "title": top["Title"], "summary": top["Subtitle"], "url": f'{SITE}/{url_of(top["IssueNumber"])}'}, ensure_ascii=False))
    urls = ["", "join.html", "answers/"] + [a["url"] for a in answers] + ["newsletter/", "about.html", "pricing.html", "cofounder.html", "partners.html", "contact.html", "refunds.html", "shipping.html", "privacy.html", "terms.html", "photos.html"] + [url_of(i["IssueNumber"]) for i in issues]
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"<url><loc>{SITE}/{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\nDisallow: /tools/\nDisallow: /issues/\n\nSitemap: {SITE}/sitemap.xml\n")
    print(f"Built {len(issues)} issues and {len(answers)} answers. Latest issue: {top['IssueNumber']}")


if __name__ == "__main__":
    main()
