"""テンプレートとデータから、公開用の HTML を docs/ に作る。

    python3 scripts/build.py

docs/ は毎回作り直す(手で直さない)。読むもの:
    data/site.json   サイト全体の設定(App Store のプロバイダID、問い合わせ先など)
    data/apps.json   アプリの一覧
    i18n/ja.json     画面の文言
    templates/       Jinja2 のテンプレート
    assets/          CSS と画像(そのまま docs/assets にコピーする)
"""
from __future__ import annotations

import datetime
import hashlib
import json
import shutil
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs"
LANG = "ja"  # 英語版を足すときは en を足し、出力先を docs/en/ にする
SCREENSHOT_DISPLAY_WIDTH = 300
THUMB_WIDTH = 240
PLACEHOLDER_EMAIL = "CONTACT_EMAIL_PLACEHOLDER"
REQUIRED_APP_KEYS = ["slug", "group", "app_store_id", "name", "short_name", "tagline",
                     "description", "features", "screenshots", "privacy_policy_url", "faq"]


def load_json(path: Path):
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def fail(message: str) -> None:
    print(f"エラー: {message}", file=sys.stderr)
    sys.exit(1)


def prepare_apps(site: dict) -> list[dict]:
    apps = load_json(ROOT / "data" / "apps.json")["apps"]
    seen = set()
    store = site["app_store"]
    for app in apps:
        missing = [k for k in REQUIRED_APP_KEYS if k not in app]
        if missing:
            fail(f"{app.get('slug', '?')}: apps.json に {', '.join(missing)} がありません")
        if app["slug"] in seen:
            fail(f"slug が重複しています: {app['slug']}")
        seen.add(app["slug"])
        if app["group"] not in site["groups"]:
            fail(f"{app['slug']}: group は {site['groups']} のどれかにします")
        image_dir = ROOT / "assets" / "images" / "apps" / app["slug"]
        for name in ["icon.png", "og.png", *app["screenshots"]]:
            if not (image_dir / name).exists():
                fail(f"{app['slug']}: 画像 {image_dir / name} がありません(scripts/prepare_images.py で作ります)")
        with Image.open(image_dir / app["screenshots"][0]) as first:
            app["screenshot_height"] = round(first.height * SCREENSHOT_DISPLAY_WIDTH / first.width)
        app.setdefault("accent", "#1d63ed")  # アイコンの色。トップの紹介ブロックの色に使う
        app["store_url"] = store["url_format"].format(
            app_id=app["app_store_id"], provider_token=store["provider_token"], campaign=store["campaign"])
    return apps


def find_badges() -> dict | None:
    """Apple の公式バッジ(黒・白)が置いてあれば使う。無ければ文字のボタンにする"""
    badge_dir = ROOT / "assets" / "images" / "badges"
    svgs = sorted(p.name for p in badge_dir.glob("*.svg"))
    black = next((n for n in svgs if "black" in n.lower()), None)
    white = next((n for n in svgs if "white" in n.lower()), None)
    if black and white:
        return {"black": black, "white": white}
    print("注意: App Store のバッジ(黒・白の SVG)が assets/images/badges/ に無いので、文字のボタンで出します")
    return None


def make_site_og_image(apps: list[dict], path: Path) -> None:
    """トップページのカード画像(1200×630)。アプリのアイコンを並べるだけで、文字は入れない"""
    width, height, size, gap = 1200, 630, 200, 40
    canvas = Image.new("RGB", (width, height), (245, 245, 247))
    icons = apps[:8]
    columns = 4
    rows = (len(icons) + columns - 1) // columns
    top = (height - (rows * size + (rows - 1) * gap)) // 2
    for index, app in enumerate(icons):
        row, column = divmod(index, columns)
        in_row = min(columns, len(icons) - row * columns)
        left = (width - (in_row * size + (in_row - 1) * gap)) // 2
        with Image.open(ROOT / "assets" / "images" / "apps" / app["slug"] / "og.png") as icon:
            icon = icon.convert("RGB").resize((size, size), Image.LANCZOS)
            mask = Image.new("L", (size, size), 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius=int(size * 0.2237), fill=255)
            canvas.paste(icon, (left + column * (size + gap), top + row * (size + gap)), mask)
    path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(path, optimize=True)


