<img src="assets/logo.svg" width="96" height="96" alt="MADF">

# Multi-Agent Development Framework (MADF)

[English](README.md) · [한국어](README.ko.md) · [简体中文](README.zh-CN.md) · **日本語**

MADF は、自分のパソコンで Claude Code、Codex、Antigravity を一つのチームとして動かすツールです。作業ごとに適したエージェントを選び、互いに独立した作業は並行して実行し、結果を次の作業へ渡します。失敗したら再試行するか別のエージェントに切り替え、成果は別のエージェントがレビューします。トークン、費用、時間も記録します。

すでにインストールしてログイン済みの CLI をそのまま使います。サーバーはなく、Python 以外に必要なものもありません。

<img src="assets/run.ja.gif" width="800" alt="MADF">

20 分かかった実際の実行を早送りした動画です。3 つの AI が、各国の会議時間を決めるウェブ画面を作りました。Claude Code がテストを、Codex が時間の計算を、Antigravity が画面を担当しました。39 件のテストにはすべて合格しましたが、Claude Code のレビューで、Ctrl+C を押すとコピーされずに、選んだ会議時間が変わってしまう問題が見つかりました。画面は Antigravity に差し戻され、修正されました。動画内のレビュー文は短く翻訳したものです。[全過程、計画、成果物](examples/meeting-planner)（英語）

MADF はトークンを節約する道具ではありません。この計画は AI 1 つの約 2 倍のトークンを使い、時間も長くかかります。レビューがすべての問題を見つけるわけでもありません。完成した画面でも、21:45 のような 15 分単位の共通時間は選べません。[測定比較](examples/meeting-planner/COMPARISON.md)（英語）

```mermaid
flowchart LR
  Plan["計画または単独の作業"] --> Approve{"あなたの承認"}
  Approve --> Engine["MADF エンジン"]
  Engine --> Claude["Claude Code"]
  Engine --> Codex
  Engine --> Agy["Antigravity"]
  Claude --> Check["チェック + 別のエージェントのレビュー"]
  Codex --> Check
  Agy --> Check
  Check -->|却下または失敗| Engine
  Check -->|承認| Result["結果 + 統計"]
```

## 1 分でエンジンを試す

```sh
git clone https://github.com/kwl3434/multi-agent-development-framework.git
cd multi-agent-development-framework
python -m madf demo     # macOS, Linux: python3
```

アカウントも API キーも不要で、Git と Python だけで動きます。ごく小さな例と用意した回答を使い、一時フォルダだけで作業し、何も送信しません。

> 以前の名前は **AI Team Setup** です。古いリンク、`~/.ai-setup`、`AI_SETUP_*` 環境変数、`manage.py` のコマンドは引き続き使えます。

## インストール

Git、Python 3.9 以上、ログイン済みの CLI が一つ以上必要です。

```sh
git clone https://github.com/kwl3434/multi-agent-development-framework.git
cd multi-agent-development-framework
```

| OS | コマンド |
|---|---|
| Windows | `powershell -ExecutionPolicy Bypass -File ./install.ps1` |
| macOS、Linux | `bash ./install.sh` |

インストーラーはファイルを検証したあと、三つのツールに共通の指示と 19 個のスキルを追加し、MADF を `~/.ai-setup/madf` にコピーします。指示ファイルに自分で書いた内容は残り、`.ai-setup.bak` にバックアップされます。同じ名前のスキルは上書きされるため、編集したものは先にバックアップしてください。

すでにインストール済みなら、`git pull` のあとインストールのコマンドをもう一度実行してください。オフにしたスキルと利用統計はそのまま残ります。

エンジンだけを使う場合は、取得したフォルダーで `pip install .` を実行し、`madf` コマンドを使います。pip を使わない場合は、以下の `madf` を `python ~/.ai-setup/madf` に読み替えてください。

## Claude Code から会話で頼む

インストール後、いつものように Claude Code と会話し、`/madf` で始めます。

```
/madf レポート画面に CSV 書き出しを追加して
```

Claude がまとめ役になり、仕事の大きさに合う方式を選びます。

| 仕事 | 方式 |
|---|---|
| 数か所の修正 | Claude が自分で直します |
| ふつうの仕事 | AI 1 つが作り（コードは Codex、デザインは Antigravity）、Claude がレビューします |
| 調査（`research`） | 画面やユーザーフローなどの UI/UX 事例は Antigravity に、それ以外の調査は Codex に最初に依頼します。一度に依頼する AI は 1 つです。 |
| 間違えられない仕事 | 計画方式: ある AI が間違えやすいケースを洗い出し、別の AI が先にテストを書き、Codex が実装し、さらに別の AI がそのケースで相互レビューします |

