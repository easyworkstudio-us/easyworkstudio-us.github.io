#!/usr/bin/env python3
"""Build the Games section from tools/games/data.json (made by collect.py):

  /en/games/, /ru/games/                 catalogue
  /en/games/<slug>/, /ru/games/<slug>/   one page per game
  /sitemap.xml, /robots.txt

The site address goes into canonical, hreflang, Open Graph and the sitemap.  It defaults to the
GitHub Pages address; to move the site to its own domain, rebuild with
  HWS_SITE_URL=https://hardworkstudio.site python3 tools/games/build.py
and add a CNAME file with that domain (only after its DNS points at GitHub Pages).
"""
import datetime, html, json, os, re, shutil

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SITE = os.environ.get("HWS_SITE_URL", "https://easyworkstudio-us.github.io").rstrip("/")
STUDIO = "HardWorkStudio"
EMAIL = "avlaskin176@gmail.com"
PLAY_DEV = "https://play.google.com/store/apps/dev?id=5695455586993795760"
PRIVACY = "https://easyworkstudio-us.github.io/hws-privacy/"
TODAY = datetime.date.today().isoformat()
LANGS = ("en", "ru")
e = lambda s: html.escape(str(s), quote=True)

T = {
    "en": {
        "locale": "en_US", "games": "Games", "home": "Home",
        "cat_title": "Games by HardWorkStudio — mobile and browser games",
        "cat_desc": "All HardWorkStudio games: free mobile games for Android and iOS on Google Play and the App Store, plus one-touch arcade games to play in the browser.",
        "cat_h1": "Our games",
        "cat_lead": "We are HardWorkStudio, a small independent studio. We make free mobile games for Android and iOS and short one-touch arcade games for the web. Every game below has its own page with screenshots, a description and links to the store.",
        "mobile_h": "Mobile games: Google Play and App Store",
        "mobile_p": "Free to play; download from the store on your phone or tablet.",
        "web_h": "Browser games",
        "web_p": "One-touch arcade games for phones and computers. Nothing to install: open the game and play.",
        "gp": "Google Play", "as": "App Store", "web": "Play in browser",
        "get_on": "Get it on", "download_on": "Download on the",
        "screens": "Screenshots", "about": "About the game", "howto": "How to play", "facts": "Game facts",
        "genre": "Genre", "platforms": "Platforms", "price": "Price", "free": "Free",
        "age": "Age rating", "dev": "Developer", "langs": "Languages", "langs_v": "English, Russian",
        "more": "More games", "all": "All games", "aka": "On the App Store as",
        "browser": "Web browser", "privacy": "Privacy policies", "contact": "Contact",
        "studio_line": "Independent game studio",
        "plat": {"android": "Android", "ios": "iOS", "web": "Browser"},
        "phrase": {"android": "free game for Android", "ios": "free game for iPhone and iPad",
                   "both": "free game for Android and iOS", "web": "free online game, play in browser"},
        "shot_alt": "{t} screenshot {i}",
        "icon_alt": "{t} game icon",
    },
    "ru": {
        "locale": "ru_RU", "games": "Игры", "home": "Главная",
        "cat_title": "Игры HardWorkStudio — мобильные и браузерные игры",
        "cat_desc": "Все игры HardWorkStudio: бесплатные мобильные игры для Android и iOS в Google Play и App Store и аркады в одно касание, в которые можно играть онлайн.",
        "cat_h1": "Наши игры",
        "cat_lead": "Мы — HardWorkStudio, небольшая независимая студия. Делаем бесплатные мобильные игры для Android и iOS и короткие аркады в одно касание для браузера. У каждой игры ниже своя страница со скриншотами, описанием и ссылками на магазин.",
        "mobile_h": "Мобильные игры: Google Play и App Store",
        "mobile_p": "Бесплатные; скачайте из магазина на телефон или планшет.",
        "web_h": "Браузерные игры",
        "web_p": "Аркады в одно касание для телефона и компьютера. Ничего не нужно устанавливать: открыли игру и играете.",
        "gp": "Google Play", "as": "App Store", "web": "Играть в браузере",
        "get_on": "Скачать в", "download_on": "Загрузить в",
        "screens": "Скриншоты", "about": "Об игре", "howto": "Как играть", "facts": "Об игре коротко",
        "genre": "Жанр", "platforms": "Платформы", "price": "Цена", "free": "Бесплатно",
        "age": "Возраст", "dev": "Разработчик", "langs": "Языки", "langs_v": "русский, английский",
        "more": "Другие игры", "all": "Все игры", "aka": "В App Store называется",
        "browser": "Браузер", "privacy": "Политики конфиденциальности", "contact": "Связаться",
        "studio_line": "Независимая игровая студия",
        "plat": {"android": "Android", "ios": "iOS", "web": "Браузер"},
        "phrase": {"android": "бесплатная игра на Android", "ios": "бесплатная игра на iPhone и iPad",
                   "both": "бесплатная игра на Android и iOS", "web": "играть онлайн бесплатно в браузере"},
        "shot_alt": "{t}: скриншот {i}",
        "icon_alt": "Иконка игры {t}",
    },
}

