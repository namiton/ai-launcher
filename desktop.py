"""AI Launcher desktop app: runs the launcher server in-process and shows it in a native window.

Build with build.ps1 (PyInstaller). Run from source with:
    .venv-build\\Scripts\\python.exe desktop.py
"""
from __future__ import annotations

import json
import socket
import sys
import threading
import urllib.request

import webview

import launcher

PORT_RANGE = range(launcher.DEFAULT_PORT, launcher.DEFAULT_PORT + 10)


def existing_launcher(port: int) -> bool:
    """True if an AI Launcher already answers on this port."""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/settings", timeout=0.5) as res:  # noqa: S310 — localhost
            return "version" in json.loads(res.read())
    except (OSError, ValueError):
        return False


def port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False


class Api:
    """Exposed to the page as window.pywebview.api."""

    def pick(self, kind: str = "file", start: str = "") -> str:
        dialog = webview.FileDialog.FOLDER if kind == "folder" else webview.FileDialog.OPEN
        window = webview.windows[0] if webview.windows else None
        if window is None:
            return ""
        result = window.create_file_dialog(dialog, directory=start or "")
        if not result:
            return ""
        return result[0] if isinstance(result, (list, tuple)) else str(result)


def main() -> None:
    minimized = "--minimized" in sys.argv[1:]
    httpd = None
    port = None
    for p in PORT_RANGE:
        if existing_launcher(p):
            port = p  # attach a window to the running launcher
            break
        if port_free(p):
            httpd = launcher.make_server(p)
            threading.Thread(target=httpd.serve_forever, daemon=True).start()
            port = p
            break
    if port is None:
        raise SystemExit("No free port for AI Launcher")

    settings = launcher.load_settings()
    dark = settings["theme"] == "dark" or (settings["theme"] == "system" and _system_dark())
    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
    webview.create_window(
        "AI Launcher", f"http://127.0.0.1:{port}/",
        width=1280, height=800, min_size=(720, 480),
        background_color="#0c0d0f" if dark else "#e9ebee",
        js_api=Api(),
        minimized=minimized,
    )
    storage = launcher.HOME / "webview"
    storage.mkdir(parents=True, exist_ok=True)
    try:
        webview.start(private_mode=False, storage_path=str(storage))
    finally:
        if httpd is not None:
            httpd.shutdown()


def _system_dark() -> bool:
    if not launcher.IS_WINDOWS:
        return False
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
            return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
    except OSError:
        return False


if __name__ == "__main__":
    main()
