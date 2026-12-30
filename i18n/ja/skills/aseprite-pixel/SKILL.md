---
name: aseprite-pixel
description: Aseprite でドット絵とドットアニメーションを描き、色をそろえ、確認してから PNG、GIF、スプライトシートに書き出す。ドット絵、ピクセルアート、.aseprite ファイル、タイル、スプライトシートの作業を頼まれたときに使う。画像生成 AI でキャラクターの動作シートを描くときは character-art を使う。
---

# Aseprite でドット絵を描く

Aseprite MCP（[diivi/aseprite-mcp](https://github.com/diivi/aseprite-mcp)）のツールを使う。ウィンドウを開かずにファイルを直接直す。ユーザーが同じファイルを Aseprite で開いているなら、先に保存してもらい、終わったら開き直すよう伝える。

## 1. 決まり

- ファイルは絶対パスで書く。フレームは 1 から、座標は左上の (0, 0) から数える。
- `create_if_missing` はレイヤーを作らない。先に `add_layer` を呼ばないと `Layer not found` になる。
- 失敗も文章だけで返ることがあるので、答えを読む。「Failed」や「not found」があれば描かれていない。
- 既にあるファイルを直す前に、`create_snapshot` で戻れる所を残す。

## 2. 描く

1. **決める**: 大きさ、色数、光の向き、輪郭の描き方を先に決める。ゲームに入れる絵なら、既にある絵の大きさとパレット（`get_palette`、`extract_palette`）に合わせる。
2. **パレット**: `apply_palette_preset` か `set_palette` を使う。陰影の色は `generate_color_ramp` で作る。
3. **描く**: `create_canvas` → `add_layer` → `draw_rows`。`draw_rows` は文字の行で点を打つので、小さい絵に正確。下地、陰影、小物をレイヤーに分ける。
4. **見る**: 段階ごとに `view_sprite` で実際に見る。目盛りと座標も出る。見ないまま描き続けない。
5. **点検**: `lint_sprite` で離れた点を探す。目の光のようにわざと打った点も出るので、見分けて直す。
6. **実際の大きさで見る**: ゲームで表示する大きさと背景でも見る。拡大するとよい絵も、小さいとつぶれることがある。

選ばれた案は、大きさ、位置、色をそのまま移す。変えたい点があれば先に伝える。

## 3. 動き

- 始める前に `animation_workflow_guide`（`character`、`idle`、`environment`）を読む。
- 主な姿勢はフレームごとに描き直す。`tween_*` と `oscillate_*` は、硬い物や髪のような補助の動きにだけ使う。
- `set_tag` で区間に名前を付け、`animation_contact_sheet`、`check_loop_continuity`、`check_foot_sliding` で確認する。GIF では動きを確かめにくいので、最後の結果としてだけ書き出す。

## 4. 書き出す

- 1 枚は `export_frame`（整数倍の拡大）、動きは `export_animation`、ゲーム用は `export_spritesheet`。`data_filename` を渡すと JSON も出る。
- 元の `.aseprite` は必ず一緒に残す。

## 5. 写真や 3D をドット絵に

`pixelate_image` で大きさと色数を決めて縮小し、輪郭、目、手などつぶれた所を描き直す。縮小しただけのものを完成としない。3D の下絵は `blender-3d` スキルで作る。

## 注意

- `run_lua_script` は、止める仕組みなしにコンピューターでそのまま実行される。専用のツールでできないことにだけ使う。
- ソースから自分でビルドした Aseprite のプログラムは、人に渡したり公開したりしない。描いた絵は販売してよい。
- Codex や agy に無人で任せると、MCP のツールが権限確認で断られることがある。すべてを許可せず、その作業に必要なツールだけをその実行で許可する。
  - Codex: `-c 'mcp_servers.aseprite.tools.create_canvas.approval_mode="approve"'`
  - agy: `--settings '{"permissions":{"allow":["mcp(aseprite/create_canvas)"]}}'`

## MCP がないとき

- `aseprite -b --script-param 名前=値 --script draw.lua` で直接描ける。実行ファイルは、PATH、環境変数 `ASEPRITE_PATH`、MCP 設定に書かれた `ASEPRITE_PATH` の順に探す。
- ユーザーがインストールを望むなら、リポジトリを取得して `uv sync --locked`（Python 3.13）を実行する。仮想環境の `python -m aseprite_mcp` を各ツールの `mcp add` で登録し、環境変数 `ASEPRITE_PATH` に実行ファイルのパス、`PYTHONPATH` にリポジトリのフォルダーを入れる。
