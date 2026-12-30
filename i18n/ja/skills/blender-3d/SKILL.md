---
name: blender-3d
description: Blender で 3D モデル、小物、シーンを作り、画像（PNG）やゲーム用の GLB に書き出し、3D をドット絵の下絵にも使う。Blender、3D モデリング、レンダリング、.blend や .glb ファイルの作業を頼まれたときに使う。平面のドット絵には aseprite-pixel を使う。
---

# Blender で 3D を作る

## 1. 方法を選ぶ

| 状況 | 方法 |
|---|---|
| ユーザーが Blender を開いて一緒に見る、開いているシーンを直す | Blender MCP のツール |
| ファイルだけ必要、または多くをまとめて作る | ウィンドウなしでスクリプトを実行 |

Blender の実行ファイルは、PATH、環境変数 `BLENDER_PATH`、MCP 設定に書かれた `BLENDER_PATH` の順に探す。なければ、インストールしてよいか先に聞く。MCP のツールが見えないときは、`claude mcp list`、`codex mcp list`、`agy mcp list` のうち使っているもので確認する。ウィンドウなしの方法は MCP がなくても使える。

## 2. 開いている Blender で

1. まず `get_objects_summary` で今のシーンを見る。既にある物を、聞かずに消したり変えたりしない。
2. 大きく変える前に、別の名前で保存しておく。
3. `execute_blender_code` で少しずつ作る。答えは `print` ではなく `result = {...}`（dict）で返す。
4. 段階ごとに `get_screenshot_of_window_as_image` か `render_thumbnail_to_path` で実際に見る。サムネイルは指定した場所ではなく Blender の一時フォルダーに保存されることがあるので、答えの `filepath` を開く。
5. 関数や値の名前は推測せず、`search_api_docs` と `get_python_api_docs` で調べる。

つながらないときは、まず Blender が起動しているかを見る。名前が `_for_cli` で終わるツールは Blender を起動しなくてもよいが、保存済みの `.blend` ファイルが必要。

## 3. ウィンドウなしで

```
blender --background --factory-startup --python-exit-code 1 --python make.py -- 出力フォルダー
```

- `<スキルのフォルダー>/scripts/prop_example.py` は、マグカップを一つ作り、大きい画像、小さい画像、`.blend`、`.glb` を書き出す例。コピーして形の部分だけ変える。Blender 5.3 で確認した。
- `--python-exit-code 1` は `--python` より前に書く。ないと、スクリプトが失敗しても成功として終わる。
- `--factory-startup` はユーザーの設定とアドオンを使わないので、どこでも同じ結果になる。
- 別のプログラムから呼ぶときは標準入力を空にする（`</dev/null`、Python は `stdin=subprocess.DEVNULL`）。そうしないと止まることがある。
- Blender 5 のレンダラー名は `BLENDER_EEVEE`。4.2〜4.5 の例にある `BLENDER_EEVEE_NEXT` は使わない。

終わったら、できた画像を実際に開いて見る。コマンドが成功しただけで完成としない。

## 4. ゲームに入れるとき

- ウェブゲーム（three.js）には GLB で書き出す。`export_apply=True` がないと、モディファイアーが形に反映されない。
- 書き出す前に、大きさ（1 = 1 メートル）、原点（底の中央）、名前、面の数を確認する。
- 透過背景は `film_transparent=True` と RGBA の PNG、選んだ色のままにするには `view_transform="Standard"`。

## 5. ドット絵の下絵に

1. 平行投影カメラで 512px の透過 PNG を書き出す。
2. Aseprite MCP の `pixelate_image` で縮小し、色数を決める。最初から小さくレンダリングすると、縁に黒い点が残りやすい。
3. `aseprite-pixel` スキルに従って、輪郭とつぶれた所を直す。

多くの向きや動作を同じ比率で作るときに特に役立つ。

## 注意

- MCP に送ったコードは、止める仕組みなしにコンピューターでそのまま実行される。ファイルを消したりインターネットに送ったりするコードを入れない。出所の分からない `.blend` ファイルは `--disable-autoexec` で開く。
- ダウンロードしたモデルやマテリアルは利用条件を確認する（`data-license`）。
- 自分で起動した Blender だけを閉じる。ユーザーが開いたものは閉じない。
- Codex や agy に無人で任せると、MCP のツールが権限確認で断られることがある。すべてを許可せず、その作業に必要なツールだけをその実行で許可する。

## MCP のインストール

ユーザーが望むときだけ行う。公式の [Blender Lab MCP](https://projects.blender.org/lab/blender_mcp) には Blender 5.1 以降と Python 3.10 以降が必要。

1. リポジトリを取得し、新しい仮想環境で `pip install ./blender_mcp/mcp` を実行する。
2. `blender --command extension build --source-dir blender_mcp/addon/blender_mcp_addon --output-dir .` でまとめ、`blender --command extension install-file -r user_default -e mcp-<バージョン>.zip` で入れる。
3. アドオンは、Blender の設定でオンラインアクセスを許可しないと動かない。有効にする前にユーザーに伝える。
4. 仮想環境の `blender-mcp` を各ツールの `mcp add` で登録し、環境変数 `BLENDER_PATH` に実行ファイルのパスを入れる。
5. ウィンドウを開いて一度、`_for_cli` のツールで一度確認する。Windows で `_for_cli` だけが 120 秒後に失敗するなら、`blmcp/tools_helpers/blender_cli.py` の `subprocess.run` に `stdin=subprocess.DEVNULL` を加える（1.0.2 で確認）。
