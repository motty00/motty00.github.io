# motty00.github.io

個人開発の iOS アプリをまとめて紹介するサイト(https://motty00.github.io/)。
テンプレートとデータから Python(Jinja2)で静的な HTML を作り、`docs/` を GitHub Pages で公開する。

## 守ること

- **プライバシーポリシーは別リポジトリ `motty00/privacy-policies`** にあり、
  `https://motty00.github.io/privacy-policies/…` で配信されている(App Store から参照されている)。
  このリポジトリには `privacy-policies` という名前のフォルダやページを**作らない**(作ると URL がぶつかる)。
- **`app-ads.txt` を消さない。** AdMob が全アプリの広告の確認に `https://motty00.github.io/app-ads.txt` を読みに来る。
  元はリポジトリの一番上にあり、ビルドのたびに `docs/` へコピーされる(`data/site.json` の `passthrough_files`)。
- アクセス解析・外部の CDN・Web フォントは入れない(アプリと同じく、データを集めない)。

## 構成

```
data/site.json        サイト全体の設定(App Store のプロバイダID・キャンペーン名、問い合わせ先、グループの並び)
data/apps.json        アプリの一覧(名前・App Store ID・説明・特徴・スクショ・FAQ・プライバシーポリシーの URL)
i18n/ja.json          画面の文言(テンプレートには直書きしない)
templates/            base / index / app / support と、共通部品の _macros.html
assets/css/style.css  スタイル(ライト・ダークは端末の設定に合わせる)
assets/images/apps/<slug>/   icon.png(256px)・og.png(512px)・screenshot-N.webp(幅600px)
assets/images/badges/        Apple の公式バッジ(黒と白の SVG)
scripts/build.py             docs/ を作り直す
scripts/prepare_images.py    元の画像を縮めて assets/ に置く
docs/                        生成物(手で直さない。公開元)
```

公開される URL: トップ `/`、各アプリ `/apps/<slug>/`、サポート `/support/`(アプリごとに `#<slug>`)、
`sitemap.xml`、`app-ads.txt`。英語版は将来 `i18n/en.json` を足して `/en/` 以下に出す想定。

## SNS のリンクなし版

`data/site.json` の `no_social_path`(例: `p/4y1b4zrenmdk`)を書くと、ビルドのたびに
トップ・各アプリ・サポートを SNS のリンク(X・Qiita・note)と関連記事を外した形で `docs/<no_social_path>/` にも作る。

- 推測しにくい URL に置き、`noindex` を付け、サイトマップに載せず、公開版のどこからもリンクしない
  (中のリンクはその版の中だけで回る)。
- ただし GitHub Pages では URL を知っていれば誰でも開ける(リポジトリも公開なので、パスもここから見える)。
  隠したい情報は載せないこと。
- URL を変えたいときは `no_social_path` を書き換えてビルドする(前の URL は開けなくなる)。

## 関連記事

`data/apps.json` の各アプリに `articles` を書くと、そのアプリの紹介ページに「関連記事」の欄が出る(書かないアプリでは欄ごと出ない)。

```json
"articles": [
  {"media": "Qiita", "title": "記事のタイトル", "url": "https://qiita.com/…", "date": "2026-12-22"}
]
```

## ビルドとプレビュー

```sh
python3 -m pip install -r requirements.txt   # 初回だけ
python3 scripts/build.py
python3 -m http.server 8765 -d docs          # → http://localhost:8765/
```

ローカルでは、フッターの「プライバシーポリシー一覧」(`/privacy-policies/`)は開かない(別リポジトリのため)。

`docs/` はビルドのたびに全部作り直される。ビルド後に `docs/` もコミットする。

## アプリを足す

1. 画像を縮めて置く(アイコンは 1024px の PNG、スクショは App Store 用のもの 2〜3 枚):
   ```sh
   python3 scripts/prepare_images.py <slug> <アイコン.png> <スクショ1.png> <スクショ2.png> <スクショ3.png>
   ```
2. `data/apps.json` の `apps` に1件足す(並び順がそのまま一覧の順になる):
   ```json
   {
     "slug": "new-app",
     "group": "learning",
     "app_store_id": "1234567890",
     "accent": "#2370d9",
     "price_label": "無料・App内課金あり",
     "category": "EducationalApplication",
     "name": "App Store に出ている正式な名前",
     "short_name": "一覧で使う短い名前",
     "tagline": "ひとこと(一覧とアプリのページの見出しの下)",
     "description": "2〜3文の説明(ページの説明と OGP にも使う)",
     "features": [{"title": "…", "text": "…"}, {"title": "…", "text": "…"}, {"title": "…", "text": "…"}],
     "screenshots": ["screenshot-1.webp", "screenshot-2.webp", "screenshot-3.webp"],
     "icon": "icon.png",
     "privacy_policy_url": "https://motty00.github.io/privacy-policies/new-app.html",
     "faq": [{"q": "質問", "a_html": "<p>答え</p>"}]
   }
   ```
   `group` は `learning`(学習)か `life`(暮らし)。`accent` はアイコンの代表色(トップの紹介ブロックの色になる)。
   `price_label` は名前の下に出す価格の表示、`category` は検索エンジン向けの分類
   (schema.org の EducationalApplication・GameApplication・LifestyleApplication・HealthApplication など)。足りない項目や画像があると、ビルドがエラーで止まる。
3. `python3 scripts/build.py` を実行し、プレビューで確かめてから `docs/` ごとコミットする。

## トップページの見た目

- 冒頭のスマホ3台は、ページを開くたびに全アプリからランダムに選ぶ(各アプリの1枚目のスクショ)。
  `data/site.json` の `hero_apps`(slug を3つ)は、JS が使えないときの表示と、リンクのカード画像に使う
- リンクのカード画像(`docs/assets/images/site/og.png`、1200×630、トップとサポートで使う)はビルドで作る。
  暗い背景に光のグラデーション、左にロゴとアプリのアイコン、右に `hero_apps` の画面3台。文字は入れない。
  アイコンは4列で最大12本。13本以上になったら `data/site.json` に `"card_apps": ["slug", ...]` を足して載せる12本を選ぶ
  (無ければ一覧の先頭から)。X はカード画像をしばらく保存するので、変えたあとの反映には時間がかかることがある
- 流れる画面の帯の小さな画像(`thumb-N.webp`)は、ビルドのときに docs/ にだけ作られる
- 端末で「視差効果を減らす」がオンのときは、動きを止める

## ビルドで自動的に作られるもの

- サイトのアイコン(`favicon.svg`・`favicon-32.png`・`apple-touch-icon.png`):`scripts/build.py` の `FAVICON_SVG` と同じ形。文字は使わない
- 各アプリのページの Smart App Banner(iPhone の Safari で上に出る「入手」バナー)と、検索エンジン向けのアプリ情報(JSON-LD)
- `404.html`(見つからない URL で GitHub Pages が出すページ)
- ほかのサイト(App Store・X など)へのリンクには、ビルドが `target="_blank" rel="noopener noreferrer"` を付ける(新しいタブで開く)。
  テンプレートや FAQ には書かなくてよい。サイト内とプライバシーポリシーは同じタブで開く

## App Store へのリンク

`data/site.json` の `app_store` で1か所にまとめている。どのリンクも次の形になる:

```
https://apps.apple.com/jp/app/id<アプリID>?pt=129190736&ct=web_site&mt=8
```

**国を `/jp/` で指定すること。** 国を付けないと Apple が見る人の地域(多くは米国)のストアに転送し、日本だけで配信しているアプリ(まるつけ日記・いきたい帖など)は 404 になる(2026-12-21 に直した)。

`pt` はプロバイダID(App Store Connect の「App アナリティクス」→「キャンペーンリンクを作成」で見える。
道場シリーズの `CrossPromo.providerToken` と同じ値)。ASC の「キャンペーン」で `web_site` からの流入が数えられる。

## App Store のバッジ

Apple の公式バッジ「App Store からダウンロード」(日本語)を使う。入手と置き方:

1. Apple Marketing Tools(https://tools.applemarketingtools.com/)で「App Store バッジ」を開き、言語を日本語にする
2. **黒(ライトモード用)と白(ダークモード用)の SVG** をダウンロードする
3. ファイル名に `black` / `white` を含めて `assets/images/badges/` に置く(例 `app-store-badge-ja-black.svg`)
4. ビルドすると、端末の設定に合わせて黒と白が切り替わる。置いていないあいだは「App Storeで見る」の文字ボタンになる

Apple のガイドラインどおり、バッジは**加工しない**(色・形・文字を変えない)。高さは 40px 以上、周りに余白をとり、
ほかの画像や文字と重ねない。

## 問い合わせ先

`data/site.json` の `contact_email` が仮の値(`CONTACT_EMAIL_PLACEHOLDER`)のあいだは、
サポートページに問い合わせ先の欄を出さない(ビルドのたびに注意が出る)。実際のアドレスに変えてビルドすると出る。

## GitHub Pages の公開設定

リポジトリの Settings → Pages → Build and deployment → Source を「Deploy from a branch」、
Branch を `main` / `/docs` にする。

**切り替えの順番(app-ads.txt を途切れさせないため)**: ① `docs/`(`app-ads.txt` を含む)をコミットして push する
→ ② 公開元を `/(root)` から `/docs` に変える → ③ `https://motty00.github.io/app-ads.txt` と
`https://motty00.github.io/privacy-policies/` が開くことを確かめる。
一番上にある古い `index.html` は、切り替えのあとで消してよい(`app-ads.txt` は元ファイルなので消さない)。
