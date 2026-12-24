#!/usr/bin/env python3
"""Builds the newsletter pages, homepage list, sitemap and latest.json.

To publish an issue: upload its HTML file into the issues/ folder on GitHub
(name must contain IssueNN, for example HUNGRYBLR_Newsletter_Issue17_2027-01-10.html).
A GitHub Action runs this script, the site updates, and the Google Script then
emails subscribers.
"""
import html, json, re, sys
from pathlib import Path
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
SITE = "https://hungryblr.in"
EM = "\u2014"
NUMBERS = {1: "45%", 2: "10%", 3: "10,000", 4: "120", 5: "₹3", 6: "10%", 7: "₹22,624 Cr", 8: "1 nutrient", 9: "3 days",
           10: "$7Bn to $3Bn", 11: "₹2,000", 12: "94.4%", 13: "17%", 14: "0.4%", 15: "10–15%", 16: "+46%"}


def no_dashes(t):
    return re.sub(r"\s*" + EM + r"\s*(\S)", lambda m: (". " if m[1].isupper() else ", ") + m[1], t).replace(EM, ",")


def convert(path):
    """Turn one newsletter HTML file from the content routine into a record."""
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


def page(title, desc, body, path="", image="og-image.png", current="", index=True):
    links = [("/#membership", "Membership"), ("/newsletter/", "Newsletter"), ("/cofounder.html", "Co-founder"), ("/#founder", "About")]
    nav = "".join(f'<a href="{h}"{" aria-current=page" if n == current else ""}>{n}</a>' for h, n in links)
    e = lambda t: html.escape(t, quote=True)
    url = f"{SITE}/{path}"
    meta = f'''<link rel="canonical" href="{url}">
<meta property="og:type" content="website"><meta property="og:site_name" content="HUNGRYBLR"><meta property="og:url" content="{url}">
<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{SITE}/{image}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">''' if index else '<meta name="robots" content="noindex">'
    return f'''<!DOCTYPE html>
<html lang="en-IN">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
{meta}
<meta name="theme-color" content="#111111"><link rel="icon" href="/assets/icon.png"><link rel="apple-touch-icon" href="/assets/icon.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@800;900&family=Barlow:wght@400;500;600;700&display=swap">
<link rel="stylesheet" href="/assets/site.css?v=2">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="nav"><div class="wrap">
<a class="brand" href="/"><img class="mark" src="/assets/mark.png" alt="" width="178" height="152"><img class="word" src="/assets/word.png" alt="HUNGRYBLR" width="532" height="71"></a>
<nav aria-label="Main">{nav}</nav>
<a class="btn gold small" href="/join.html">Join</a>
<button class="menu" aria-expanded="false">Menu</button>
</div></header>
<main id="main">
{body}
</main>
<footer><div class="wrap">
<a class="brand" href="/"><img class="mark" src="/assets/mark.png" alt="" width="178" height="152"><img class="word" src="/assets/word.png" alt="HUNGRYBLR home" width="532" height="71"></a>
<ul><li><a href="/join.html">Join</a></li><li><a href="/newsletter/">Newsletter</a></li><li><a href="/cofounder.html">Co-founder</a></li><li><a href="/#partners">Partners</a></li></ul>
<ul><li><a href="https://wa.me/919019414130">WhatsApp 90194 14130</a></li><li><a href="mailto:hungryblr1@gmail.com">hungryblr1@gmail.com</a></li><li><a href="https://instagram.com/hungryblr">Instagram @hungryblr</a></li></ul>
<p class="tiny">HUNGRYBLR is run by Scoops N Swirls Ice Cream LLP, Bengaluru. No ad tracking on this site. <a href="/privacy.html">Privacy</a> and <a href="/terms.html">Terms</a>.</p>
</div></footer>
<script src="/assets/site.js?v=2" defer></script>
</body>
</html>
'''


def url_of(n):
    return f"newsletter/issue-{n:02d}.html"


def rows(issues):
    return '<ul class="issues">' + "".join(
        f'<li><a href="/{url_of(i["IssueNumber"])}"><span class="n">{html.escape(big_number(i))}</span>'
        f'<span class="t">{html.escape(i["Title"])}<span class="d">Issue {i["IssueNumber"]}, {i["Date"]}</span></span></a></li>' for i in issues) + "</ul>"


SUBSCRIBE = '''<div class="sub"><div><h3>Get the next one by email</h3><p>Free. Unsubscribe any time.</p></div>
<form class="subscribe"><input class="hp" name="hb_hp" tabindex="-1" autocomplete="off" aria-hidden="true">
<input type="email" name="email" required autocomplete="email" aria-label="Your email" placeholder="you@example.com">
<button class="btn" type="submit" data-busy="Subscribing">Subscribe</button><p class="msg" role="status"></p></form></div>'''


