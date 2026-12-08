# Registering a tool

AI Launcher reads one JSON file per tool from the registry folder:

- Windows: `%USERPROFILE%\.ai-launcher\apps\<id>.json`
- macOS / Linux: `~/.ai-launcher/apps/<id>.json`
- Override the base folder with the `AI_LAUNCHER_HOME` environment variable.

The launcher picks up changes on its next refresh (every 2 s). No restart needed.

## Register from the launcher window

**追加** in the toolbar opens a form. Each row's **…** menu has **編集** (edit) and **一覧から削除** (remove from list). The form writes the same JSON as below. The id is made from the name (or from the command's file name when the name has no ASCII letters), with `-2`, `-3`… added when taken. Editing keeps the id and any field the form does not show (`env`, `tags`, `open_on_start`). Removing moves the file to `removed\` and is refused while the tool is running from the launcher.

In the desktop build, **参照** opens a file or folder dialog. Picking a file fills the command (`.bat` / `.cmd` → `cmd /c`, `.ps1` → `powershell … -File`), and fills the name, working folder and type when they are still empty. In the browser, paste paths instead.

Saving from the window, `add`, and the save API also check that the command exists: the program (a path, a file in `cwd`, or a name on `PATH`) and any script argument (`.bat`, `.ps1`, `.py`, `.js`… not starting with `-`). Each save that changes an entry, and `add --replace`, first copies the previous file to `~/.ai-launcher/history/<id>-<time>.json`.

The command field is one line: arguments are split at spaces, and a part in double quotes stays one argument.

The form's コマンド block holds the default command (the first row, saved as `command`) and the presets below it (saved as `presets`); プリセットを追加 copies the first row's command into a new row. The first row's name is 標準 unless renamed (saved as `default_name`; leaving it 標準 or blank saves nothing). Each row's **編集…** opens a wide editor that shows the command one option per line (a new line starts at each argument beginning with `-`). Line breaks there count as spaces, and OK writes the command back on one line.

HTTP API (localhost only, header `X-AI-Launcher: 1` required; an `Origin` other than the launcher's own `http://127.0.0.1:<port>` / `http://localhost:<port>` is rejected):

| Method | Path | Body |
|---|---|---|
| GET | `/api/apps/<id>/entry` | — returns the stored JSON |
| POST | `/api/apps` | entry without `id` (or with one) |
| POST | `/api/apps/<id>/save` | fields to change; blank `url` / `port` / `description` / `vram_gb` remove the field |
| POST | `/api/apps/<id>/remove` | — |

## Register from the command line

```powershell
py -3 -I <install_dir>\launcher.py add entry.json            # validate and register
py -3 -I <install_dir>\launcher.py add entry.json --replace  # overwrite an existing id
py -3 -I <install_dir>\launcher.py list                      # show registered tools (NG = invalid)
py -3 -I <install_dir>\launcher.py validate                  # check every entry
py -3 -I <install_dir>\launcher.py remove <id>               # moves the file to removed\
py -3 -I <install_dir>\launcher.py schema                    # field list and categories as JSON
```

`<install_dir>` is written to `~/.ai-launcher/launcher.json` (`cli` key) each time the launcher starts.

## Fields

| Field | Required | Notes |
|---|---|---|
| `id` | yes | `a-z0-9._-`, max 64 chars. Also the file name. |
| `name` | yes | Display name. |
| `category` | yes | `text` / `image` / `video` / `voice` / `music` / `3d` / `other`, or one added in `categories.json`. |
| `kind` | yes | `server`, `app`, or `terminal` (see below). |
| `cwd` | yes | Absolute path of the working folder. Must exist. |
| `command` | server, app | Array of strings. Not a shell string. |
| `url` | no | Web UI of a `server`. Opened in the browser once the port answers. |
| `port` | no | Port the `server` listens on. Used to tell whether it is running (also when started outside the launcher). |
| `description` | no | One or two lines. |
| `vram_gb` | no | Approximate GPU memory use. The launcher warns before starting (for every kind, `terminal` included) if free VRAM is lower. |
| `env` | no | Extra environment variables, string to string. |
| `open_on_start` | no | `false` to not open `url` automatically. Default `true`. |
| `tags` | no | Array of strings. |
| `models_dir` | no | Folder with `.gguf` models to choose at start. Must exist. |
| `model_arg` | no | Argument that takes the model path. Default `-m`. |
| `presets` | no | Other commands to choose at start: `[{"name": "128K", "command": ["…"]}]`. Names must be unique; each command is checked like `command`. `command` stays the default (shown as 標準, or as `default_name`). |
| `default_name` | no | Name shown for `command` among the presets. Default 標準 (Default in English). Must differ from every preset name. |