CSS = """
:root{--bg:#12121f;--bg2:#1a1a2e;--card:#20203a;--line:#2e2e4d;--fg:#f2f2f7;--mute:#a9a9c4;--acc:#8b7bff;--acc2:#fd79a8;--ok:#2ecc9a;color-scheme:dark}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}
a{color:#b4a9ff}
a:focus-visible,summary:focus-visible{outline:2px solid var(--acc2);outline-offset:2px}
.wrap{max-width:1100px;margin:0 auto;padding:0 20px}
.top{background:var(--bg2);border-bottom:1px solid var(--line)}
.top .wrap{display:flex;align-items:center;gap:20px;min-height:60px;flex-wrap:wrap}
.logo{font-weight:800;font-size:20px;text-decoration:none;background:linear-gradient(45deg,var(--acc),var(--acc2));-webkit-background-clip:text;background-clip:text;color:transparent}
.top nav{display:flex;gap:18px;margin-left:auto;align-items:center}
.top nav a{color:var(--fg);text-decoration:none;font-weight:600}
.top nav a[aria-current]{color:var(--acc2)}
.lang{border:1px solid var(--line);border-radius:8px;padding:3px 10px;font-size:14px}
.crumbs{font-size:14px;color:var(--mute);margin:18px 0 0}
.crumbs ol{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:6px}
.crumbs li+li:before{content:"›";margin-right:6px}
.crumbs a{color:var(--mute)}
h1{font-size:clamp(28px,4.4vw,42px);line-height:1.15;margin:14px 0 10px;letter-spacing:-.01em}
h2{font-size:24px;margin:40px 0 12px}
h3{font-size:18px;margin:24px 0 8px}
.lead{color:var(--mute);max-width:780px;font-size:17px}
.grid{list-style:none;padding:0;margin:18px 0 0;display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:16px}
.card{display:flex;gap:14px;align-items:flex-start;height:100%;padding:14px;background:var(--card);border:1px solid var(--line);border-radius:16px;text-decoration:none;color:inherit;transition:transform .12s,border-color .12s}
.card:hover{transform:translateY(-2px);border-color:var(--acc)}
.card img{width:84px;height:84px;border-radius:18px;flex:none;background:#0c0c18}
.card h3{margin:0 0 4px;font-size:16px;line-height:1.3}
.card p{margin:0 0 8px;color:var(--mute);font-size:14px;line-height:1.4}
.tags{display:flex;flex-wrap:wrap;gap:6px}
.tag{font-size:12px;font-weight:600;padding:2px 8px;border-radius:999px;background:#2b2b4a;color:#d6d2ff}
.hero{display:grid;grid-template-columns:auto 1fr;gap:24px;align-items:center;margin-top:8px}
.hero img{width:144px;height:144px;border-radius:30px;box-shadow:0 10px 30px rgba(0,0,0,.4)}
.hero .short{font-size:18px;color:var(--mute);margin:0 0 16px;max-width:720px}
.aka{font-size:14px;color:var(--mute);margin:-4px 0 12px}
.stores{display:flex;flex-wrap:wrap;gap:10px}
.btn{display:inline-flex;flex-direction:column;justify-content:center;min-height:52px;padding:6px 18px;border-radius:12px;background:#fff;color:#111;text-decoration:none;font-weight:700;font-size:18px;line-height:1.1}
.btn small{font-weight:500;font-size:11px;text-transform:uppercase;letter-spacing:.04em}
.btn.web{background:linear-gradient(45deg,var(--acc),var(--acc2));color:#fff}
.shots{display:flex;gap:12px;overflow-x:auto;scroll-snap-type:x mandatory;padding:4px 0 12px;margin:0;list-style:none}
.shots li{flex:none;scroll-snap-align:start}
.shots img{display:block;width:auto;height:min(480px,70vh);border-radius:14px;background:#0c0c18}
.cols{display:grid;grid-template-columns:minmax(0,1fr) 300px;gap:40px}
.text p{margin:0 0 14px;max-width:760px}
.text ul{margin:0 0 14px;padding-left:22px}
.facts{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:6px 18px;align-self:start;position:sticky;top:16px}
.facts dl{margin:0}
.facts div{padding:10px 0;border-bottom:1px solid var(--line)}
.facts div:last-child{border:0}
.facts dt{font-size:13px;color:var(--mute)}
.facts dd{margin:0;font-weight:600}
footer{margin-top:56px;padding:24px 0 40px;border-top:1px solid var(--line);color:var(--mute);font-size:14px}
footer a{color:var(--mute)}
footer .wrap{display:flex;gap:20px;flex-wrap:wrap}
@media (max-width:760px){.cols{grid-template-columns:1fr}.facts{position:static}.hero{grid-template-columns:1fr}.hero img{width:112px;height:112px;border-radius:24px}.shots img{height:min(420px,62vh)}}
@media (prefers-reduced-motion:reduce){.card{transition:none}.card:hover{transform:none}}
"""


