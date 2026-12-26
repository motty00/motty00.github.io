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
import re
import shutil
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from PIL import Image, ImageDraw, ImageFilter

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
        app.setdefault("accent", "#1d63ed")
        app.setdefault("price_label", "無料")  # アイコンの色。トップの紹介ブロックの色に使う
        app["hero_shot"] = {"src": f"/assets/images/apps/{app['slug']}/{app['screenshots'][0]}",
                            "height": app["screenshot_height"]}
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


CARD_MAX_ICONS = 12  # カード画像に並べるアイコンの上限(4列×3段)


def rounded_mask(size: tuple[int, int], radius: int) -> Image.Image:
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), radius=radius, fill=255)
    return mask


def paste_with_shadow(canvas: Image.Image, image: Image.Image, center_x: int, top: int,
                      angle: float = 0, shadow_alpha: int = 120) -> None:
    """影を付けて貼る(中心の x と上端の y で位置を決める)"""
    if angle:
        image = image.rotate(angle, resample=Image.BICUBIC, expand=True)
    x = center_x - image.width // 2
    shadow = Image.new("RGBA", image.size, (0, 0, 0, 255))
    shadow.putalpha(image.getchannel("A").point(lambda v: shadow_alpha if v else 0))
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    layer.paste(shadow, (x, top + 40), shadow)
    canvas.alpha_composite(layer.filter(ImageFilter.GaussianBlur(50)))
    canvas.alpha_composite(image, (x, top))


def device_image(screenshot: Path, width: int) -> Image.Image:
    """スクショを iPhone の枠に入れた画像"""
    with Image.open(screenshot) as shot:
        height = round(shot.height * width / shot.width)
        shot = shot.convert("RGB").resize((width, height), Image.LANCZOS)
    pad = 14
    device = Image.new("RGBA", (width + pad * 2, height + pad * 2), (0, 0, 0, 0))
    ImageDraw.Draw(device).rounded_rectangle((0, 0, device.width - 1, device.height - 1), radius=78,
                                             fill=(24, 24, 30, 255), outline=(70, 70, 82, 255), width=3)
    device.paste(shot, (pad, pad), rounded_mask((width, height), 64))
    return device


