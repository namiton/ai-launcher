# AGENTS.md

Notes for coding agents (Claude Code, Codex, …) working with AI Launcher.

## Registering a tool you just installed

If you installed or set up a local AI tool for the user, register it so it gets a launch button:

1. Read `~/.ai-launcher/launcher.json` for the `cli` path.
2. Follow `docs/registering.md` to write the entry, then run `py -3 -I <cli> add <entry.json>` (`python3 -I` outside Windows).
3. Run `py -3 -I <cli> list` and confirm the entry has no `NG` mark.

The same procedure is packaged as a skill in `skills/ai-launcher-register/` (copy it into `~/.claude/skills/` or `~/.codex/skills/`).

## Working on the launcher itself

- `launcher.py` — HTTP server and CLI. Standard library only; keep it that way.
- `static/` — the page (plain HTML/CSS/JS, no build step).
- `DESIGN.md` — the UI design source of truth. Use its tokens; don't invent colors or spacing.
- The server binds to 127.0.0.1 only. POST endpoints require the `X-AI-Launcher: 1` header and a localhost `Host`; keep both checks.
- Registry data lives outside the repo in `~/.ai-launcher/`. Never commit personal entries.
- UI text: add every string to both `ja` and `en` in `STR` (static/app.js); server/CLI messages go in `MSG` (launcher.py).
- Releases: bump `VERSION`, then tag `v<VERSION>` and publish a GitHub Release. The updater compares the latest release tag with `VERSION`.
- The updater only writes inside the install folder and only after the user presses 更新. Keep the path checks in `apply_update`.
