#!/usr/bin/env python3
"""Collect the data for the Games section into tools/games/data.json and its images into assets/games/.

Sources:
  * mobile games: the live Google Play / App Store pages (title, description, icon, screenshots,
    feature graphic) in English and Russian; iOS-only games take their texts from the project's
    docs/store/aso/listing.json;
  * browser games: ~/gameyoutube (tools/yandex/store-texts.json, games/<slug>/store, screenshots).

Only games with a public page are collected: a store page that answers 200, or a hosted web build.
Run:  python3 tools/games/collect.py       (needs network and cwebp; then run build.py)
"""
import html, json, os, re, shutil, subprocess, sys, tempfile, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HOME = os.path.expanduser("~")
GY = os.path.join(HOME, "gameyoutube")
ASSETS = os.path.join(ROOT, "assets", "games")
UA = {"User-Agent": "Mozilla/5.0 (Macintosh) AppleWebKit/537.36 Chrome/120 Safari/537.36"}
PLAY_URL = "https://play.google.com/store/apps/details?id={}"
IOS_URL = "https://apps.apple.com/app/id{}"
WEB_URL = "https://easyworkstudio-us.github.io/games/{}/"

# slug: package on Play (None = not on Play), App Store id (None = not on the App Store),
# local project folder (texts for iOS-only games), year of first release.
MOBILE = {
    "light-the-isles": ("com.HardWorkStudio.LogicIsles", "6830809965", "logicisles"),
    "orb-busters": ("com.HardWorkStudio.OrbKeep", "6830810426", "orbkeep"),
    "silly-fish": ("com.HardWorkStudio.SillyPond", None, "sillypond"),
    "merge-sprouts": ("com.HardWorkStudio.SillySprouts", None, "gamenovember"),
    "heist-puzzle": ("com.HardWorkStudio.CleanHeist", None, "cleanheist"),
    "cling-on": ("com.HardWorkStudio.DontLetGo", None, "dontletgo"),
    "tinker-karts": ("com.HardWorkStudio.TinkerKarts", None, "tinkerkarts"),
    "snoofle": ("com.HardWorkStudio.DailySleuth", None, "dailysleuth"),
    "beat-pals": ("com.HardWorkStudio.BeatPals", None, "beatpals"),
    "peel-and-place": ("com.HardWorkStudio.PeelPlace", None, "peelplace"),
    "mahjong-dragon": ("com.HardWorkStudio.MahjongDragonQuest", None, "tilesmatch"),
    "hundred-swipes": (None, "6830811243", "hundredswipes"),
    "five-second-frenzy": (None, "6830811232", "fivesecond"),
}
WEB = ["trampoline-draw", "pendulum", "wire-cutter", "black-hole", "spin-the-shield", "time-freeze",
       "mirror-parry", "orbit-escape", "stop-and-go", "gravity-flip", "parcel-sort"]
PLAY_GENRE = {"GAME_PUZZLE": ("Puzzle", "Головоломка"), "GAME_STRATEGY": ("Strategy", "Стратегия"),
              "GAME_CASUAL": ("Casual", "Казуальная"), "GAME_ARCADE": ("Arcade", "Аркада"),
              "GAME_RACING": ("Racing", "Гонки"), "GAME_ADVENTURE": ("Adventure", "Приключения"),
              "GAME_MUSIC": ("Music", "Музыка"), "GAME_SIMULATION": ("Simulation", "Симулятор"),
              "GAME_TRIVIA": ("Trivia", "Викторина")}
IOS_GENRE = {"hundred-swipes": ("Simulation", "Симулятор"), "five-second-frenzy": ("Arcade", "Аркада")}


def get(url, binary=False):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=40) as r:
            b = r.read()
            return r.status, (b if binary else b.decode("utf-8", "replace"))
    except urllib.error.HTTPError as e:
        return e.code, b"" if binary else ""


