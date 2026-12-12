#!/usr/bin/env python3
"""Build the /rooms/ pages for knowgodbetter.org from the Pray Out Loud app.

Usage:
  python3 tools/build_rooms.py PATH/TO/Prayer-Reader/index.html

Reads ROOMS and the prayers (D) from the app, then writes:
  rooms/index.html               every room, grouped, with a search bar
  rooms/<slug>/index.html        one page per room (own title, description, share image)
  rooms/<slug>/share.jpg         share picture

Every page is staging: noindex. Flip it only after Loren says yes to
"Is this ready to go live?"
"""
import html, json, os, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_words import SITE, APP, ROOT, head, FOOT, cut, plain, slugify  # noqa: E402

OUT = os.path.join(ROOT, "rooms")
FOOT_R = FOOT.replace('<a href="/words/">All words</a>', '<a href="/rooms/">All rooms</a> &middot; <a href="/words/">Words</a>')

EXTRA_CSS = """<style>
.q{font-family:Georgia,serif;font-style:italic;color:var(--gold-soft);font-size:clamp(20px,4.8vw,25px);line-height:1.45;max-width:600px;margin:0 auto 14px}
.blurb{font-size:var(--body);color:var(--ink);max-width:560px;margin:0 auto}
.prayers{display:grid;gap:12px}
.prayers a{display:block;background:var(--ink);border:1px solid var(--gold);border-radius:12px;padding:16px 20px;color:#241f18}
.prayers b{display:block;font-family:Georgia,serif;font-weight:normal;font-size:19px;line-height:1.4;color:#241f18}
.prayers span{display:block;font-size:14px;letter-spacing:.06em;color:#8a6a1f;margin-top:6px}
.grp{margin-bottom:34px}
.grp h2{font-family:Georgia,serif;font-weight:normal;font-size:24px;color:var(--gold-soft);margin:0 0 14px}
.search{display:flex;align-items:center;gap:12px;background:var(--ink);border:1px solid var(--gold);border-radius:999px;padding:12px 20px;margin-bottom:12px;position:sticky;top:10px;z-index:5;box-shadow:0 6px 18px rgba(0,0,0,.35)}
.search svg{width:22px;height:22px;stroke:#8a6a1f;flex-shrink:0}
.search input{flex:1;border:none;background:none;font-size:var(--body);color:#241f18;outline:none;min-width:0}
.search input::placeholder{color:#8f8573}
.count{font-size:13px;letter-spacing:.08em;color:var(--muted);margin:0 0 20px 6px}
.none{font-size:var(--body);color:var(--muted);text-align:center;padding:20px 0}
.list a[hidden],.grp[hidden]{display:none}
</style>
"""


def load(app_html):
    node = r"""
const fs=require('fs');const t=fs.readFileSync(process.argv[1],'utf8');
function grab(name){const i=t.indexOf('const '+name+'=');let s=i+('const '+name+'=').length;const o=t[s],c=o=='{'?'}':']';let d=0,j=s;for(;j<t.length;j++){if(t[j]==o)d++;else if(t[j]==c){d--;if(d==0)break;}}return t.slice(s,j+1);}
const R=eval('('+grab('ROOMS')+')'),D=eval('('+grab('D')+')');
process.stdout.write(JSON.stringify({R,D}));"""
    out = subprocess.run(["node", "-e", node, app_html], capture_output=True, text=True, check=True)
    data = json.loads(out.stdout)
    return data["R"], {p["n"]: p for p in data["D"]}


def split_title(t):
    main, _, sub = t.partition(" — ")
    return main.strip(), sub.strip()


def page_title(room):
    for t in (f"{room['pq']} | Know God Better", room["pq"], f"{room['t']} | Know God Better"):
        if len(t) <= 60:
            return t
    return cut(room["pq"], 60)