計画方式は上の動画の実行と同じ順番です。同じ会議時間プランナーを 10 通りの方法で 18 回作って比べました。難しい落とし穴 3 つをすべて見つけたのは、この方式の 1 回目だけでした。ただしトークンは Claude だけの場合の約 2 倍、時間は約 2.7 倍かかり、2 回目と 3 回目は落とし穴の一部を見逃しました。AI 1 つ、2 つ、3 つと共有メモリー（knowledge-mcp）の比較は[測定結果](examples/meeting-planner/COMPARISON.md)（英語）にあります。

測定でわかったこと:

- 小さな仕事は AI 1 つがいちばん安くて速いです。3 つの AI で分けると、トークンは 4〜10 倍かかり、基本の品質は同じでした。
- 複数の AI のレビューは難しい落とし穴をより多く見つけましたが、毎回ではありません。
- まとめ役は、コマンドを実行して結果を自分で確かめられる AI にします。Antigravity はコマンドを実行できません。
- 実装を Codex に任せると Claude の使用量は約 57% 減りましたが、全体のトークンは増えました。

以下のコマンドは、スクリプトや大きな計画を動かすときに使います。

## 使い方

```sh
madf doctor                                    # 使えるエージェントを確認
madf ask "src/login.py のバグをレビューして"       # 作業一つ、エージェントは自動選択
madf ask "ログイン画面を整えて" --type design --write --files "src/*" --review
madf plan "ダークモードを追加" -o plan.json       # エージェントが計画を作成、実行はしない
madf run plan.json --dry-run                   # 担当、権限、コマンドを事前に確認
madf run plan.json --approve write,run --max-tokens 500000
madf resume 実行番号                             # 未完了の作業だけを実行
madf status 実行番号 --output
madf stats --days 30
```

**プランの上限に達したとき:** 上限に達したエージェントはその実行では再び呼ばれず、次のエージェントがすぐに引き継ぎます。引き継ぐ相手がいなければその作業は失敗し、その結果を必要とする作業は飛ばされますが、終わった作業は残ります。止まった作業がファイルを途中まで変更していることがあるため、先に `madf status 実行番号` と `git diff` を確認してください。そのあと `madf resume 実行番号` で未完了の作業だけを実行します。 レビューだけができなかった場合は、終わった作業を残しておき、再開時に作業をやり直さず検査とレビューだけを行います。 `--max-tokens` はキャッシュの読み込みを除いた新しいトークンだけを数えます。

言語はシステムの設定に従います。`--lang` または `MADF_LANG` で変更できます: `en`、`ko`、`zh-CN`、`ja`

## 計画ファイル

例: [examples/review-and-fix.json](examples/review-and-fix.json)

| 項目 | 意味 | 既定値 |
|---|---|---|
| `id`、`prompt` | 名前と指示 | 必須 |
| `type` | `research` `implement` `design` `plan` `review` `test` `docs` `general`。`auto` は指示の内容から判断 | `auto` |
| `agent`、`fallback` | 優先するエージェントと、失敗時に別のエージェントへ切り替えるか | 種類ごとの順、`true` |
| `access`、`files` | `read` または `write` と、変更してよいファイル(`*` は下位フォルダーも含む) | `read`、すべて |
| `scratch` | ビルドの一時ファイルが残ってもよいフォルダー。例: `[".cache/*"]`。Git が無視するファイルだけが対象 | なし |
| `depends_on` | 先に終わるべき作業。その結果が指示に加わる | なし |
| `verify` | チェックコマンド。例: `[["npm", "test"]]` | なし |
| `expect` | 結果に必要な `contains`(文字列)、`json`、`files` | なし |
| `review` | 別のエージェントの承認が必要。Antigravity はコマンドを実行できないため外れ、`routes.review` に書けば担当する | `false` |
| `retries`、`timeout` | エージェントごとの追加の試行回数、一回の制限時間(秒) | `1`、`900` |

最上位の `goal` と `context` はすべての作業で共有されます。読み取りの作業は並行して動き、変更する作業は単独で動きます。そのため、どの作業が何を変えたかを追跡できます。

## 設定

`~/.madf/config.json` は省略できます。プロジェクトフォルダーの設定は読まないため、他人のリポジトリを取得しても設定は変わりません。例: [examples/config.json](examples/config.json)

| キー | 用途 |
|---|---|
| `routes` | 作業の種類ごとのエージェントの順番 |
| `agents.名前` | `enabled`、`model`、`command`、`price`(`input`、`cached`、`output`、100 万トークンあたりの米ドル) |
| `policy` | `max_access`、`allow_verify`(許可するコマンドの先頭部分) |
| `jobs`、`backoff` | 並行して動かすエージェント数、利用上限に達したときの待ち時間(秒) |