def url(lang, slug=None):
    return f"/{lang}/games/" + (f"{slug}/" if slug else "")


def platforms(g):
    p = []
    if "google_play" in g["stores"]: p.append("android")
    if "app_store" in g["stores"]: p.append("ios")
    if g["kind"] == "web": p.append("web")
    return p


def phrase(g, lang):
    p = platforms(g)
    key = "web" if "web" in p else ("both" if len(p) == 2 else p[0])
    return T[lang]["phrase"][key]


def clip(s, n):
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) <= n:
        return s
    cut = s[:n - 1].rsplit(" ", 1)[0].rstrip(",;:—-")
    return cut + "…"


def page_title(g, lang):
    t = g[lang]["title"]
    full = f"{t} — {phrase(g, lang)} | {STUDIO}"
    return full if len(full) <= 75 else f"{t} — {phrase(g, lang)}"


def page_desc(g, lang):
    short = g[lang]["short"].strip()
    if not short.endswith((".", "!", "?", "…")):
        short += "."
    tail = phrase(g, lang)
    return clip(f"{short} {tail[0].upper() + tail[1:]}.", 160)


def render_text(txt):
    """Store text → paragraphs, lists and subheadings."""
    out, items = [], []
    def flush():
        if items:
            out.append("<ul>" + "".join(f"<li>{e(i)}</li>" for i in items) + "</ul>")
            items.clear()
    for block in re.split(r"\n\s*\n", txt.strip()):
        for line in block.split("\n"):
            s = line.strip()
            if not s:
                continue
            m = re.match(r"^[•\-–—★✓✔▶►·*]\s*(.+)$", s)
            letters = re.sub(r"[^A-Za-zА-Яа-яЁё]", "", s)
            if m:
                items.append(m.group(1))
            elif letters and letters.isupper() and len(s) <= 70 and len(letters) >= 3:
                flush(); out.append(f"<h3>{e(s[0] + s[1:].lower() if len(letters) > 3 else s)}</h3>")
            else:
                flush(); out.append(f"<p>{e(s)}</p>")
        flush()
    return "\n".join(out)


def icon_img(g, lang, size, eager=False):
    b = f"/assets/games/{g['slug']}/icon-"
    attrs = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    return (f'<img src="{b}256.webp" srcset="{b}128.webp 128w, {b}256.webp 256w, {b}512.webp 512w" '
            f'sizes="{size}px" width="{size}" height="{size}" alt="{e(T[lang]["icon_alt"].format(t=g[lang]["title"]))}" {attrs}>')