def room_page(gkey, gname, idx, room, slug, prayers, siblings):
    url = f"{SITE}/rooms/{slug}/"
    n = len(room["ns"])
    title = page_title(room)
    desc = cut(f"{plain(room['b'])} {n} short prayers from Scripture to pray out loud. Free, no signup.", 155)
    ld = {"@context": "https://schema.org", "@graph": [
        {"@type": "CollectionPage", "name": room["t"], "headline": room["pq"], "description": plain(room["b"]), "url": url,
         "isPartOf": {"@type": "WebSite", "name": "Know God Better", "url": f"{SITE}/"}},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Know God Better", "item": f"{SITE}/"},
            {"@type": "ListItem", "position": 2, "name": "Rooms", "item": f"{SITE}/rooms/"},
            {"@type": "ListItem", "position": 3, "name": room["t"], "item": url}]}]}
    items = []
    for num in room["ns"]:
        p = prayers.get(num)
        if not p:
            continue
        items.append(f'      <a href="{APP}#p/{num}"><b>{html.escape(plain(p["h"]))}</b><span>{html.escape(p.get("r", ""))} &middot; Pray it &rarr;</span></a>')
    sib = "\n".join(f'      <a href="/rooms/{s}/">{html.escape(t)}</a>' for s, t in siblings)
    return head(title, desc, url, f"{url}share.jpg", ld).replace("</head>", EXTRA_CSS + "</head>", 1) + f"""<header class="hero">
  <div class="wrap">
    <p class="eyebrow">{html.escape(gname)}</p>
    <div class="icon" aria-hidden="true">{room.get("ic", "")}</div>
    <h1>{html.escape(room["t"])}</h1>
    <p class="q">&ldquo;{html.escape(room["pq"])}&rdquo;</p>
    <p class="blurb">{html.escape(plain(room["b"]))}</p>
  </div>
</header>

<section>
  <div class="wrap">
    <h2 class="sechead">Pray these out loud.</h2>
    <div class="prayers">
{chr(10).join(items)}
    </div>
  </div>
</section>

<section class="cta">
  <div class="wrap">
    <h2 class="sechead">Hear them in a real voice.</h2>
    <p>Open this room in the app and pray along, one at a time.</p>
    <a class="btn" href="{APP}#r/{gkey}/{idx + 1}">Open this room</a>
  </div>
</section>

<section>
  <div class="wrap">
    <p class="eyebrow">More rooms like this</p>
    <div class="more">
{sib}
    </div>
  </div>
</section>
""" + FOOT_R


def index_page(groups):
    url = f"{SITE}/rooms/"
    title = "Prayer Rooms: Real Questions, Real Prayers | Know God Better"
    if len(title) > 60:
        title = "Prayer Rooms: Real Questions, Real Prayers"
    desc = "Is God really good? Am I really saved? Does He still heal? Pick the question you're carrying and pray Scripture out loud. Free, no signup."
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": "Prayer Rooms", "url": url}
    blocks = []
    total = 0
    for gname, rooms in groups:
        cards = []
        for slug, room in rooms:
            total += 1
            hay = html.escape(" ".join([room["t"], room["pq"], plain(room["b"]), gname]).lower())
            cards.append(f'        <a href="/rooms/{slug}/" data-q="{hay}">{html.escape(room["t"])}<span>{html.escape(room["pq"])}</span></a>')
        blocks.append(f'    <div class="grp">\n      <h2>{html.escape(gname)}</h2>\n      <div class="list">\n' + "\n".join(cards) + "\n      </div>\n    </div>")
    return head(title, desc, url, f"{SITE}/og.png", ld).replace("</head>", EXTRA_CSS + "</head>", 1) + f"""<header class="hero">
  <div class="wrap">
    <p class="eyebrow">Prayer rooms</p>
    <h1>Bring the question you're carrying.</h1>
    <p class="def">Each room starts with a real question and gives you Scripture to pray out loud.</p>
  </div>
</header>

<section>
  <div class="wrap">
    <label class="search" for="q">
      <svg viewBox="0 0 24 24" fill="none" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/></svg>
      <input id="q" type="search" placeholder="Search, like healing or forgive" autocomplete="off" aria-label="Search prayer rooms">
    </label>
    <p class="count" id="count" aria-live="polite">{total} rooms</p>
    <div id="groups">
{chr(10).join(blocks)}
    </div>
    <p class="none" id="none" hidden>No room matches that yet. <a href="{APP}">Open the app &rarr;</a></p>
  </div>
</section>
<script>
(function(){{
  var q=document.getElementById('q'),cards=[].slice.call(document.querySelectorAll('.list a')),grps=[].slice.call(document.querySelectorAll('.grp')),
      count=document.getElementById('count'),none=document.getElementById('none'),total=cards.length;
  function run(){{
    var v=q.value.trim().toLowerCase(),n=0;
    cards.forEach(function(c){{var hit=!v||c.getAttribute('data-q').indexOf(v)>-1;c.hidden=!hit;if(hit)n++;}});
    grps.forEach(function(g){{g.hidden=!g.querySelector('.list a:not([hidden])');}});
    count.textContent=v?(n+(n===1?' room':' rooms')+' found'):(total+' rooms');
    none.hidden=n>0;
  }}
  q.addEventListener('input',run);
  var m=location.search.match(/[?&]q=([^&]+)/);if(m){{q.value=decodeURIComponent(m[1].replace(/[+]/g,' '));run();}}
}})();
</script>
""" + FOOT_R


