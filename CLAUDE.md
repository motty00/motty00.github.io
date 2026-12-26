# motty00.github.io 運用メモ

ビルドや公開の手順は `README.md` を見る。ここには、サイトを作るときに守る決まりを書く。

## 記事の発信(note / Qiita / X)

ストアの説明文、このサイト、アプリ内のリンクを作るときは、この内容を参考にする。
同じ内容を iOS アプリ側の共通メモ(`swift/CLAUDE.md`)にも書いているので、変えるときは両方を直す。

### アカウント

| 媒体 | URL | 名前 |
| --- | --- | --- |
| note | https://note.com/motty_dev | アカウント名 motty_dev |
| Qiita | https://qiita.com/motty115304 | ユーザー名 motty115304 |
| X | https://x.com/motty115304 | 表示名 motty@AI個人開発 |

### 使い分け

- **Qiita**: 開発者向けの技術記事。道場シリーズ(Linux / Git / Docker / コードレビュー)とクエリクエストの集客に使う。
- **note**: 一般の人向けの記事。バディダイエット、まるつけ日記、いきたい帖の集客に使う。

### 公開済みの記事

| 公開日 | 媒体 | タイトル | 集客先 | キャンペーン名 |
| --- | --- | --- | --- | --- |
| 2026-12-22 | Qiita | 「Permission denied」で止まらない。Linuxのパーミッションをちゃんと理解する | Linux道場 | qiita_permission |
| 2026-12-26 | note | 1人だと続かないダイエットを、相棒と競う形にしてみた | バディダイエット | note_buddydiet |

- Qiita 記事: https://qiita.com/motty115304/items/ed974626a1a1c8f6a481
  - ストアのリンク: https://apps.apple.com/app/apple-store/id6815030363?pt=129190736&ct=qiita_permission&mt=8
- note 記事: https://note.com/motty_dev/n/n79ddf90b0d95
  - ストアのリンク: https://apps.apple.com/app/apple-store/id6799371586?pt=129190736&ct=note_buddydiet&mt=8

### 記事のルール

- ストアのリンクは記事内に1か所だけ置く。キャンペーンリンクを使う。
  - 形式: `https://apps.apple.com/app/apple-store/id<アプリID>?pt=129190736&ct=<キャンペーン名>&mt=8`
  - キャンペーン名は `<媒体>_<記事の内容>`(例: `qiita_permission`, `note_buddydiet`)。
  - アプリ ID は `data/apps.json` の `app_store_id`。
- X のリンクは記事の最後に1行だけ置く。ストアのリンクより後ろにする。
- 記事の告知は X では行わない。

## サイトを作るときの決まり

- **関連記事**: 各アプリの紹介ページ(`apps/<slug>/`)に、関連記事へのリンクを載せられる構成にする。
  - 記事は `data/apps.json` の各アプリの `articles` に足す(`{"media": "Qiita" または "note", "title": …, "url": …, "date": "YYYY-MM-DD"}`)。足したら `scripts/build.py` を実行する。
  - 記事がないアプリでは、関連記事の欄ごと表示しない(実装済み)。
  - 上の「公開済みの記事」の表と内容をそろえる。
- **2つの版**: 変更は通常版(`/`)と SNS のリンクなし版(`/p/4y1b4zrenmdk/`)の両方に反映する。`site.json` の `no_social_path` は消さない。
  - SNS のリンク(`site.json` の `social`: X・Qiita・note)は通常版だけに出る。SNS のリンクなし版には出さない。
  - アプリごとの関連記事も、SNS のリンクなし版には出さない(`build.py` で `hide_articles` を渡している)。
- **変えてはいけない URL**: `https://motty00.github.io/privacy-policies/…` と `https://motty00.github.io/app-ads.txt`。