def ld_blocks(page):
    out = []
    for m in re.finditer(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', page, re.S):
        try:
            out.append(json.loads(m.group(1)))
        except ValueError:
            pass
    return out


def meta(page, prop):
    m = re.search(r'<meta[^>]+(?:property|name)="%s"[^>]+content="([^"]*)"' % re.escape(prop), page)
    return html.unescape(m.group(1)) if m else ""


def webp(src_bytes_or_path, dest, width, quality=80):
    """Write dest (.webp) at the given width from a file path or raw bytes."""
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = None
    src = src_bytes_or_path
    if isinstance(src, (bytes, bytearray)):
        fd, tmp = tempfile.mkstemp()
        os.write(fd, src); os.close(fd)
        src = tmp
    try:
        subprocess.run(["cwebp", "-quiet", "-q", str(quality), "-resize", str(width), "0", src, "-o", dest],
                       check=True)
    finally:
        if tmp:
            os.unlink(tmp)


def jpeg(src_path_or_bytes, dest, width):
    """OG images stay JPEG: every crawler and messenger reads it."""
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    src = src_path_or_bytes
    tmp = None
    if isinstance(src, (bytes, bytearray)):
        fd, tmp = tempfile.mkstemp(suffix=".img")
        os.write(fd, src); os.close(fd)
        src = tmp
    try:
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", "82", "--resampleWidth",
                        str(width), src, "--out", dest], check=True, capture_output=True)
    finally:
        if tmp:
            os.unlink(tmp)


def size_of(path):
    out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", path], capture_output=True,
                         text=True).stdout
    w = int(re.search(r"pixelWidth: (\d+)", out).group(1)); h = int(re.search(r"pixelHeight: (\d+)", out).group(1))
    return w, h


def webp_size(path):
    out = subprocess.run(["webpinfo", path], capture_output=True, text=True).stdout
    m = re.search(r"Width: (\d+)\s+Height: (\d+)", out)
    return (int(m.group(1)), int(m.group(2))) if m else (0, 0)


def save_shots(slug, lang, sources, max_n=6):
    """sources: list of bytes or paths.  Writes shot-<lang>-<i>-{360,720}.webp; returns metadata."""
    shots = []
    for i, src in enumerate(sources[:max_n], 1):
        base = os.path.join(ASSETS, slug, f"shot-{lang}-{i}")
        webp(src, base + "-360.webp", 360, 78)
        webp(src, base + "-720.webp", 720, 78)
        w, h = webp_size(base + "-720.webp")
        shots.append({"src": f"/assets/games/{slug}/shot-{lang}-{i}", "w": w, "h": h})
    return shots


def save_icon(slug, src):
    for w in (128, 256, 512):
        webp(src, os.path.join(ASSETS, slug, f"icon-{w}.webp"), w, 85)
    jpeg(src, os.path.join(ASSETS, slug, "icon-512.jpg"), 512)


def play_lh(url, suffix):
    return re.sub(r"=[^/]*$", "", url) + suffix


def collect_mobile(slug):
    pkg, ios_id, proj = MOBILE[slug]
    g = {"slug": slug, "kind": "mobile", "stores": {}, "en": {}, "ru": {}}
    shots = {}
    if pkg:
        for lang, gl in (("en", "US"), ("ru", "RU")):
            code, page = get(PLAY_URL.format(pkg) + f"&hl={lang}&gl={gl}")
            if code != 200:
                raise SystemExit(f"{slug}: Play page {code}")
            app = next(x for x in ld_blocks(page) if x.get("@type") == "SoftwareApplication")
            m = re.search(r'data-g-id="description"[^>]*>(.*?)</div>', page, re.S)
            desc = re.sub(r"<br\s*/?>", "\n", m.group(1)) if m else ""
            desc = html.unescape(re.sub(r"<[^>]+>", "", desc)).strip()
            g[lang] = {"title": app["name"], "short": app.get("description", ""), "full": desc}
            g["category"] = app.get("applicationCategory", "")
            g["contentRating"] = app.get("contentRating", "")
            g["icon_url"] = app["image"]
            urls = re.findall(r'<img[^>]+src="(https://play-lh\.googleusercontent\.com/[^"]+)"[^>]*alt="(?:Screenshot|Скриншот)[^"]*"',
                              page, re.I)
            urls = list(dict.fromkeys(re.sub(r"=[^/]*$", "", u) for u in urls))
            shots[lang] = urls
            if lang == "en":
                g["feature_url"] = meta(page, "og:image")
        g["stores"]["google_play"] = PLAY_URL.format(pkg)
        genre = PLAY_GENRE.get(g["category"], ("Casual", "Казуальная"))
    if ios_id:
        code, page = get(f"https://apps.apple.com/us/app/id{ios_id}")
        if code == 200:
            app = next(x for x in ld_blocks(page) if x.get("@type") == "SoftwareApplication")
            g["stores"]["app_store"] = IOS_URL.format(ios_id)
            g["app_store_name"] = app["name"]
            if not pkg:
                listing = json.load(open(os.path.join(HOME, proj, "docs/store/aso/listing.json"), encoding="utf-8"))
                for lang, key in (("en", "en-US"), ("ru", "ru-RU")):
                    L = listing[key]
                    g[lang] = {"title": L["title"], "short": L["short"], "full": L["full"]}
                g["icon_url"] = app["image"]
                found = re.findall(r"(https://is\d-ssl\.mzstatic\.com/image/thumb/PurpleSource[^ \"]+?/[^/ \"]+\.(?:png|jpg))/\d+x\d+bb\.\w+", page)
                found = [u for u in dict.fromkeys(found) if not re.search(r"Placeholder|AppIcon", u)]
                shots["en"] = shots["ru"] = found
                genre = IOS_GENRE[slug]
                g["contentRating"] = "4+"
        else:
            print(f"  ! {slug}: App Store {code}, link skipped")
    g["genre"] = {"en": genre[0], "ru": genre[1]}
    # images
    d = os.path.join(ASSETS, slug)
    shutil.rmtree(d, ignore_errors=True)
    if "play-lh" in g["icon_url"]:
        icon = get(play_lh(g["icon_url"], "=s512"), True)[1]
    else:
        icon = get(re.sub(r"/[^/]+$", "/512x512bb.png", g["icon_url"]), True)[1]
    save_icon(slug, icon)

    def fetch_shot(u):
        if "play-lh" in u:
            return get(u + "=w720", True)[1]
        return get(u + "/720x0w.png", True)[1]
    g["shots"] = {}
    cache = {}
    for lang in ("en", "ru"):
        srcs = []
        for u in shots.get(lang, [])[:6]:
            if u not in cache:
                cache[u] = fetch_shot(u)
            srcs.append(cache[u])
        g["shots"][lang] = save_shots(slug, lang, srcs)
    if g.get("feature_url"):
        jpeg(get(play_lh(g["feature_url"], "=w1200"), True)[1], os.path.join(d, "og.jpg"), 1200)
        g["og"] = {"en": f"/assets/games/{slug}/og.jpg", "ru": f"/assets/games/{slug}/og.jpg"}
    else:
        g["og"] = {"en": f"/assets/games/{slug}/icon-512.jpg", "ru": f"/assets/games/{slug}/icon-512.jpg"}
    for lang in ("en", "ru"):
        p = os.path.join(ROOT, g["og"][lang].lstrip("/"))
        g.setdefault("og_size", {})[lang] = size_of(p)
    del g["icon_url"]
    g.pop("feature_url", None)
    return g