SHARE = """<!DOCTYPE html><html><head><meta charset="UTF-8"><style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:1200px;height:630px;background:radial-gradient(circle at 50% 30%,#3a2f1c 0%,#12100e 62%);color:#f4efe7;font-family:Georgia,serif;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:60px 90px;position:relative}}
.eb{{font-family:-apple-system,"Segoe UI",Roboto,sans-serif;font-size:24px;letter-spacing:.22em;text-transform:uppercase;color:#c9a24b;margin-bottom:22px}}
h1{{font-weight:normal;font-size:{size}px;line-height:1.12;margin-bottom:26px}}
p{{font-style:italic;color:#e6c987;font-size:36px;line-height:1.35;max-width:980px}}
.brand{{position:absolute;bottom:34px;font-family:-apple-system,"Segoe UI",Roboto,sans-serif;font-size:22px;letter-spacing:.12em;color:#a89f92}}
.brand b{{color:#c9a24b;font-weight:normal}}
.bar{{position:absolute;top:0;left:0;right:0;height:10px;background:#c9a24b}}
</style></head><body><div class="bar"></div>
<div class="eb">{eb}</div><h1>{title}</h1><p>&ldquo;{q}&rdquo;</p>
<div class="brand">KNOW GOD <b>BETTER</b> &middot; knowgodbetter.org</div></body></html>"""


def share_images(rows):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("playwright missing: share images skipped")
        return
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1200, "height": 630})
        for slug, gname, room in rows:
            t = room["t"]
            size = 92 if len(t) <= 18 else (74 if len(t) <= 28 else 60)
            pg.set_content(SHARE.format(eb=html.escape(gname), title=html.escape(t), q=html.escape(room["pq"]), size=size))
            pg.screenshot(path=os.path.join(OUT, slug, "share.jpg"), type="jpeg", quality=82)
        b.close()


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    R, prayers = load(sys.argv[1])
    os.makedirs(OUT, exist_ok=True)
    seen, groups, rows = set(), [], []
    plan = []
    for gkey, g in R.items():
        gname, _ = split_title(g["title"])
        grooms = []
        for i, room in enumerate(g["rooms"]):
            slug = slugify(room["t"])
            if slug in seen:
                slug = f"{gkey}-{slug}"
            seen.add(slug)
            grooms.append((slug, room))
            plan.append((gkey, gname, i, room, slug))
        groups.append((gname, grooms))
    for gkey, gname, i, room, slug in plan:
        sibs = [(s, r["t"]) for gn, gr in groups if gn == gname for s, r in gr if s != slug][:6]
        os.makedirs(os.path.join(OUT, slug), exist_ok=True)
        with open(os.path.join(OUT, slug, "index.html"), "w", encoding="utf-8") as f:
            f.write(room_page(gkey, gname, i, room, slug, prayers, sibs))
        rows.append((slug, gname, room))
    with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
        f.write(index_page(groups))
    share_images(rows)
    print(f"built {len(plan)} room pages + index")
    for gkey, gname, i, room, slug in plan:
        print(f"  /rooms/{slug}/  ->  {APP}#r/{gkey}/{i + 1}  |  {page_title(room)}")


if __name__ == "__main__":
    main()