def make_thumbnails(apps: list[dict]) -> None:
    """トップの流れる帯に使う小さなスクショ(幅240px)。元の画像から docs/ にだけ作る"""
    for app in apps:
        app["thumbnails"] = []
        for index, name in enumerate(app["screenshots"], start=1):
            thumb = f"thumb-{index}.webp"
            with Image.open(ROOT / "assets" / "images" / "apps" / app["slug"] / name) as image:
                height = round(image.height * THUMB_WIDTH / image.width)
                image.convert("RGB").resize((THUMB_WIDTH, height), Image.LANCZOS).save(
                    OUT / "assets" / "images" / "apps" / app["slug"] / thumb, quality=72, method=6)
            app["thumbnails"].append(thumb)


def main() -> None:
    site = load_json(ROOT / "data" / "site.json")
    t = load_json(ROOT / "i18n" / f"{LANG}.json")
    apps = prepare_apps(site)
    badges = find_badges()
    if site["contact_email"] == PLACEHOLDER_EMAIL:
        print("注意: data/site.json の contact_email がまだ仮の値なので、サポートページの問い合わせ先は出しません")
        site["contact_email"] = None

    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / "assets", OUT / "assets")
    (OUT / ".nojekyll").write_text("")
    # app-ads.txt など、サイトの一番上にそのまま置くファイル(AdMob が読みに来る)
    for name in site["passthrough_files"]:
        source = ROOT / name
        if not source.exists():
            fail(f"{name} がリポジトリの一番上にありません")
        shutil.copy2(source, OUT / name)
    make_site_og_image(apps, OUT / "assets" / "images" / "site" / "og.png")
    make_thumbnails(apps)

    css_version = hashlib.sha256((ROOT / "assets" / "css" / "style.css").read_bytes()).hexdigest()[:8]
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=True,
                      undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)
    base_url = site["base_url"].rstrip("/")
    common = {"site": site, "t": t, "badges": badges, "css_version": css_version,
              "year": datetime.date.today().year}

    def render(template: str, out_path: Path, **context) -> None:
        html = env.get_template(template).render(**common, **context)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(html, encoding="utf-8")

    groups = [{"id": g, "apps": [a for a in apps if a["group"] == g]} for g in site["groups"]]
    render("index.html", OUT / "index.html",
           page_title=t["site_title"], page_description=t["site_description"],
           canonical_url=f"{base_url}/", og_image=f"{base_url}/assets/images/site/og.png",
           twitter_card="summary_large_image", groups=groups, apps=apps,
           hero_apps=[next(a for a in apps if a["slug"] == s) for s in site.get("hero_apps", [])[:3]])

    for app in apps:
        others = [a for a in apps if a["slug"] != app["slug"] and a["group"] == app["group"]]
        others += [a for a in apps if a["group"] != app["group"]]
        render("app.html", OUT / "apps" / app["slug"] / "index.html",
               page_title=f"{app['name']} | {site['brand']}", page_description=app["description"],
               canonical_url=f"{base_url}/apps/{app['slug']}/",
               og_image=f"{base_url}/assets/images/apps/{app['slug']}/og.png",
               og_type="article", app=app, others=others[:4])

    render("support.html", OUT / "support" / "index.html",
           page_title=f"{t['support_title']} | {site['brand']}", page_description=t["support_description"],
           canonical_url=f"{base_url}/support/", og_image=f"{base_url}/assets/images/site/og.png",
           twitter_card="summary_large_image", apps=apps)

    urls = [f"{base_url}/", f"{base_url}/support/"] + [f"{base_url}/apps/{a['slug']}/" for a in apps]
    sitemap = ['<?xml version="1.0" encoding="UTF-8"?>',
               '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sitemap += [f"  <url><loc>{u}</loc></url>" for u in urls]
    sitemap.append("</urlset>")
    (OUT / "sitemap.xml").write_text("\n".join(sitemap) + "\n", encoding="utf-8")

    pages = len(apps) + 2
    size_kb = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file()) // 1024
    print(f"docs/ に {pages} ページを作りました({size_kb} KB)")


if __name__ == "__main__":
    main()
