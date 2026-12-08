# AI Launcher

[日本語](README.md) | English

![AI Launcher main window](docs/images/screenshot-en.png)

A launcher for the AI tools on your own PC (LLM servers, TTS, music and image generators, desktop apps…). Tools are grouped by category and each starts with one button.

- Runs on the Python standard library alone. Nothing else to install.
- Tools with a web UI open in your browser once they are up. Logs can be viewed from the launcher.
- With an NVIDIA GPU, GPU memory use is shown, and the launcher asks before starting a tool when free memory looks too low.
- One JSON file per tool. You can ask Claude Code or Codex to "register it in the launcher" after installing a tool.

## Requirements

- Python 3 (tested with 3.13)
- Windows, macOS or Linux. The exe build and "Start at sign-in" are Windows only.

## Getting started

```powershell
git clone https://github.com/namiton/ai-launcher.git
Set-Location ai-launcher
py -3 -I launcher.py serve --open
```

This opens an authenticated tab in your browser. On Windows, double-clicking `start.bat` does the same. On macOS / Linux, run `python3 -I launcher.py serve --open`. If you omit `--open`, open the private URL printed in the terminal for this run. Keep that URL private.

### Desktop app (Windows)

Download `AI.Launcher.exe` from [Releases](https://github.com/namiton/ai-launcher/releases) and run it. It opens the launcher in its own window.

To build the exe yourself (the first run creates `.venv-build` and installs pywebview and PyInstaller):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\build.ps1
```

The output is `dist\AI Launcher.exe`. Closing the window stops the launcher, but tools you started keep running and are picked up again the next time you open it.
To manage tools already running from an older launcher, close them from the tools themselves, then start them again with this launcher.

## Usage

1. Click **Add** at the top right to register a tool. Enter its name, kind, working folder and command, then save.
   - Kind: `server` (a server with a web UI), `app` (a desktop app) or `terminal` (a command-line tool).
   - For tools with a web UI, also enter the port and URL.
2. Click **Start** in the list. A running tool has **Stop**, **Open** and **Log** buttons.
3. Each row's **…** menu has **Edit** and **Remove from list**. Removing a tool from the list does not delete its files.

The UI follows your system language (Japanese or English); you can change it in Settings.

### Presets and models

- In the form's Command section, **Add preset** adds another command with different arguments. Pick it from **Start options** next to **Start**.
- **Edit…** opens a wide editor for long commands, with one option per line.
- For tools such as llama-server, set a **Model folder** to choose a GGUF file from the same menu.

### Register from the command line

```powershell
py -3 -I launcher.py add my-tool.json
```

The file format is in [docs/registering.md](docs/registering.md). For AI agents, see [AGENTS.md](AGENTS.md) and `skills/ai-launcher-register/`.

## Settings

Open **Settings** at the bottom left.

- Language: 日本語 / English / Use system setting
- Color theme: Light / Dark / Use system setting
- Start at sign-in (Windows)
- Updates: set the source to `namiton/ai-launcher` and the launcher checks for new releases. Press **Update** to install one.
  - Source installations apply the commit for the release shown in Settings. Check again if the update source, tag, or commit has changed.
  - Git installations need their Git metadata inside the install folder and a clean set of tracked files. ZIP installations validate the extracted files before applying them. A copy of the previous installation is saved in `backups/` in the launcher data folder.
  - If the launcher is stopped while applying a ZIP update, the next launch restores the previous files before opening. The launcher moves update working files to `ToDelete/` in the install folder once the transaction is resolved.

## Where data is stored

Registered tools, settings and logs are kept in `~/.ai-launcher/` (`%USERPROFILE%\.ai-launcher\` on Windows), outside this repository. Set the `AI_LAUNCHER_HOME` environment variable to use another folder.

## Security

- The launcher listens on `127.0.0.1` only. API reads and writes require a credential issued for the current run. After a restart, use the newly opened tab or the new URL printed in the terminal.
- The desktop window uses the server it starts itself.
- Command checks help catch some unsafe registrations. Registered tools run with your user permissions, so register only tools you trust. See [docs/registering.md](docs/registering.md) for what is checked.

## License

[MIT License](LICENSE). Icons are from [Lucide](https://lucide.dev) (ISC License). See [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
