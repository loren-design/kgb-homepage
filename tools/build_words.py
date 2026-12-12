#!/usr/bin/env python3
"""Build the /words/ pages for knowgodbetter.org from the Pray Out Loud app.

Usage:
  python3 tools/build_words.py PATH/TO/Prayer-Reader/index.html

Reads the GLOSSARY block in the app, then writes:
  words/index.html               list of every word
  words/<slug>/index.html        one page per word (own title, description, share image)
  words/<slug>/share.jpg         share picture (needs playwright; skipped if missing)

Every page is staging: noindex. Flip it only after Loren says yes to
"Is this ready to go live?"
"""
import html, json, os, re, subprocess, sys

SITE = "https://knowgodbetter.org"
APP = "https://pray.knowgodbetter.org"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "words")
NOINDEX = '<meta name="robots" content="noindex,nofollow">'


def load_glossary(app_html):
    t = open(app_html, encoding="utf-8").read()
    i = t.index("const GLOSSARY={")
    depth = 0
    for j in range(i + len("const GLOSSARY="), len(t)):
        if t[j] == "{":
            depth += 1
        elif t[j] == "}":
            depth -= 1
            if depth == 0:
                break
    js = t[i:j + 1].replace("const GLOSSARY", "globalThis.G", 1)
    node = ("eval(require('fs').readFileSync(0,'utf8'));const o={};"
            "for(const[k,v]of Object.entries(G)){const c={...v};delete c.rx;o[k]=c;}"
            "process.stdout.write(JSON.stringify(o));")
    out = subprocess.run(["node", "-e", node], input=js, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def slugify(word):
    s = word.lower().replace("&", "and").replace("'", "").replace("\u2019", "")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s


def plain(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def cut(s, n):
    if len(s) <= n:
        return s
    s = s[: n - 1]
    return s[: s.rfind(" ")].rstrip(",;:—-") + "…"


TITLE_OVERRIDES = {
    "Saved": "What Does It Mean to Be Saved? | Know God Better",
    "Inhabits": "God Inhabits Our Praise: What It Means | Know God Better",
    "Transgressions & Iniquities": "Transgression and Iniquity: What They Mean",
}


def titlecase(word):
    small = {"of", "and", "the", "a", "to"}
    return " ".join(w if (i and w in small) else w[:1].upper() + w[1:] for i, w in enumerate(word.split()))


def title_for(word):
    if word in TITLE_OVERRIDES:
        return TITLE_OVERRIDES[word]
    word = titlecase(word)
    for t in (f"What Does {word} Mean in the Bible? | Know God Better",
              f"What Does {word} Mean in the Bible?",
              f"{word}: What It Really Means"):
        if len(t) <= 60:
            return t
    return cut(f"{word}: What It Really Means", 60)


CSS = """
:root{--bg:#12100e;--bg2:#1b1815;--ink:#f4efe7;--muted:#a89f92;--gold:#c9a24b;--gold-soft:#e6c987;--line:#2c2823;--cream-head:#8a6a1f;--card-ink:#4a4234;--body:18px;--small:16px}
@media (min-width:900px){:root{--body:19px;--small:17px}}
*{margin:0;padding:0;box-sizing:border-box}
body{background:var(--bg);color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;line-height:1.6;-webkit-font-smoothing:antialiased}
a{color:var(--gold-soft);text-decoration:none}
.wrap{max-width:700px;margin:0 auto;padding:0 20px}
.topband{background:var(--ink);border-bottom:1px solid var(--gold);padding:12px 0}
.logo{display:flex;align-items:center;justify-content:center;gap:10px}
.logo svg{width:40px;height:40px}
.logo span{font-family:Georgia,serif;font-size:17px;letter-spacing:.06em;color:#241f18}
.logo span b{font-weight:normal;color:#8a6a1f}
.logo .name{display:flex;flex-direction:column;align-items:center;line-height:1.1}
.logo .min{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;font-size:10px;letter-spacing:.55em;padding-left:.55em;color:#8a6a1f;margin-top:3px}
.hero{text-align:center;padding:48px 0 36px}
.eyebrow{font-size:13px;letter-spacing:.14em;text-transform:uppercase;color:var(--gold);margin-bottom:12px}
h1{font-family:Georgia,serif;font-weight:normal;font-size:clamp(30px,7vw,44px);line-height:1.2;margin-bottom:18px}
.icon{font-size:44px;line-height:1;margin-bottom:14px}
.def{font-family:Georgia,serif;font-style:italic;color:var(--gold-soft);font-size:clamp(20px,4.8vw,25px);line-height:1.45;max-width:600px;margin:0 auto}
section{padding:40px 0;border-top:1px solid var(--line)}
.cards{display:grid;gap:14px}
.card{background:var(--ink);border:1px solid var(--gold);border-radius:12px;padding:20px 22px}
.card h2{font-family:Georgia,serif;font-weight:normal;font-size:21px;color:var(--cream-head);margin-bottom:6px}
.card p{font-size:var(--small);color:var(--card-ink);line-height:1.6}
.card strong{color:#241f18}
.sechead{font-family:Georgia,serif;font-weight:normal;font-size:clamp(26px,5.6vw,34px);line-height:1.25;color:var(--gold-soft);margin:0 0 20px}
.cta{text-align:center}
.cta p{font-size:var(--body);margin-bottom:22px}
.btn{display:inline-block;background:#e3b654;color:#241f18;font-family:Georgia,serif;font-weight:bold;letter-spacing:.08em;text-transform:uppercase;font-size:15px;padding:13px 32px;border-radius:999px;box-shadow:0 3px 0 #8a6a1f}
.more{display:flex;flex-wrap:wrap;gap:10px}
.more a{border:1px solid var(--line);border-radius:999px;padding:8px 16px;font-family:Georgia,serif;font-size:15px}
.more a:hover{border-color:var(--gold)}
.list{display:grid;grid-template-columns:repeat(auto-fill,minmax(190px,1fr));gap:12px}
.list a{display:block;background:var(--ink);border:1px solid var(--gold);border-radius:12px;padding:14px 16px;color:#241f18;font-family:Georgia,serif;font-size:18px}
.list a span{display:block;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;font-size:14px;color:var(--card-ink);margin-top:4px;line-height:1.45}
.search{display:flex;align-items:center;gap:12px;background:var(--ink);border:1px solid var(--gold);border-radius:999px;padding:12px 20px;margin-bottom:12px;position:sticky;top:10px;z-index:5;box-shadow:0 6px 18px rgba(0,0,0,.35)}
.search svg{width:22px;height:22px;stroke:#8a6a1f;flex-shrink:0}
.search input{flex:1;border:none;background:none;font-size:var(--body);color:#241f18;outline:none;min-width:0}
.search input::placeholder{color:#8f8573}
.count{font-size:13px;letter-spacing:.08em;color:var(--muted);margin:0 0 16px 6px}
.none{font-size:var(--body);color:var(--muted);text-align:center;padding:20px 0}
.list a[hidden]{display:none}
footer{border-top:1px solid var(--line);padding:32px 0 44px;text-align:center;font-size:13px;color:var(--muted)}
footer a{color:var(--muted);margin:0 8px}
"""

LOGO = ('<svg viewBox="0 0 32 32" fill="none" aria-hidden="true"><path d="M8 28V10a2 2 0 0 1 1-1.7l6-3.6a2 2 0 0 1 2 0l6 3.6A2 2 0 0 1 24 10v18" '
        'stroke="#8a6a1f" stroke-width="1.6" stroke-linecap="round"/><path d="M5 28h22" stroke="#8a6a1f" stroke-width="1.6" stroke-linecap="round"/>'
        '<circle cx="16" cy="13" r="2.4" fill="#b8860b"/><path d="M16 5V2M23.5 7.5l2-2M8.5 7.5l-2-2" stroke="#b8860b" stroke-width="1.4" stroke-linecap="round"/></svg>')


def head(title, desc, url, image, jsonld):
    e = html.escape
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
{NOINDEX}
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Know God Better">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{image}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{image}">
<link rel="icon" type="image/svg+xml" href="/favicon.svg">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<meta name="theme-color" content="#12100e">
<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>
<script data-goatcounter="https://knowgodbetter.goatcounter.com/count" async src="//gc.zgo.at/count.js"></script>
<style>{CSS}</style>
</head>
<body>
<div class="topband"><a class="logo" href="/">{LOGO}<span class="name"><span>Know God <b>Better</b></span><small class="min">MINISTRIES</small></span></a></div>
"""


FOOT = """<footer><div class="wrap"><a href="/">Home</a> &middot; <a href="/words/">All words</a> &middot; <a href="/privacy">Privacy</a> &middot; <a href="/terms">Terms</a></div></footer>
</body>
</html>
"""


def word_page(key, g, slug, others):
    word = g["word"]
    url = f"{SITE}/words/{slug}/"
    title = title_for(word)
    desc = cut(plain(g["def"]), 155)
    image = f"{SITE}/words/{slug}/share.jpg"
    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "DefinedTerm", "name": word, "description": plain(g["def"]), "url": url,
             "inDefinedTermSet": {"@type": "DefinedTermSet", "name": "What It Really Means", "url": f"{SITE}/words/"}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Know God Better", "item": f"{SITE}/"},
                {"@type": "ListItem", "position": 2, "name": "What It Really Means", "item": f"{SITE}/words/"},
                {"@type": "ListItem", "position": 3, "name": word, "item": url}]},
        ],
    }
    cards = []
    if g.get("heb"):
        cards.append(("The Hebrew", g["heb"]))
    if g.get("grk"):
        cards.append(("The Greek", g["grk"]))
    if g.get("ana"):
        cards.append(("Picture it", g["ana"]))
    cards_html = "\n".join(f'      <div class="card"><h2>{h}</h2><p>{body}</p></div>' for h, body in cards)
    more = "\n".join(f'      <a href="/words/{s}/">{html.escape(w)}</a>' for s, w in others)
    return head(title, desc, url, image, ld) + f"""<header class="hero">
  <div class="wrap">
    <p class="eyebrow">What it really means</p>
    <div class="icon" aria-hidden="true">{g.get("ic", "")}</div>
    <h1>{html.escape(word)}</h1>
    <p class="def">{g["def"]}</p>
  </div>
</header>

<section>
  <div class="wrap">
    <h2 class="sechead">Where the word comes from</h2>
    <div class="cards">
{cards_html}
    </div>
  </div>
</section>

<section class="cta">
  <div class="wrap">
    <h2 class="sechead">Now pray it out loud.</h2>
    <p>Hear it read in a real voice, then say it yourself.</p>
    <a class="btn" href="{APP}#{key}">Pray it now</a>
  </div>
</section>

<section>
  <div class="wrap">
    <p class="eyebrow">More words, made plain</p>
    <div class="more">
{more}
    </div>
  </div>
</section>
""" + FOOT


def index_page(items):
    url = f"{SITE}/words/"
    title = "What It Really Means: Bible Words Made Plain | Know God Better"
    if len(title) > 60:
        title = "Bible Words Made Plain: What They Really Mean"
    desc = "Grace, mercy, redeemed, justified. Big Bible words in plain English, with the Hebrew and Greek behind them. Free, no signup."
    ld = {"@context": "https://schema.org", "@type": "DefinedTermSet", "name": "What It Really Means", "url": url,
          "hasDefinedTerm": [{"@type": "DefinedTerm", "name": g["word"], "url": f"{SITE}/words/{s}/"} for s, k, g in items]}
    def hay(g):
        return html.escape(" ".join(plain(g.get(x, "")) for x in ("word", "def", "heb", "grk", "ana")).lower())
    cards = "\n".join(
        f'      <a href="/words/{s}/" data-q="{hay(g)}">{html.escape(g["word"])}<span>{html.escape(cut(plain(g["def"]), 70))}</span></a>'
        for s, k, g in sorted(items, key=lambda i: i[2]["word"].lower()))
    return head(title, desc, url, f"{SITE}/og.png", ld) + f"""<header class="hero">
  <div class="wrap">
    <p class="eyebrow">What it really means</p>
    <h1>Bible words, made plain.</h1>
    <p class="def">Church words can sound like a foreign language. Here's what they really mean, and the Hebrew and Greek behind them.</p>
  </div>
</header>

<section>
  <div class="wrap">
    <label class="search" for="q">
      <svg viewBox="0 0 24 24" fill="none" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg>
      <input id="q" type="search" placeholder="Search a word, like grace or shame" autocomplete="off" aria-label="Search Bible words">
    </label>
    <p class="count" id="count" aria-live="polite">{len(items)} words</p>
    <div class="list" id="list">
{cards}
    </div>
    <p class="none" id="none" hidden>No word matches that yet. <a href="{APP}#words">Try the full word list in the app &rarr;</a></p>
  </div>
</section>
<script>
(function(){{
  var q=document.getElementById('q'),cards=[].slice.call(document.querySelectorAll('#list a')),
      count=document.getElementById('count'),none=document.getElementById('none'),total=cards.length;
  function run(){{
    var v=q.value.trim().toLowerCase(),n=0;
    cards.forEach(function(c){{var hit=!v||c.getAttribute('data-q').indexOf(v)>-1;c.hidden=!hit;if(hit)n++;}});
    count.textContent=v?(n+(n===1?' word':' words')+' found'):(total+' words');
    none.hidden=n>0;
  }}
  q.addEventListener('input',run);
  var m=location.search.match(/[?&]q=([^&]+)/);if(m){{q.value=decodeURIComponent(m[1].replace(/[+]/g,' '));run();}}
}})();
</script>
""" + FOOT


SHARE_HTML = """<!DOCTYPE html><html><head><meta charset="UTF-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1200px;height:630px;background:radial-gradient(circle at 50% 30%,#3a2f1c 0%,#12100e 62%);color:#f4efe7;font-family:Georgia,serif;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:60px 90px;position:relative}}
.eb{{font-family:-apple-system,"Segoe UI",Roboto,sans-serif;font-size:24px;letter-spacing:.22em;text-transform:uppercase;color:#c9a24b;margin-bottom:22px}}
h1{{font-weight:normal;font-size:{size}px;line-height:1.1;margin-bottom:26px}}
p{{font-style:italic;color:#e6c987;font-size:34px;line-height:1.35;max-width:980px}}
.brand{{position:absolute;bottom:34px;font-family:-apple-system,"Segoe UI",Roboto,sans-serif;font-size:22px;letter-spacing:.12em;color:#a89f92}}
.brand b{{color:#c9a24b;font-weight:normal}}
.bar{{position:absolute;top:0;left:0;right:0;height:10px;background:#c9a24b}}
</style></head><body><div class="bar"></div>
<div class="eb">What it really means</div><h1>{word}</h1><p>{line}</p>
<div class="brand">KNOW GOD <b>BETTER</b> &middot; knowgodbetter.org</div></body></html>"""


def build_share_images(items):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("playwright missing: share images skipped")
        return
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1200, "height": 630})
        for s, k, g in items:
            word = g["word"]
            size = 110 if len(word) <= 12 else (84 if len(word) <= 20 else 66)
            line = html.escape(cut(plain(g["def"]).split(". ")[0].rstrip(".") + ".", 120))
            pg.set_content(SHARE_HTML.format(word=html.escape(word), line=line, size=size))
            pg.screenshot(path=os.path.join(OUT, s, "share.jpg"), type="jpeg", quality=82)
        b.close()


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    g = load_glossary(sys.argv[1])
    items = []
    seen = set()
    for k, v in g.items():
        s = slugify(v["word"])
        if s in seen:
            s = k
        seen.add(s)
        items.append((s, k, v))
    os.makedirs(OUT, exist_ok=True)
    for idx, (s, k, v) in enumerate(items):
        others = [(items[(idx + n) % len(items)][0], items[(idx + n) % len(items)][2]["word"]) for n in range(1, 7)]
        os.makedirs(os.path.join(OUT, s), exist_ok=True)
        with open(os.path.join(OUT, s, "index.html"), "w", encoding="utf-8") as f:
            f.write(word_page(k, v, s, others))
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
        f.write(index_page(items))
    build_share_images(items)
    print(f"built {len(items)} word pages + index")
    for s, k, v in items:
        print(f"  /words/{s}/  ->  {APP}#{k}  |  {title_for(v['word'])}")


if __name__ == "__main__":
    main()
