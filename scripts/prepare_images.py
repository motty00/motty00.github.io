"""アプリのアイコンとスクリーンショットを、サイトの表示サイズに合わせて軽くして置く。

元の画像(App Store 用の 1024px アイコンと 1320×2868 のスクショ)は大きすぎるので、
このスクリプトで縮めたものだけを assets/images/apps/<slug>/ に置き、リポジトリに入れる。

使い方:
    python3 scripts/prepare_images.py <slug> <アイコンのPNG> <スクショ1> [<スクショ2> ...]

例:
    python3 scripts/prepare_images.py linux-dojo \\
        ~/projects/swift/LinuxLearningApp/App/Assets.xcassets/AppIcon.appiconset/AppIcon.png \\
        ~/projects/swift/LinuxLearningApp/docs/appstore-screenshots/v1.0.2/01_stream_6.9in.png

作るもの:
    icon.png              256×256(一覧では64px、アプリのページでは120pxで表示する。2倍の解像度)
    og.png                512×512(X や note に貼ったときのカード画像)
    screenshot-N.webp     幅600px(表示は最大300px。2倍の解像度)
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
ICON_SIZE = 256
OG_SIZE = 512
SCREENSHOT_WIDTH = 600
WEBP_QUALITY = 80


def save_icon(source: Path, out_dir: Path) -> None:
    image = Image.open(source).convert("RGB")
    image.resize((ICON_SIZE, ICON_SIZE), Image.LANCZOS).save(out_dir / "icon.png", optimize=True)
    image.resize((OG_SIZE, OG_SIZE), Image.LANCZOS).save(out_dir / "og.png", optimize=True)


def save_screenshot(source: Path, out_path: Path) -> None:
    image = Image.open(source).convert("RGB")
    height = round(image.height * SCREENSHOT_WIDTH / image.width)
    image.resize((SCREENSHOT_WIDTH, height), Image.LANCZOS).save(out_path, "WEBP", quality=WEBP_QUALITY, method=6)


def main(argv: list[str]) -> int:
    if len(argv) < 3:
        print(__doc__)
        return 1
    slug, icon, *screenshots = argv
    out_dir = ROOT / "assets" / "images" / "apps" / slug
    out_dir.mkdir(parents=True, exist_ok=True)
    save_icon(Path(icon).expanduser(), out_dir)
    for old in out_dir.glob("screenshot-*.webp"):
        old.unlink()
    for index, path in enumerate(screenshots, start=1):
        save_screenshot(Path(path).expanduser(), out_dir / f"screenshot-{index}.webp")
    total = sum(p.stat().st_size for p in out_dir.iterdir())
    print(f"{slug}: icon + {len(screenshots)} screenshots, {total // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