## 安全性

- ファイルの変更とチェックコマンドは、毎回あなたの承認が必要です。計画ファイルが自分で承認することはできません。
- `--dangerously-...` のような権限確認を外すオプションは拒否します。Claude にはコマンド実行ツールを渡さず、Codex はサンドボックス内、Antigravity は計画モードか編集許可モードで動きます。
- `files` 以外のファイルや Git フックが変更されると、作業を止めます。
- 機密情報らしき環境変数は、そのエージェントの提供元のものを除いて渡しません。キーらしき内容を含む指示は送らず、保存する文章では伏せます。ただし、すべての機密情報を検出できるわけではありません。
- コミット、プッシュ、デプロイは行いません。指示文とエージェントが読んだファイルは提供元に送信されます。

詳しくは [SECURITY.md](SECURITY.md)(英語・韓国語)をご覧ください。

## できることと、まだできないこと

| 動作し、テスト済み | 未実装 |
|---|---|
| 三つの CLI の共通インターフェース | 作業ツリーを分けた並行編集 |
| 作業の種類による自動分担(4 言語) | 過去の結果から学ぶ分担 |
| 並行・順次実行、文脈と状態の共有 | 出力のリアルタイム表示、Web 画面 |
| 再試行、上限に達したらすぐ切り替え、時間制限、キャンセル、再開 | 同じフォルダーでの二重実行を防ぐロック |
| チェック、相互レビュー、変更の追跡 | エージェント自身によるコマンド実行 |
| トークン・費用・時間の統計と上限 | 自動コミット、マージ、デプロイ(意図的に除外) |
| スキルのインストールと管理 | PyPI パッケージ |

知っておくべき制限: 費用を報告するのは Claude だけで、ほかは単価を設定しない限り「不明」と表示されます。上限は呼び出しの前に確認するため、実行中の呼び出しは上限を超えることがあります。読み取り専用は各 CLI の制御に依存します。自動テストは代役の CLI を使い、実際の CLI は Windows でのみ確認しました。最後の確認は 2026 年 12 月 27 日、バージョンは Claude Code 2.1.358、Codex 0.177.4、Antigravity 1.6.4 です。

## スキル

```sh
madf skills list
madf skills disable simulation-test    # 全体でオフにする
madf skills add simulation-test        # 現在の Git プロジェクトだけで有効にする
madf skills remove simulation-test     # 元に戻す
madf skills enable simulation-test
madf skills audit
```

詳しくは [MANAGER.md](MANAGER.md)（韓国語）をご覧ください。

| スキル | 用途 |
|---|---|
| agy-design | デザインを Antigravity に任せて結果を確認 |
| android-emulator | Android エミュレーターでアプリを操作し、画面をまとめる |
| android-test-release | Android テスト版のビルド、中身の確認、署名フォルダーの準備 |
| app-i18n | 多言語対応と翻訳漏れの検出 |
| aseprite-pixel | Aseprite でドット絵と動きを描いて書き出す |
| blender-3d | Blender で 3D の小物を作り、画像や GLB に書き出す |
| character-art | 同じ画風でキャラクターの動作を描いて切り抜く |
| data-license | データの利用条件を調査 |
| design-review | モバイルと PC の画面をレビュー |
| feedback-apply | ユーザーの意見を整理し、修正を確認 |
| game-balance | ボットで難易度と数値を調整 |
| game-music | BGM の作曲とループのつなぎ目の確認 |
| madf | 開発の仕事を複数の AI に分けてレビュー（`/madf`） |
| play-store-launch | Google Play への初公開の準備 |
| project-handoff | 新しい会話や別の AI への引き継ぎ |
| safe-deploy | デプロイ前の確認と公開ページとの比較 |
| simulation-test | シミュレーションの衝突と待ち時間を検証 |
| verified-research | 引用文を出典の原文と照合 |
| web-walkthrough | ブラウザーで最初から最後まで使って不具合を探す |

アンインストールするには、`~/.claude/CLAUDE.md`、`~/.codex/AGENTS.md`、`~/.gemini/AGENTS.md` の `ai-setup:start` から `ai-setup:end` までを削除し、`~/.claude/skills` と `~/.agents/skills` から上記のスキルフォルダーを、ホームから `~/.ai-setup` と `~/.madf` を削除してください。

## 開発

```sh
python -m unittest discover -s . -t .
python verify.py --write    # インストールされるファイルを変更し、確認したあと
```

エージェントを追加するには、[madf/agents.py](madf/agents.py) の `Agent` を継承し、`command()` と `parse()` を実装してください。

## ライセンス

[MIT](LICENSE) © 2026 kwl3434