def write(path, text):
    assert EM not in text, f"em dash in {path}"
    (ROOT / path).parent.mkdir(exist_ok=True)
    (ROOT / path).write_text(text, encoding="utf-8")


def main():
    data = ROOT / "newsletters.json"
    issues = {i["IssueNumber"]: i for i in json.loads(data.read_text(encoding="utf-8"))}
    for f in sorted((ROOT / "issues").glob("*.html")):
        r = convert(f)
        issues[r["IssueNumber"]] = r
    issues = sorted(issues.values(), key=lambda i: -i["IssueNumber"])
    data.write_text(json.dumps(issues, indent=1, ensure_ascii=False), encoding="utf-8")

    for k, i in enumerate(issues):
        n = i["IssueNumber"]
        nav = "".join(f'<p><a class="link" href="/{url_of(x["IssueNumber"])}">{w}: {html.escape(x["Title"])}</a></p>'
                      for w, x in (("Next", issues[k - 1] if k else None), ("Previous", issues[k + 1] if k + 1 < len(issues) else None)) if x)
        src = f'<p class="sources">{html.escape(i["Sources"])}</p>' if i.get("Sources") else ""
        write(url_of(n), page(f'{i["Title"]} | HUNGRYBLR', i["Subtitle"] or i["Title"],
              f'<article class="band"><div class="wrap"><div class="read"><p class="date">The Founder\'s Table, issue {n}. {i["Date"]}</p><h1>{html.escape(i["Title"])}</h1>'
              f'<hr>{i["BodyHTML"]}{src}<hr>{nav}{SUBSCRIBE}</div></div></article>', url_of(n), current="Newsletter"))
    write("newsletter/index.html", page("The Founder's Table, the HUNGRYBLR newsletter", "Platform economics, regulation, funding and food trends for Bengaluru's food and FMCG founders. Every issue is free to read.",
          f'<section class="yellow intro"><div class="wrap"><h1>The Founder\'s Table</h1><p class="lede">What changed in Indian food and FMCG, what it means for your business, and one thing to do about it. All {len(issues)} issues are free.</p></div></section>'
          f'<section class="band"><div class="wrap">{rows(issues)}{SUBSCRIBE}</div></section>', "newsletter/", current="Newsletter"))
    write("newsletter.html", '<!DOCTYPE html><html lang="en"><meta charset="UTF-8"><title>Newsletter | HUNGRYBLR</title><meta name="robots" content="noindex">'
          "<script>var m=location.hash.match(/issue-(\\d+)/);location.replace('/newsletter/'+(m?'issue-'+m[1].padStart(2,'0')+'.html':''))</script>"
          '<meta http-equiv="refresh" content="1;url=/newsletter/"><a href="/newsletter/">The newsletter has moved here</a></html>')

    for t in sorted((ROOT / "tools/pages").glob("*.html")):
        raw = t.read_text(encoding="utf-8")
        head, body = raw.split("\n---\n", 1)
        meta = dict(l.split(": ", 1) for l in head.splitlines())
        body = body.replace("{{ISSUES}}", rows(issues[:5])).replace("{{COUNT}}", str(len(issues))).replace("{{SUBSCRIBE}}", SUBSCRIBE)
        write(t.name, page(meta["title"], meta["desc"], body, "" if t.name == "index.html" else t.name,
              meta.get("image", "og-image.png"), meta.get("current", ""), meta.get("index", "yes") == "yes"))

    top = issues[0]
    (ROOT / "latest.json").write_text(json.dumps({"number": top["IssueNumber"], "title": top["Title"], "summary": top["Subtitle"],
        "url": f'{SITE}/{url_of(top["IssueNumber"])}'}, ensure_ascii=False), encoding="utf-8")
    urls = ["", "join.html", "cofounder.html", "newsletter/", "privacy.html", "terms.html"] + [url_of(i["IssueNumber"]) for i in issues]
    (ROOT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"<url><loc>{SITE}/{u}</loc></url>\n" for u in urls) + "</urlset>\n")
    (ROOT / "robots.txt").write_text(f"User-agent: *\nAllow: /\nDisallow: /tools/\nDisallow: /issues/\n\nSitemap: {SITE}/sitemap.xml\n")
    print(f"Built {len(issues)} issues. Latest: {top['IssueNumber']}")


if __name__ == "__main__":
    main()
