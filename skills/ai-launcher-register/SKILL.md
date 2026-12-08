---
name: ai-launcher-register
description: ローカルの AI ツール・モデル（Gradio・llama-server・ComfyUI・TTS・音楽生成・デスクトップアプリ等）を導入・セットアップし終えた時、または「ランチャーに登録して」「AI Launcher に追加」と頼まれた時に、AI Launcher の登録ファイルを作って起動ボタンを用意する。トリガー「ランチャーに登録」「AI Launcher」「ランチャーに追加」「/ai-launcher-register」
allowed-tools: Read, Write, Bash, Glob, Grep
argument-hint: "[ツールのフォルダー or 名前]"
---

# ai-launcher-register

AI Launcher（ローカル AI ツールを 1 ページから起動する Web ランチャー）に 1 ツール = 1 JSON を登録。

## 前提の取得

- `~/.ai-launcher/launcher.json` を Read → `cli`（launcher.py のパス）と `install_dir`
- 項目の仕様: `<install_dir>/docs/registering.md`。読めない時は `py -3 -I <cli> schema`（Windows 以外は `python3 -I`）
- launcher.json 無し、または `cli` が無い（exe 版のランチャー）→ `~/.ai-launcher/apps/<id>.json` に直接書いてよい（仕様: id・name・category・kind・cwd 必須、server/app は command 必須、command は文字列の配列）。exe 版でも約 2 秒で画面に反映

## 決めること

- `kind`: Web 画面を持つ常駐 → `server`（`port`・`url` も）／自前のウィンドウ → `app`／毎回引数が要る CLI → `terminal`
- `command`: 実際に起動できる形を確かめてから書く（README・起動用 bat/ps1・venv の python）。シェル文字列でなく配列
- `category`: 既定 text / image / video / voice / music / 3d / other。合うものが無ければ other
- `vram_gb`: 分かる範囲の目安。不明なら書かない
- `id`: ツール名を英小文字・ハイフンで。既存と被る → `list` で確認し、同じツールなら `--replace`、別物なら別 id

## 手順

1. 上の項目を埋めた JSON を scratchpad に書く
2. `py -3 -I <cli> add <file>`（上書きは `--replace`）→ `OK` を確認。`NG` は理由に従い直す
3. `py -3 -I <cli> list` で一覧に出て NG 印が無いことを確認
4. 報告: 登録した id・カテゴリ・起動方法の要点。ランチャーの画面は約 2 秒で自動反映

## 注意

- トークン・パスワード等の秘密は `env` に書かない。ツール側の .env 等に任せる
- 登録の取り消しは `remove <id>`（`~/.ai-launcher/removed/` へ移る。削除しない）
