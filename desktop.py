"""AI Launcher desktop app: runs the launcher server in-process and shows it in a native window.

Build with build.ps1 (PyInstaller). Run from source with:
    .venv-build\\Scripts\\python.exe desktop.py
"""
from __future__ import annotations

import errno
import sys
import threading
from typing import Final

import webview

import launcher

PORT_RANGE: Final = range(launcher.DEFAULT_PORT, launcher.DEFAULT_PORT + 10)


def _start_server() -> launcher.LauncherServer:
    """Bind before showing a window with a native bridge."""
    for port in PORT_RANGE:
        try:
            server = launcher.make_server(port)
        except OSError as error:
            # Windows may report access denied when an exclusive socket owns the port.
            if error.errno != errno.EADDRINUSE and getattr(error, "winerror", None) != 10013:
                raise
            continue

        threading.Thread(target=server.serve_forever, daemon=True).start()
        return server

    raise SystemExit(launcher.t("no_free_port"))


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
    """Open the desktop window against the launcher server it owns."""
    launcher.recover_update_on_start()
    minimized = "--minimized" in sys.argv[1:]
    settings = launcher.load_settings()
    is_dark = settings["theme"] == "dark" or (settings["theme"] == "system" and _system_dark())
    webview.settings["OPEN_EXTERNAL_LINKS_IN_BROWSER"] = True
    storage = launcher.HOME / "webview"
    storage.mkdir(parents=True, exist_ok=True)
    with _start_server() as server:
        try:
            webview.create_window(
                "AI Launcher",
                server.session_url(),
                width=1280,
                height=800,
                min_size=(720, 480),
                background_color=("#0c0d0f" if is_dark else "#e9ebee"),
                js_api=Api(),
                minimized=minimized,
            )
            webview.start(private_mode=False, storage_path=str(storage))
        finally:
            server.shutdown()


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