def store_buttons(g, lang):
    t, b = T[lang], []
    s = g["stores"]
    if "google_play" in s:
        b.append(f'<a class="btn" href="{e(s["google_play"] + "&hl=" + lang)}" rel="noopener"><small>{t["get_on"]}</small>Google Play</a>')
    if "app_store" in s:
        b.append(f'<a class="btn" href="{e(s["app_store"])}" rel="noopener"><small>{t["download_on"]}</small>App Store</a>')
    if "web" in s:
        b.append(f'<a class="btn web" href="{e(s["web"])}">{t["web"]}</a>')
    return '<div class="stores">' + "".join(b) + "</div>"


def ld(obj):
    return ('<script type="application/ld+json">' +
            json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + "</script>")


ORG = {"@type": "Organization", "@id": SITE + "/#org", "name": STUDIO, "url": SITE + "/",
       "email": EMAIL, "sameAs": [PLAY_DEV]}


def head(lang, title, desc, path, alt_path, og_img=None, og_size=None, og_type="website", extra=""):
    t = T[lang]
    other = "ru" if lang == "en" else "en"
    canon = SITE + path
    og_img = og_img or "/assets/games/og-catalog.jpg"
    w, h = og_size or (1200, 630)
    card = "summary_large_image" if w > h * 1.3 else "summary"
    en_path = path if lang == "en" else alt_path
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{canon}">
<link rel="alternate" hreflang="{lang}" href="{canon}">
<link rel="alternate" hreflang="{other}" href="{SITE + alt_path}">
<link rel="alternate" hreflang="x-default" href="{SITE + en_path}">
<meta name="theme-color" content="#1a1a2e">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="{STUDIO}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{canon}">
<meta property="og:locale" content="{t['locale']}">
<meta property="og:locale:alternate" content="{T[other]['locale']}">
<meta property="og:image" content="{SITE + og_img}">
<meta property="og:image:width" content="{w}">
<meta property="og:image:height" content="{h}">
<meta name="twitter:card" content="{card}">
<meta name="twitter:title" content="{e(title)}">
<meta name="twitter:description" content="{e(desc)}">
<meta name="twitter:image" content="{SITE + og_img}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<style>{CSS.strip()}</style>
{extra}
</head>
<body>
<header class="top"><div class="wrap">
<a class="logo" href="/">{STUDIO}</a>
<nav aria-label="{'Main' if lang == 'en' else 'Основное меню'}">
<a href="{url(lang)}"{' aria-current="page"' if path == url(lang) else ''}>{t['games']}</a>
<a class="lang" href="{alt_path}" hreflang="{other}" lang="{other}">{'Русский' if lang == 'en' else 'English'}</a>
</nav>
</div></header>
"""


def foot(lang):
    t = T[lang]
    return f"""<footer><div class="wrap">
