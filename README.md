# 神言会ブログの静的アーカイブ

閲覧は index.html を開く。記事と画像、CSS、検索データはローカルのファイルを使う。JavaScript 有効時は全記事を対象に全文検索、年月の複数選択、並び替えができる。1ページ30件。JavaScript 無効時は全記事のリンクを表示する。

## 構成

- index.html は一覧と検索、articles/ は個別記事。
- assets/ はスタイル、検索用のデータと処理、images/ は記事写真、template/ は装飾画像。
- scripts/ は生成・検証用の Python。ルートから実行する。
- 404.html は GitHub Pages で旧記事 URL を開いたときに JavaScript で転送する。ローカルでは index.html から開く。

## 再生成

Windows、Python 3.10 以降、curl.exe、Microsoft Edge を使用。リポジトリ直下で実行する。CSV は公開ディレクトリの外に置く。

```powershell
python -m pip install --target .archive-tools beautifulsoup4 playwright
$csv = "$HOME\Downloads\kamikotokai_2 (2).csv"
python -B scripts/build_archive.py $csv --pilot
python -B scripts/verify_archive.py $csv --pilot
python -B scripts/build_archive.py $csv
python -B scripts/verify_archive.py $csv
```

- 入力は UTF-8 の全件 CSV。web_scraper_start_url から記事番号、link からタイトル、date から投稿日、data1 から本文を取得する。空の data1 や欠番の再取得はしない。
- --pilot は最新50件を .archive-cache/preview に生成する。通常実行でも先に50件を検証する。記事画像は両方とも assets/images に保存する。
- 通常実行は既存 index.html のヘッダーと検索フォームを使い、記事、一覧、検索データを更新する。公開や Git 操作は行わない。入力から消えた記事の古いファイルは自動削除しない。
- 中断時は同じコマンドで再開する。取得済みの画像と変換済みの本文を再利用し、書き込みは差分のみ。画像取得に失敗すると最大3回試行し、失敗したパスと応答コードを .archive-cache/failed-images.json に記録する。画像が欠けた場合は全件の出力前に停止する。
- 本文を直接編集した場合は python -B scripts/build_search.py で検索データを更新する。CSV から再生成すると HTML の直接編集は上書きされる。
- GitHub Pages での配信に Python は不要。公開前には権利者の許可と公開対象を確認する。