### presets and models

The row gets a switch next to 起動 with two groups: presets (標準 or `default_name`, then each preset) and, when `models_dir` is set, models (指定しない + each `.gguf` found up to 3 folders deep; folders starting with `.` or `_`, `mmproj` files and the 2nd+ parts of split files are skipped). Picking an item only changes the choice; 起動 starts with it. The choice and what the last start used are kept in `~/.ai-launcher/selection.json`.

A chosen model is passed as `<model_arg> <absolute path>` (default `-m`): the value after `model_arg` is replaced when the command already has it, otherwise both are appended. llama-server takes the last `-m`, so a wrapper script that forwards its arguments (`@args` in PowerShell) works too. Only files listed from `models_dir` are accepted.

`POST /api/apps/<id>/start` and `POST /api/apps/<id>/select` take `{"preset": "<name>", "model": "<path relative to models_dir>"}`; `""` or no body means the default. `GET /api/apps/<id>/models` lists the models.

```json
"command": ["llama-server.exe", "-m", "model.gguf", "-c", "32768"],
"presets": [
  {"name": "128K", "command": ["llama-server.exe", "-m", "model.gguf", "-c", "131072"]}
]
```

### kind

- `server` — a long-running process with a web UI (Gradio, llama-server, ComfyUI…). Output goes to `~/.ai-launcher/logs/<id>.log`. Give `port` and `url`.
- `app` — a desktop program with its own window. Started detached.
- `terminal` — a command-line tool that needs arguments each time. The button opens a terminal in `cwd`; if `command` is given it runs first (e.g. activating a venv).

### command on Windows

- `.bat` / `.cmd`: `["cmd", "/c", "run.bat"]`
- `.ps1`: `["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "start.ps1"]`
- `.exe`: `["C:/path/to/tool.exe", "--flag"]`
- Python in a venv: `["C:/path/.venv/Scripts/python.exe", "app.py"]`

Relative paths in `command` resolve against `cwd`.

### Commands that are refused

An entry with one of these is invalid: it cannot be saved or added, and an entry edited by hand shows as an error and does not start.

- Inline code instead of a program or script file: `cmd /c` / `/k` not followed by a `.bat` / `.cmd` file, `&` `|` `<` `>` `^` in a `cmd` command or in the arguments of a `.bat` / `.cmd` file run directly (Windows passes those through cmd.exe), PowerShell without `-File <script>.ps1` (`-Command`, `-EncodedCommand`, a bare command), `python -c`, `node` / `bun` / `deno` `-e` / `--eval` / `-p` / `eval`, `bash` / `sh` / `zsh -c`, and `wsl` with arguments.
- Programs that delete files or change the system: `del`, `erase`, `rd`, `rmdir`, `rm`, `Remove-Item`, `ri`, `format`, `diskpart`, `cipher`, `sdelete`, `reg`, `regedit`, `shutdown`, `bcdedit`, `vssadmin`, `wbadmin`, `takeown`, `icacls`, `mshta`, `dd`, `mkfs`.

This catches mistakes, not a determined attacker: what a `.bat` / `.ps1` file does is not inspected. For `terminal` entries the command is passed to PowerShell with every part as a literal string, so arguments are never run as code.

## Example

```json
{
  "id": "irodori-tts",
  "name": "Irodori-TTS",
  "category": "voice",
  "kind": "server",
  "description": "Japanese anime-style TTS and voice design (Gradio)",
  "cwd": "C:/AI/Irodori-TTS",
  "command": ["cmd", "/c", "run_anime.bat"],
  "port": 7861,
  "url": "http://127.0.0.1:7861",
  "vram_gb": 5
}
```

## Categories

Create `~/.ai-launcher/categories.json` to change or add categories. It replaces the default list, so include every category you use:

```json
[
  {"id": "text", "name": "文章"},
  {"id": "image", "name": "画像"},
  {"id": "voice", "name": "音声"},
  {"id": "music", "name": "音楽"},
  {"id": "agent", "name": "エージェント", "icon": "other"},
  {"id": "other", "name": "その他"}
]
```

`icon` picks the sidebar icon: `text` / `image` / `video` / `voice` / `music` / `3d` / `other`. When omitted, the category id is used, and unknown ids fall back to `other`.