<span>© {datetime.date.today().year} {STUDIO} · {t['studio_line']}</span>
<a href="{url(lang)}">{t['all']}</a>
<a href="{PLAY_DEV}" rel="noopener">Google Play</a>
<a href="{PRIVACY}">{t['privacy']}</a>
<a href="mailto:{EMAIL}">{t['contact']}: {EMAIL}</a>
</div></footer>
</body>
</html>
"""


def crumbs(lang, items):
    li = []
    for i, (name, href) in enumerate(items):
        last = i == len(items) - 1
        li.append(f'<li><a href="{href}"' + (' aria-current="page"' if last else "") + f">{e(name)}</a></li>")
    data = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + h} for i, (n, h) in enumerate(items)]}
    return f'<nav class="crumbs" aria-label="{"Breadcrumbs" if lang == "en" else "Навигация"}"><ol>{"".join(li)}</ol></nav>', data


def card(g, lang):
    t = T[lang]
    tags = "".join(f'<span class="tag">{t["plat"][p]}</span>' for p in platforms(g))
    return (f'<li><a class="card" href="{url(lang, g["slug"])}">{icon_img(g, lang, 84)}'
            f'<div><h3>{e(g[lang]["title"])}</h3><p>{e(clip(g[lang]["short"], 110))}</p>'
            f'<div class="tags"><span class="tag">{e(g["genre"][lang])}</span>{tags}</div></div></a></li>')


def game_ld(g, lang):
    t = T[lang]
    page = SITE + url(lang, g["slug"])
    p = platforms(g)
    types = ["VideoGame", "WebApplication"] if g["kind"] == "web" else ["VideoGame", "MobileApplication"]
    other = "ru" if lang == "en" else "en"
    alt = [g[other]["title"]] + ([g["app_store_name"]] if g.get("app_store_name") and g["app_store_name"] != g[lang]["title"] else [])
    store_urls = [g["stores"][k] for k in ("google_play", "app_store", "web") if k in g["stores"]]
    obj = {
        "@context": "https://schema.org", "@type": types, "@id": page + "#game",
        "name": g[lang]["title"], "alternateName": list(dict.fromkeys(a for a in alt if a != g[lang]["title"])),
        "description": g[lang]["short"], "url": page, "inLanguage": lang,
        "image": SITE + f"/assets/games/{g['slug']}/icon-512.webp",
        "screenshot": [SITE + s["src"] + "-720.webp" for s in g["shots"][lang]],
        "genre": g["genre"][lang], "applicationCategory": "GameApplication",
        "operatingSystem": "Any (web browser)" if g["kind"] == "web" else ", ".join(
            {"android": "Android", "ios": "iOS"}[x] for x in p),
        "gamePlatform": [{"android": "Android", "ios": "iOS", "web": "Web browser"}[x] for x in p],
        "playMode": "SinglePlayer", "contentRating": g.get("contentRating", ""),
        "author": {"@id": SITE + "/#org"}, "publisher": {"@id": SITE + "/#org"},
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD",
                   "availability": "https://schema.org/InStock", "url": store_urls[0]},
        "sameAs": store_urls,
    }
    if g["kind"] == "web":
        obj["browserRequirements"] = "Requires HTML5 and JavaScript"
    elif "google_play" in g["stores"]:
        obj["installUrl"] = g["stores"]["google_play"]
    if not obj["alternateName"]:
        del obj["alternateName"]
    return obj


def write(path, content):
    full = os.path.join(ROOT, path.lstrip("/"), "index.html")
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)


def build_game(g, games, lang):
    t = T[lang]
    other = "ru" if lang == "en" else "en"
    title, desc = page_title(g, lang), page_desc(g, lang)
    path, alt = url(lang, g["slug"]), url(other, g["slug"])
    cr_html, cr_ld = crumbs(lang, [(t["home"], "/"), (t["games"], url(lang)), (g[lang]["title"], path)])
    extra = ld(dict(ORG, **{"@context": "https://schema.org"})) + "\n" + ld(game_ld(g, lang)) + "\n" + ld(cr_ld)
    shots = []
    for i, s in enumerate(g["shots"][lang], 1):
        lazy = 'fetchpriority="low"' if i <= 2 else 'loading="lazy" decoding="async"'
        hh = round(s["h"] * 360 / s["w"])
        shots.append(f'<li><img src="{s["src"]}-360.webp" srcset="{s["src"]}-360.webp 360w, {s["src"]}-720.webp 720w" '
                     f'sizes="(max-width:760px) 62vw, 270px" width="360" height="{hh}" {lazy} '
                     f'alt="{e(t["shot_alt"].format(t=g[lang]["title"], i=i))}"></li>')
    aka = ""
    if g.get("app_store_name") and g["app_store_name"] != g["en"]["title"]:
        aka = f'<p class="aka">{t["aka"]} «{e(g["app_store_name"])}»</p>' if lang == "ru" else \
              f'<p class="aka">{t["aka"]} “{e(g["app_store_name"])}”</p>'
    howto = ""
    if g[lang].get("howto"):
        howto = f'<h2 id="how-to-play">{t["howto"]}</h2>\n<div class="text">{render_text(g[lang]["howto"])}</div>'
    p = platforms(g)
    plat = ", ".join(t["plat"][x] if x != "web" else t["browser"] for x in p)
    facts = [(t["genre"], g["genre"][lang]), (t["platforms"], plat), (t["price"], t["free"]),
             (t["age"], g.get("contentRating", "")), (t["dev"], STUDIO)]
    if g["kind"] == "web":
        facts.append((t["langs"], t["langs_v"]))
    facts_html = "".join(f"<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>" for k, v in facts if v)
    same = [x for x in games if x["kind"] == g["kind"] and x["slug"] != g["slug"]]
    i0 = games.index(g)
    related = (same[i0 % len(same):] + same)[:4] if same else []
    body = f"""<main class="wrap">
{cr_html}
<article>
<div class="hero">
{icon_img(g, lang, 144, eager=True)}
<div>
<h1>{e(g[lang]["title"])}</h1>
{aka}<p class="short">{e(g[lang]["short"])}</p>
{store_buttons(g, lang)}
</div>
</div>
<section aria-labelledby="shots-h"><h2 id="shots-h">{t["screens"]}</h2>
<ul class="shots">{"".join(shots)}</ul></section>
<div class="cols">
<section aria-labelledby="about-h"><h2 id="about-h">{t["about"]}</h2>
<div class="text">{render_text(g[lang]["full"])}</div>
{howto}
</section>
<aside class="facts" aria-labelledby="facts-h"><h2 id="facts-h" style="font-size:18px;margin:14px 0 4px">{t["facts"]}</h2><dl>{facts_html}</dl></aside>
</div>
</article>
<section aria-labelledby="more-h"><h2 id="more-h">{t["more"]}</h2>
<ul class="grid">{"".join(card(x, lang) for x in related)}</ul>
<p><a href="{url(lang)}">{t["all"]} →</a></p></section>
</main>
"""
    og_type = "website"
    write(path, head(lang, title, desc, path, alt, g["og"][lang], g["og_size"][lang], og_type, extra) + body + foot(lang))


def build_catalog(games, lang):
    t = T[lang]
    other = "ru" if lang == "en" else "en"
    path, alt = url(lang), url(other)
    cr_html, cr_ld = crumbs(lang, [(t["home"], "/"), (t["games"], path)])
    mobile = [g for g in games if g["kind"] == "mobile"]
    web = [g for g in games if g["kind"] == "web"]
    items = {"@context": "https://schema.org", "@type": "CollectionPage", "name": t["cat_title"],
             "description": t["cat_desc"], "url": SITE + path, "inLanguage": lang,
             "publisher": {"@id": SITE + "/#org"},
             "mainEntity": {"@type": "ItemList", "numberOfItems": len(games), "itemListElement": [
                 {"@type": "ListItem", "position": i + 1, "url": SITE + url(lang, g["slug"]), "name": g[lang]["title"]}
                 for i, g in enumerate(games)]}}
    extra = ld(dict(ORG, **{"@context": "https://schema.org"})) + "\n" + ld(items) + "\n" + ld(cr_ld)
    body = f"""<main class="wrap">
{cr_html}
<h1>{t["cat_h1"]}</h1>
<p class="lead">{t["cat_lead"]}</p>
<section aria-labelledby="mobile-h"><h2 id="mobile-h">{t["mobile_h"]}</h2><p class="lead">{t["mobile_p"]}</p>
<ul class="grid">{"".join(card(g, lang) for g in mobile)}</ul></section>
<section aria-labelledby="web-h"><h2 id="web-h">{t["web_h"]}</h2><p class="lead">{t["web_p"]}</p>
<ul class="grid">{"".join(card(g, lang) for g in web)}</ul></section>
</main>
"""
    write(path, head(lang, t["cat_title"], t["cat_desc"], path, alt, extra=extra) + body + foot(lang))


def sitemap(games):
    def entry(paths):
        out = []
        for lang, p in paths.items():
            alts = "".join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{SITE + q}"/>' for l, q in paths.items())
            alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{SITE + paths["en"]}"/>'
            out.append(f"<url><loc>{SITE + p}</loc><lastmod>{TODAY}</lastmod>{alts}</url>")
        return out
    urls = [f"<url><loc>{SITE}/</loc><lastmod>{TODAY}</lastmod></url>"]
    urls += entry({l: url(l) for l in LANGS})
    for g in games:
        urls += entry({l: url(l, g["slug"]) for l in LANGS})
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
           'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(urls) + "\n</urlset>\n")
    open(os.path.join(ROOT, "sitemap.xml"), "w", encoding="utf-8").write(xml)
    open(os.path.join(ROOT, "robots.txt"), "w", encoding="utf-8").write(
        f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")
    return len(urls)


def main():
    games = json.load(open(os.path.join(os.path.dirname(__file__), "data.json"), encoding="utf-8"))["games"]
    for lang in LANGS:
        shutil.rmtree(os.path.join(ROOT, lang, "games"), ignore_errors=True)
        build_catalog(games, lang)
        for g in games:
            build_game(g, games, lang)
    n = sitemap(games)
    print(f"{len(games)} games × {len(LANGS)} languages, {n} URLs in sitemap, site {SITE}")


if __name__ == "__main__":
    main()
