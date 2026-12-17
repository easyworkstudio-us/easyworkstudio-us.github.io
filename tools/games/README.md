# Раздел «Игры» / Games

Статические страницы: каталог `/en/games/`, `/ru/games/` и по странице на игру
`/<lang>/games/<slug>/`, плюс `sitemap.xml` и `robots.txt` в корне сайта.

## Обновить

    python3 tools/games/collect.py   # тянет живые карточки Google Play / App Store и тексты из ~/gameyoutube, картинки → assets/games (webp)
    python3 tools/games/build.py     # собирает HTML, sitemap.xml, robots.txt из data.json

`collect.py` берёт в раздел только игры с публичной страницей (стор отвечает 200
или есть веб-сборка на `easyworkstudio-us.github.io/games/<slug>/`). Новая игра —
строка в `MOBILE` или `WEB` в начале `collect.py`.
Нужны `cwebp`/`webpinfo` (brew install webp) и `sips` (macOS).

`assets/games/og-catalog.jpg` (коллаж иконок для каталога) собран отдельно через Pillow
и `collect.py` его не пересоздаёт.

## Домен

Адрес сайта по умолчанию — `https://easyworkstudio-us.github.io` (он же указан как
сайт разработчика в Google Play). Переезд на hardworkstudio.site:

1. DNS домена направить на GitHub Pages (A-записи 185.199.108–111.153, `www` → CNAME `easyworkstudio-us.github.io`);
2. `HWS_SITE_URL=https://hardworkstudio.site python3 tools/games/build.py`;
3. файл `CNAME` с `hardworkstudio.site` в корне репо, поправить canonical/og в корневом `index.html`.

До шага 1 CNAME не добавлять: GitHub начнёт редиректить на домен, который не открывается,
и сломает app-ads.txt и политики.
