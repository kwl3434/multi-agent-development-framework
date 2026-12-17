---
name: agy-design
description: 画面デザインを Antigravity CLI（agy）に任せ、結果を確認して取り込む。デザインの改善、画面の調整、デザイン案の作成を頼まれたときや、ユーザーが agy や Antigravity に言及したときに使う。自分が agy なら使わない。
---

# デザインを agy に任せる

1. `agy login --status` でログイン状況を確認する。未ログインならユーザーに `agy login` をお願いする。
2. プロジェクト内で git の管理対象外になっているフォルダ（例 `.tmp/design/`）に、必要なファイルだけをコピーする。内容が Google に送られるので、秘密情報、個人情報、利用条件のある資料は入れない。
3. 現在の画面を PC とスマホのサイズで撮影し、`before/` に保存する。
4. `BRIEF.md` に対象、希望する雰囲気、修正点（重要な順）、変更してよいファイル、守るルールを書く。変更を許すファイルは最小限に絞る。
5. そのフォルダで実行する。

   ```
   agy --mode accept-edits --print-timeout 900s -p "Read BRIEF.md and carry it out. Edit only the files it allows. Do not run commands."
   ```

   数分かかるのでバックグラウンドで実行する。`--dangerously-skip-permissions` は使わない。PowerShell ではプロンプトの文中に二重引用符を入れない。
6. 差分を見て、許可したファイルだけが変わったか確認する。同じサイズでもう一度撮影し、目で確認する。文字の見切れ、横のはみ出し、消えたボタンがないか調べ、プロジェクトのテストを実行する。
7. 変更前後の画面をユーザーに見せ、了承を得たら元のファイルに反映する。