def collect_web(slug, texts):
    t = texts[slug]
    g = {"slug": slug, "kind": "web", "stores": {}, "genre": {"en": "Arcade", "ru": "Аркада"},
         "contentRating": t.get("age", "0+")}
    code, _ = get(WEB_URL.format(slug))
    if code == 200:
        g["stores"]["web"] = WEB_URL.format(slug)
    for lang in ("en", "ru"):
        L = t[lang]
        g[lang] = {"title": L["title"], "short": L["short"], "full": L["about"], "howto": L["howto"],
                   "keywords": L.get("keywords", "")}
    d = os.path.join(ASSETS, slug)
    shutil.rmtree(d, ignore_errors=True)
    store = os.path.join(GY, "games", slug, "store")
    save_icon(slug, os.path.join(store, "cover-1x1.png"))
    g["shots"] = {}
    for lang in ("en", "ru"):
        srcs = [os.path.join(GY, "games", slug, "screenshots", f"{lang}-store-{i}.jpg") for i in range(1, 7)]
        g["shots"][lang] = save_shots(slug, lang, [s for s in srcs if os.path.exists(s)])
    g["og"], g["og_size"] = {}, {}
    for lang, f in (("en", "cover-16x9.png"), ("ru", "cover-16x9.ru.png")):
        src = os.path.join(store, f)
        if not os.path.exists(src):
            src = os.path.join(store, "cover-16x9.png")
        out = os.path.join(d, f"og-{lang}.jpg")
        jpeg(src, out, 1200)
        g["og"][lang] = f"/assets/games/{slug}/og-{lang}.jpg"
        g["og_size"][lang] = size_of(out)
    return g


def main():
    texts = json.load(open(os.path.join(GY, "tools/yandex/store-texts.json"), encoding="utf-8"))
    with ThreadPoolExecutor(4) as ex:
        mobile = list(ex.map(collect_mobile, MOBILE))
        web = list(ex.map(lambda s: collect_web(s, texts), WEB))
    games = mobile + web
    for g in games:
        print(f"{g['slug']:22} {g['kind']:6} {','.join(g['stores']) or '-':28} shots en/ru "
              f"{len(g['shots']['en'])}/{len(g['shots']['ru'])}")
    json.dump({"games": games}, open(os.path.join(os.path.dirname(__file__), "data.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
