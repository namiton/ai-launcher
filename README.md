# AI Launcher

日本語 | [English](README.en.md)

![AI Launcher の画面](docs/images/screenshot-ja.png)

ローカルに入れた AI ツール（LLM サーバー、TTS、音楽生成、画像生成、デスクトップアプリなど）を、ジャンル別に並べてボタン 1 つで起動するランチャー。

- Python の標準ライブラリだけで動く。追加のインストールは要らない
- Web 画面を持つツールは、起動が済むとブラウザーで開く。ログも画面で見られる
- NVIDIA GPU があれば GPU メモリの使用量を表示し、空きが足りない時は起動前に確認する
- ツールの登録は 1 ツール = 1 JSON。Claude Code や Codex に「導入したら登録して」と任せられる

## 必要なもの

- Python 3（3.13 で動作確認）
- Windows / macOS / Linux。exe 版とサインイン時の起動は Windows だけ

## 起動

```powershell
git clone https://github.com/namiton/ai-launcher.git
Set-Location ai-launcher
py -3 -I launcher.py serve --open
```

ブラウザーで `http://127.0.0.1:47800` が開く。Windows では `start.bat` をダブルクリックしても同じ。macOS / Linux では `python3 -I launcher.py serve --open`。

### デスクトップアプリ（Windows）

[Releases](https://github.com/namiton/ai-launcher/releases) から `AI.Launcher.exe` をダウンロードして起動すると、専用のウィンドウで開く。

自分で exe を作る時は次を実行する。初回は `.venv-build` を作り、pywebview と PyInstaller を入れる。

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1
```

`dist\AI Launcher.exe` ができる。ウィンドウを閉じるとランチャーは止まるが、起動したツールは動き続け、次に開いた時に引き継ぐ。

## 使い方

1. 右上の「追加」でツールを登録する。名前・種類・作業フォルダー・コマンドを入れて保存する
   - 種類: `server`（Web 画面のあるサーバー）・`app`（デスクトップアプリ）・`terminal`（ターミナルで使うツール）
   - Web 画面のあるツールは、ポートと URL も入れる
2. 一覧の「起動」で起動する。実行中のツールは「停止」「開く」「ログ」が使える
3. 登録済みのツールは、行の「…」から「編集」「一覧から削除」ができる。一覧から削除しても、ツールのファイルは消えない

### プリセットとモデル

- フォームの「コマンド」欄で「プリセットを追加」を押すと、引数の違うコマンドを足せる。起動ボタンの横の切替で選んで起動する
- 長いコマンドは「編集…」で広い画面を開き、オプションごとに 1 行ずつ並べて直せる
- llama-server などは「モデルフォルダー」を指定すると、その中の GGUF も同じ切替から選べる

### コマンドラインから登録する

```powershell
py -3 -I launcher.py add my-tool.json
```

登録ファイルの形式は [docs/registering.md](docs/registering.md)。AI エージェントに登録させる時は [AGENTS.md](AGENTS.md) と `skills/ai-launcher-register/` を使う。

## 設定

左下の「設定」で変える。

- 言語: 日本語 / English / システムに合わせる
- カラーテーマ: ライト / ダーク / システムに合わせる
- サインイン時に起動（Windows）
- アップデート: 更新元に `namiton/ai-launcher` を入れると、新しいリリースが出た時に「更新」で入れ替えられる

## データの置き場所

登録内容・設定・ログは `~/.ai-launcher/`（Windows では `%USERPROFILE%\.ai-launcher\`）に置く。このリポジトリには入らない。場所は環境変数 `AI_LAUNCHER_HOME` で変えられる。

## セキュリティ

- 127.0.0.1 でだけ待ち受ける。同じ PC の他のユーザーや WSL など、信頼できない相手が 127.0.0.1 に届く環境は想定していない
- 起動できるのは登録済みのコマンドだけ。`cmd /c` に直接書いた命令や、削除・システム変更を行うコマンドは登録できない（一覧は [docs/registering.md](docs/registering.md)）
- 登録したスクリプトの中身までは確かめない。信頼できるツールだけを登録する

## ライセンス

[MIT License](LICENSE)。アイコンは [Lucide](https://lucide.dev)（ISC License）。詳しくは [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