def make_site_og_image(site: dict, apps: list[dict], mark: Image.Image, path: Path) -> None:
    """トップとサポートのカード画像(1200×630)。暗い背景に光のグラデーション、
    左にロゴとアプリのアイコン(最大12本)、右に iPhone の画面3台。文字は入れない。2倍で描いて縮める"""
    scale = 2
    canvas = Image.new("RGBA", (1200 * scale, 630 * scale), (12, 12, 17, 255))
    glow = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(glow)
    for x, y, r, color, alpha in [(420, 380, 520, GRADIENT[0], 150), (1250, 180, 480, (0x8A, 0x4F, 0xD0), 150),
                                  (2100, 760, 560, GRADIENT[2], 150), (700, 1250, 420, GRADIENT[1], 110)]:
        draw.ellipse((x - r, y - r, x + r, y + r), fill=color + (alpha,))
    canvas.alpha_composite(glow.filter(ImageFilter.GaussianBlur(230)))

    # 左上: サイトのマーク
    mark = mark.convert("RGBA").resize((220, 220), Image.LANCZOS)
    mark.putalpha(rounded_mask(mark.size, 50))
    paste_with_shadow(canvas, mark, 170 + 110, 230)

    # 左下: アプリのアイコン。site.json の card_apps で選べる(無ければ一覧の先頭から)
    by_slug = {a["slug"]: a for a in apps}
    chosen = [by_slug[s] for s in site.get("card_apps", []) if s in by_slug] or apps
    size, gap, left, top = 124, 30, 170, 560
    for index, app in enumerate(chosen[:CARD_MAX_ICONS]):
        row, column = divmod(index, 4)
        with Image.open(ROOT / "assets" / "images" / "apps" / app["slug"] / "og.png") as icon:
            icon = icon.convert("RGBA").resize((size, size), Image.LANCZOS)
        icon.putalpha(rounded_mask((size, size), int(size * 0.2237)))
        paste_with_shadow(canvas, icon, left + column * (size + gap) + size // 2, top + row * (size + gap), shadow_alpha=90)

    # 右: サイトの冒頭と同じ3本の画面を扇形に
    hero = [by_slug[s] for s in site.get("hero_apps", []) if s in by_slug][:3] or apps[:3]
    shots = [ROOT / "assets" / "images" / "apps" / a["slug"] / a["screenshots"][0] for a in hero]
    center = 1640
    if len(shots) > 1:
        paste_with_shadow(canvas, device_image(shots[1], 400), center - 330, 300, angle=9, shadow_alpha=160)
    if len(shots) > 2:
        paste_with_shadow(canvas, device_image(shots[2], 400), center + 330, 300, angle=-9, shadow_alpha=160)
    paste_with_shadow(canvas, device_image(shots[0], 420), center, 150, shadow_alpha=180)

    path.parent.mkdir(parents=True, exist_ok=True)
    canvas.convert("RGB").resize((1200, 630), Image.LANCZOS).save(path, optimize=True)


GRADIENT = [(0x23, 0x70, 0xD9), (0x6B, 0x3A, 0xA0), (0xF2, 0x7A, 0x4F)]  # 青 → 紫 → オレンジ
FAVICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
<stop offset="0" stop-color="#2370d9"/><stop offset=".5" stop-color="#6b3aa0"/><stop offset="1" stop-color="#f27a4f"/>
</linearGradient></defs>
<rect width="64" height="64" rx="14" fill="url(#g)"/>
<path d="M15 46V29a8.5 8.5 0 0 1 17 0v17M32 29a8.5 8.5 0 0 1 17 0v17" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>
</svg>
"""


def gradient_color(t: float) -> tuple[int, int, int]:
    if t <= 0.5:
        a, b, u = GRADIENT[0], GRADIENT[1], t / 0.5
    else:
        a, b, u = GRADIENT[1], GRADIENT[2], (t - 0.5) / 0.5
    return tuple(round(a[i] + (b[i] - a[i]) * u) for i in range(3))


def make_favicons(out_dir: Path) -> Image.Image:
    """サイトのアイコン(タブ・ホーム画面)。favicon.svg と同じ形を PNG でも作る。文字は使わない"""
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "favicon.svg").write_text(FAVICON_SVG, encoding="utf-8")
    scale = 8  # 64 → 512px
    size = 64 * scale
    image = Image.new("RGB", (size, size))
    pixels = image.load()
    for y in range(size):
        for x in range(size):
            pixels[x, y] = gradient_color((x + y) / (2 * (size - 1)))
    draw = ImageDraw.Draw(image)
    width, radius, top, bottom = 7 * scale, 8.5 * scale, 29 * scale, 46 * scale
    white = (255, 255, 255)
    for center_x in (23.5 * scale, 40.5 * scale):  # 2つのアーチ(m の上側)
        outer = radius + width / 2
        draw.arc((center_x - outer, top - outer, center_x + outer, top + outer), 180, 360, fill=white, width=int(width))
    for stem_x in (15 * scale, 32 * scale, 49 * scale):  # 3本の縦線
        draw.rectangle((stem_x - width / 2, top, stem_x + width / 2, bottom), fill=white)
        draw.ellipse((stem_x - width / 2, bottom - width / 2, stem_x + width / 2, bottom + width / 2), fill=white)
    # ホーム画面用は角を丸めない(iOS が丸める)
    image.resize((180, 180), Image.LANCZOS).save(out_dir / "apple-touch-icon.png", optimize=True)
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size - 1, size - 1), radius=14 * scale, fill=255)
    rounded = image.convert("RGBA")
    rounded.putalpha(mask)
    rounded.resize((32, 32), Image.LANCZOS).save(out_dir / "favicon-32.png", optimize=True)
    return image


def person_data(site: dict, base_url: str) -> dict:
    """作者(motty)の情報。SNS のアカウントは sameAs に入れる"""
    person = {"@type": "Person", "name": site["brand"], "url": f"{base_url}/"}
    if site.get("social"):
        person["sameAs"] = [account["url"] for account in site["social"]]
    return person


def app_structured_data(app: dict, base_url: str, person: dict) -> dict:
    """検索エンジン向けのアプリ情報(schema.org)"""
    return {
        "@context": "https://schema.org",
        "@type": "MobileApplication",
        "name": app["name"],
        "description": app["description"],
        "operatingSystem": "iOS",
        "applicationCategory": app.get("category", "MobileApplication"),
        "url": f"{base_url}/apps/{app['slug']}/",
        "image": f"{base_url}/assets/images/apps/{app['slug']}/og.png",
        "downloadUrl": app["store_url"],
        "offers": {"@type": "Offer", "price": "0", "priceCurrency": "JPY"},
        "author": person,
    }


def open_external_links_in_new_tab(html: str, base_url: str) -> str:
    """ほかのサイト(App Store・X など)へのリンクは新しいタブで開く。サイト内とプライバシーポリシーはそのまま"""
    def fix(match: re.Match) -> str:
        tag = match.group(0)
        href = re.search(r'href="([^"]*)"', tag).group(1)
        if not href.startswith(("http://", "https://")) or href.startswith(base_url) or "target=" in tag:
            return tag
        rel = re.search(r'rel="([^"]*)"', tag)
        if rel:
            words = rel.group(1).split()
            for word in ("noopener", "noreferrer"):
                if word not in words:
                    words.append(word)
            tag = tag.replace(rel.group(0), f'rel="{" ".join(words)}"')
        else:
            tag = tag[:-1] + ' rel="noopener noreferrer">'
        return tag[:-1] + ' target="_blank">'
    return re.sub(r"<a\b[^>]*>", fix, html)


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
    site.setdefault("social", [])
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
    make_thumbnails(apps)
    mark = make_favicons(OUT / "assets" / "images" / "site")
    make_site_og_image(site, apps, mark, OUT / "assets" / "images" / "site" / "og.png")

    css_version = hashlib.sha256((ROOT / "assets" / "css" / "style.css").read_bytes()).hexdigest()[:8]
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=True,
                      undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)
    base_url = site["base_url"].rstrip("/")
    common = {"t": t, "badges": badges, "css_version": css_version,
              "year": datetime.date.today().year}

    def versioned(url: str) -> str:
        """画像の URL に中身から作った版番号を付ける(X などが古い画像を使い続けないように)"""
        local = OUT / url.removeprefix(base_url + "/")
        digest = hashlib.sha256(local.read_bytes()).hexdigest()[:8]
        return f"{url}?v={digest}"

    def render(page_site: dict, root: str, noindex: bool, template: str, out_path: Path, **context) -> None:
        if "og_image" in context:
            context["og_image"] = versioned(context["og_image"])
        html = env.get_template(template).render(**common, site=page_site, root=root, noindex=noindex, **context)
        html = open_external_links_in_new_tab(html, base_url)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(html, encoding="utf-8")

    groups = [{"id": g, "apps": [a for a in apps if a["group"] == g]} for g in site["groups"]]

    def render_pages(out: Path, page_site: dict, root: str, noindex: bool) -> None:
        """トップ・各アプリ・サポートのページを out に作る。root はサイト内リンクの頭に付けるパス"""
        page_url = base_url + root
        render(page_site, root, noindex, "index.html", out / "index.html",
               page_title=t["site_title"], page_description=t["site_description"],
               canonical_url=f"{page_url}/", og_image=f"{base_url}/assets/images/site/og.png",
               twitter_card="summary_large_image", groups=groups, apps=apps,
               structured_data={"@context": "https://schema.org", "@type": "WebSite", "name": t["site_title"],
                                "url": f"{base_url}/", "description": t["site_description"],
                                "author": person_data(page_site, base_url)},
               hero_apps=[next(a for a in apps if a["slug"] == s) for s in site.get("hero_apps", [])[:3]])

        for app in apps:
            others = [a for a in apps if a["slug"] != app["slug"] and a["group"] == app["group"]]
            others += [a for a in apps if a["group"] != app["group"]]
            render(page_site, root, noindex, "app.html", out / "apps" / app["slug"] / "index.html",
                   page_title=f"{app['name']} | {site['brand']}", page_description=app["description"],
                   canonical_url=f"{page_url}/apps/{app['slug']}/",
                   og_image=f"{base_url}/assets/images/apps/{app['slug']}/og.png",
                   og_type="article", app=app, others=others[:4],
                   og_image_alt=t["icon_alt"].format(name=app["short_name"]),
                   structured_data=app_structured_data(app, base_url, person_data(page_site, base_url)))

        render(page_site, root, noindex, "support.html", out / "support" / "index.html",
               page_title=f"{t['support_title']} | {site['brand']}", page_description=t["support_description"],
               canonical_url=f"{page_url}/support/", og_image=f"{base_url}/assets/images/site/og.png",
               twitter_card="summary_large_image", apps=apps)

    render_pages(OUT, site, "", False)

    # SNS のリンクなし版(推測しにくい URL に置き、検索にも出さず、どこからもリンクしない)
    hidden_path = site.get("no_social_path")
    if hidden_path:
        hidden_root = "/" + hidden_path.strip("/")
        render_pages(OUT / hidden_path.strip("/"), {**site, "social": [], "hide_articles": True}, hidden_root, True)

    # 見つからない URL で出すページ(GitHub Pages が docs/404.html を使う)
    render(site, "", False, "404.html", OUT / "404.html",
           page_title=f"{t['not_found_title']} | {site['brand']}", page_description=t["site_description"],
           canonical_url=f"{base_url}/", og_image=f"{base_url}/assets/images/site/og.png", apps=apps)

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
