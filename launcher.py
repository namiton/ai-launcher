"""AI Launcher — start local AI tools from one page.

Standard library only. Run `py -3 -I launcher.py serve --open` (Windows) or
`python3 -I launcher.py serve --open` to open an authenticated browser tab.
"""
from __future__ import annotations

import argparse
import ctypes
import errno
import hmac
import io
import json
import os
import re
import secrets
import shutil
import signal
import socket
import stat
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
import zipfile
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack, contextmanager
from datetime import datetime
from functools import lru_cache, wraps
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PureWindowsPath
from typing import Final, ParamSpec, TypeVar

if os.name == "nt":
    from ctypes import wintypes

    import msvcrt
else:
    import fcntl

FROZEN = bool(getattr(sys, "frozen", False))
# In a PyInstaller build the bundled files live in a temporary folder (_MEIPASS).
BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
APP_DIR = Path(sys.executable).resolve().parent if FROZEN else Path(__file__).resolve().parent
STATIC_DIR = BUNDLE_DIR / "static"
VERSION_FILE = BUNDLE_DIR / "VERSION"
HOME = Path(os.environ.get("AI_LAUNCHER_HOME", Path.home() / ".ai-launcher"))
APPS_DIR = HOME / "apps"
LOGS_DIR = HOME / "logs"
REMOVED_DIR = HOME / "removed"
HISTORY_DIR = HOME / "history"
LAST_PRESET_FILE = HOME / "last_preset.json"  # read once for migration
SELECTION_FILE = HOME / "selection.json"
BACKUPS_DIR = HOME / "backups"
STATE_FILE = HOME / "state.json"
CATEGORIES_FILE = HOME / "categories.json"
SETTINGS_FILE = HOME / "settings.json"
INFO_FILE = HOME / "launcher.json"
DEFAULT_PORT = 47800
MAX_REQUEST_BODY_BYTES: Final = 64 * 1024
REQUEST_TIMEOUT_SECONDS: Final = 10
IS_WINDOWS = os.name == "nt"
NO_WINDOW = subprocess.CREATE_NO_WINDOW if IS_WINDOWS else 0

KINDS = ("server", "app", "terminal")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
REPO_RE = re.compile(r"^[A-Za-z0-9-]{1,39}/[A-Za-z0-9._-]{1,100}$")
LANGS = ("ja", "en")
THEMES = ("system", "light", "dark")
DEFAULT_SETTINGS = {"language": "system", "theme": "system", "update_repo": "", "update_auto_check": True}
UPDATE_MAX_BYTES: Final = 50 * 1024 * 1024
UPDATE_MAX_EXPANDED_BYTES: Final = 200 * 1024 * 1024
UPDATE_MAX_MEMBERS: Final = 10_000
UPDATE_LOCK_NAME: Final = ".ai-launcher-update.lock"
UPDATE_TRANSACTION_NAME: Final = ".ai-launcher-update"
UPDATE_REQUIRED_FILES: Final = ("VERSION", "launcher.py", "static/index.html", "static/app.js")

DEFAULT_CATEGORIES = [
    {"id": "text", "name": {"ja": "文章", "en": "Text"}},
    {"id": "image", "name": {"ja": "画像", "en": "Image"}},
    {"id": "video", "name": {"ja": "動画", "en": "Video"}},
    {"id": "voice", "name": {"ja": "音声", "en": "Voice"}},
    {"id": "music", "name": {"ja": "音楽", "en": "Music"}},
    {"id": "3d", "name": {"ja": "3D", "en": "3D"}},
    {"id": "other", "name": {"ja": "その他", "en": "Other"}},
]

# ---------- messages ----------

MSG = {
    "ja": {
        "not_object": "JSON のオブジェクトではありません",
        "missing": "{key} がありません",
        "bad_id": "id は英小文字・数字・._- で 64 文字まで",
        "bad_category": "category '{cat}' は未定義（{known}）",
        "bad_kind": "kind は {kinds} のいずれか",
        "bad_command": "command は文字列の配列",
        "no_cwd": "cwd のフォルダーがありません: {cwd}",
        "bad_port": "port は 1〜65535 の整数",
        "bad_url": "url は http:// か https:// で始まる文字列",
        "bad_vram": "vram_gb は数値",
        "bad_env": "env は文字列→文字列のオブジェクト",
        "bad_json": "JSON を読めません: {err}",
        "invalid_entry": "登録内容に誤りがあります",
        "invalid_entry_detail": "登録内容に誤りがあります: {detail}",
        "cannot_start": "起動できません: {err}",
        "exited": "終了しました（コード {code}）",
        "not_ours": "このランチャーから起動していないため停止できません",
        "not_registered": "登録されていません",
        "bad_settings": "設定の値が正しくありません: {key}",
        "no_repo": "更新元のリポジトリが設定されていません",
        "bad_repo": "リポジトリは owner/repo の形で指定してください",
        "no_release": "{repo} にリリースがありません",
        "repo_not_found": "{repo} が見つかりません",
        "network": "GitHub に接続できません: {err}",
        "too_large": "更新ファイルが大きすぎます",
        "bad_archive": "更新ファイルの中身が正しくありません",
        "git_failed": "git pull に失敗しました: {err}",
        "up_to_date": "最新の版です",
        "id_exists": "id '{id}' はすでに使われています",
        "no_program": "コマンドが見つかりません: {path}",
        "no_file": "ファイルが見つかりません: {path}",
        "bad_presets": "presets は name と command を持つオブジェクトの配列",
        "dup_preset": "プリセット名が重複しています: {name}",
        "bad_default_name": "default_name は空でない文字列",
        "no_preset": "プリセットがありません: {name}",
        "no_model": "モデルフォルダーにないモデルです: {name}",
        "no_models_dir": "モデルフォルダーがありません: {path}",
        "bad_model_arg": "model_arg は - で始まる 32 文字までの文字列",
        "blocked_program": "削除やシステム変更を行うコマンドは登録できません: {name}",
        "inline_code": "命令を直接書いたコマンドは登録できません。登録できるのはプログラムかスクリプトファイルの実行だけです",
        "running_cannot_remove": "実行中のため一覧から削除できません",
        # CLI
        "cli_serve": "ランチャーの画面を起動",
        "cli_open": "起動後にブラウザーで開く",
        "private_url": "この起動中だけ有効な URL（共有しないでください）: {url}",
        "bad_content_length": "リクエスト本文の長さが不正です",
        "request_too_large": "リクエスト本文が大きすぎます",
        "request_incomplete": "リクエスト本文が途中で終わりました",
        "request_timeout": "リクエスト本文の受信がタイムアウトしました",
        "request_object_expected": "リクエスト本文は JSON オブジェクトで指定してください",
        "no_free_port": "AI Launcher 用の空きポートがありません",
        "update_changed": "更新元またはリリースが変わりました。もう一度確認してください",
        "update_version_mismatch": "配布物の VERSION が確認済みのリリースと一致しません",
        "update_dirty_checkout": "追跡中のファイルに変更があります。変更を保存してから更新してください",
        "update_external_git_dir": "インストール先の外に Git の管理領域があるため、ここからは更新できません",
        "bad_release": "GitHub のリリース情報またはコミットを確認できません",
        "cannot_stop": "ツールを停止できません: {err}",
        "process_identity_unavailable": "起動したプロセスの開始時刻を確認できません",
        "update_recovery_failed": "中断した更新を処理できません。作業記録: {path}（{error}）",
        "update_recovered": "中断した更新を復元しました。ランチャーを再起動します",
        "cli_add": "ツールを登録（JSON ファイル、- で標準入力）",
        "cli_remove": "登録を外す（removed/ へ移す）",
        "cli_list": "登録済みのツール",
        "cli_validate": "登録内容を検査",
        "cli_schema": "登録項目の説明とカテゴリ",
        "cli_exists": "id '{id}' は登録済み（上書きは --replace）",
        "cli_not_registered": "id '{id}' は登録されていません",
        "cli_moved": "{dest} へ移しました",
    },
    "en": {
        "not_object": "Not a JSON object",
        "missing": "{key} is missing",
        "bad_id": "id must be lowercase letters, digits and ._-, up to 64 characters",
        "bad_category": "category '{cat}' is not defined ({known})",
        "bad_kind": "kind must be one of {kinds}",
        "bad_command": "command must be an array of strings",
        "no_cwd": "cwd folder not found: {cwd}",
        "bad_port": "port must be an integer from 1 to 65535",
        "bad_url": "url must start with http:// or https://",
        "bad_vram": "vram_gb must be a number",
        "bad_env": "env must map strings to strings",
        "bad_json": "Cannot read JSON: {err}",
        "invalid_entry": "The entry has errors",
        "invalid_entry_detail": "The entry has errors: {detail}",
        "cannot_start": "Cannot start: {err}",
        "exited": "Exited (code {code})",
        "not_ours": "Not started from this launcher, so it cannot be stopped here",
        "not_registered": "Not registered",
        "bad_settings": "Invalid setting: {key}",
        "no_repo": "No update repository is set",
        "bad_repo": "Use the form owner/repo",
        "no_release": "{repo} has no releases",
        "repo_not_found": "{repo} was not found",
        "network": "Cannot reach GitHub: {err}",
        "too_large": "The update file is too large",
        "bad_archive": "The update file is not valid",
        "git_failed": "git pull failed: {err}",
        "up_to_date": "Up to date",
        "id_exists": "id '{id}' is already in use",
        "no_program": "Command not found: {path}",
        "no_file": "File not found: {path}",
        "bad_presets": "presets must be an array of objects with name and command",
        "dup_preset": "Duplicate preset name: {name}",
        "bad_default_name": "default_name must be a non-empty string",
        "no_preset": "No such preset: {name}",
        "no_model": "Not a model in the model folder: {name}",
        "no_models_dir": "Model folder not found: {path}",
        "bad_model_arg": "model_arg must start with - and be at most 32 characters",
        "blocked_program": "Commands that delete files or change the system cannot be registered: {name}",
        "inline_code": "Inline commands cannot be registered. Only programs and script files can be run",
        "running_cannot_remove": "Cannot remove while running",
        "cli_serve": "Start the launcher UI",
        "cli_open": "Open in the browser after starting",
        "private_url": "Private URL for this run only (do not share): {url}",
        "bad_content_length": "Invalid request body length",
        "request_too_large": "Request body is too large",
        "request_incomplete": "Request body is incomplete",
        "request_timeout": "Timed out while reading the request body",
        "request_object_expected": "Request body must be a JSON object",
        "no_free_port": "No free port for AI Launcher",
        "update_changed": "The update source or release changed. Check for updates again.",
        "update_version_mismatch": "The package VERSION does not match the checked release",
        "update_dirty_checkout": "Tracked files have changes. Save them before updating.",
        "update_external_git_dir": "This checkout keeps its Git metadata outside the installation.",
        "bad_release": "Could not verify the GitHub release information or commit",
        "cannot_stop": "Could not stop the tool: {err}",
        "process_identity_unavailable": "Could not identify when the tool process started",
        "update_recovery_failed": "Could not recover the interrupted update. Transaction: {path} ({error})",
        "update_recovered": "The interrupted update was rolled back. Restarting the launcher.",
        "cli_add": "Register a tool (JSON file, - for stdin)",
        "cli_remove": "Unregister a tool (moves it to removed/)",
        "cli_list": "List registered tools",
        "cli_validate": "Validate entries",
        "cli_schema": "Field reference and categories",
        "cli_exists": "id '{id}' is already registered (use --replace to overwrite)",
        "cli_not_registered": "id '{id}' is not registered",
        "cli_moved": "Moved to {dest}",
    },
}

SCHEMA = {
    "id": "required. a-z0-9._-, max 64. Also the file name",
    "name": "required. Display name",
    "category": "required. A category id (text / image / video / voice / music / 3d / other, or one from categories.json)",
    "kind": "required. server = long-running process with a web UI / app = desktop program / terminal = CLI tool (opens a terminal in cwd)",
    "command": "required for server and app. Array of strings. .bat: [\"cmd\", \"/c\", \"run.bat\"], .ps1: [\"powershell\", \"-NoProfile\", \"-ExecutionPolicy\", \"Bypass\", \"-File\", \"start.ps1\"]",
    "cwd": "required. Absolute path of the working folder",
    "url": "optional. Web UI of a server; opened once the port answers",
    "port": "optional. Port the server listens on; used to detect running state",
    "description": "optional. One or two lines",
    "vram_gb": "optional. Approximate GPU memory use in GB",
    "env": "optional. Extra environment variables (string to string)",
    "open_on_start": "optional. false to not open url automatically (default true)",
    "tags": "optional. Array of strings",
    "presets": "optional. Alternative commands chosen at start: [{\"name\": \"128K\", \"command\": [...]}]. command stays the default",
    "default_name": "optional. Name of command among the presets (default 標準 / Default). Must differ from every preset name",
    "models_dir": "optional. Folder with .gguf models to choose at start (server)",
    "model_arg": "optional. Argument that takes the model path (default -m). Replaced when present in the command, appended otherwise",
}

_lang_override = threading.local()


def system_language() -> str:
    if IS_WINDOWS:
        try:
            import ctypes
            return "ja" if (ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF) == 0x11 else "en"
        except (AttributeError, OSError):
            pass
    lang = os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or ""
    return "ja" if lang.lower().startswith("ja") else "en"


def current_language() -> str:
    forced = getattr(_lang_override, "value", None)
    if forced in LANGS:
        return forced
    lang = load_settings()["language"]
    return lang if lang in LANGS else system_language()


def t(msg_id: str, /, **kw) -> str:
    table = MSG.get(current_language(), MSG["en"])
    return table.get(msg_id, MSG["en"].get(msg_id, msg_id)).format(**kw)


_storage_thread_lock = threading.RLock()
_storage_thread = threading.local()
_Parameters = ParamSpec("_Parameters")
_Result = TypeVar("_Result")
_errors: dict[str, tuple[str, dict]] = {}
_update_cache: dict = {}


# ---------- storage ----------

@contextmanager
def _file_lock(path: Path) -> Iterator[None]:
    """Hold an OS lock on a stable file shared by cooperating processes."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as lock_file:
        if IS_WINDOWS:
            lock_file.seek(0)
            msvcrt.locking(lock_file.fileno(), msvcrt.LK_LOCK, 1)
        else:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)

        # Closing the handle releases the lock, including on process exit.
        yield


@contextmanager
def _storage_lock() -> Iterator[None]:
    """Serialize complete storage transactions across threads and processes."""
    with _storage_thread_lock:
        if getattr(_storage_thread, "locked", False):
            yield
            return

        with _file_lock(HOME / ".storage.lock"):
            _storage_thread.locked = True
            try:
                yield
            finally:
                _storage_thread.locked = False


def _storage_write(operation: Callable[_Parameters, _Result]) -> Callable[_Parameters, _Result]:
    """Keep a read-modify-write operation inside one storage transaction."""
    @wraps(operation)
    def run(*args: _Parameters.args, **kwargs: _Parameters.kwargs) -> _Result:
        with _storage_lock():
            return operation(*args, **kwargs)

    return run


def _replace_file(source: Path, destination: Path) -> None:
    """Replace a file atomically, allowing Windows readers time to close it."""
    for attempt in range(5):
        try:
            os.replace(source, destination)
            return
        except PermissionError as error:
            if attempt == 4 or getattr(error, "winerror", None) not in (5, 32):
                raise
            time.sleep(0.05)


def _write_json(path: Path, data: dict, *, trailing_newline: bool = False, durable: bool = False) -> None:
    """Publish a complete JSON document without truncating the previous file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, indent=2)
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=path.parent,
        prefix=f".{path.name}-",
        suffix=".tmp",
        delete=False,
    ) as temporary:
        temporary.write(text + ("\n" if trailing_newline else ""))
        if durable:
            temporary.flush()
            os.fsync(temporary.fileno())

    _replace_file(Path(temporary.name), path)


def ensure_home() -> None:
    for d in (APPS_DIR, LOGS_DIR):
        d.mkdir(parents=True, exist_ok=True)


def read_version() -> str:
    try:
        return VERSION_FILE.read_text(encoding="utf-8").strip() or "0.0.0"
    except OSError:
        return "0.0.0"


def load_settings() -> dict:
    data = {}
    try:
        data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        pass
    out = dict(DEFAULT_SETTINGS)
    if isinstance(data, dict):
        out.update({k: v for k, v in data.items() if k in DEFAULT_SETTINGS})
    return out


@_storage_write
def save_settings(patch: dict) -> dict:
    s = load_settings()
    for key, value in patch.items():
        if key not in DEFAULT_SETTINGS:
            raise ValueError(t("bad_settings", key=key))
        if key == "language" and value not in ("system", *LANGS):
            raise ValueError(t("bad_settings", key=key))
        if key == "theme" and value not in THEMES:
            raise ValueError(t("bad_settings", key=key))
        if key == "update_auto_check" and not isinstance(value, bool):
            raise ValueError(t("bad_settings", key=key))
        if key == "update_repo":
            value = (value or "").strip() if isinstance(value, str) else None
            if value is None or (value and not REPO_RE.match(value)):
                raise ValueError(t("bad_repo"))
            if value != s["update_repo"]:
                _update_cache.clear()
        s[key] = value
    _write_json(SETTINGS_FILE, s)
    return s


def localize_name(name) -> str:
    if isinstance(name, dict):
        return name.get(current_language()) or name.get("en") or next(iter(name.values()), "")
    return str(name)


def load_categories() -> list[dict]:
    cats = DEFAULT_CATEGORIES
    if CATEGORIES_FILE.exists():
        try:
            data = json.loads(CATEGORIES_FILE.read_text(encoding="utf-8"))
            if isinstance(data, list) and all(isinstance(c, dict) and "id" in c and "name" in c for c in data):
                cats = data
        except (OSError, json.JSONDecodeError):
            pass
    return [{**c, "name": localize_name(c["name"])} for c in cats]


def validate_entry(entry: object, categories: list[dict] | None = None) -> list[str]:
    errs: list[str] = []
    if not isinstance(entry, dict):
        return [t("not_object")]
    cats = {c["id"] for c in (categories or load_categories())}
    for key in ("id", "name", "category", "kind", "cwd"):
        if not isinstance(entry.get(key), str) or not entry.get(key):
            errs.append(t("missing", key=key))
    if isinstance(entry.get("id"), str) and not ID_RE.match(entry["id"]):
        errs.append(t("bad_id"))
    if entry.get("category") and entry["category"] not in cats:
        errs.append(t("bad_category", cat=entry["category"], known=", ".join(sorted(cats))))
    kind = entry.get("kind")
    if kind and kind not in KINDS:
        errs.append(t("bad_kind", kinds=" / ".join(KINDS)))
    cmd = entry.get("command")
    if kind in ("server", "app"):
        if not (isinstance(cmd, list) and cmd and all(isinstance(c, str) for c in cmd)):
            errs.append(t("bad_command"))
    elif cmd is not None and not (isinstance(cmd, list) and all(isinstance(c, str) for c in cmd)):
        errs.append(t("bad_command"))
    errs.extend(check_safety(cmd))
    if "models_dir" in entry and not (isinstance(entry["models_dir"], str) and Path(entry["models_dir"]).is_dir()):
        errs.append(t("no_models_dir", path=entry["models_dir"]))
    if "model_arg" in entry and not (isinstance(entry["model_arg"], str) and re.fullmatch(r"-[A-Za-z0-9_-]{1,31}", entry["model_arg"])):
        errs.append(t("bad_model_arg"))
    default_name = entry.get("default_name")
    if "default_name" in entry and not (isinstance(default_name, str) and default_name.strip()):
        errs.append(t("bad_default_name"))
    presets = entry.get("presets")
    if presets is not None:
        if not isinstance(presets, list):
            errs.append(t("bad_presets"))
        else:
            names = {default_name} if isinstance(default_name, str) and default_name.strip() else set()
            for p in presets:
                if not (isinstance(p, dict) and isinstance(p.get("name"), str) and p["name"].strip()
                        and isinstance(p.get("command"), list) and p["command"]
                        and all(isinstance(c, str) for c in p["command"])):
                    errs.append(t("bad_presets"))
                    break
                if p["name"] in names:
                    errs.append(t("dup_preset", name=p["name"]))
                names.add(p["name"])
                errs.extend(check_safety(p["command"]))
    cwd = entry.get("cwd")
    if isinstance(cwd, str) and cwd and not Path(cwd).is_dir():
        errs.append(t("no_cwd", cwd=cwd))
    if "port" in entry and not (isinstance(entry["port"], int) and 0 < entry["port"] < 65536):
        errs.append(t("bad_port"))
    if "url" in entry and not (isinstance(entry["url"], str) and entry["url"].startswith(("http://", "https://"))):
        errs.append(t("bad_url"))
    if "vram_gb" in entry and not isinstance(entry["vram_gb"], (int, float)):
        errs.append(t("bad_vram"))
    if "env" in entry and not (isinstance(entry["env"], dict) and all(isinstance(k, str) and isinstance(v, str) for k, v in entry["env"].items())):
        errs.append(t("bad_env"))
    return errs


def load_apps() -> list[dict]:
    ensure_home()
    cats = load_categories()
    apps = []
    for f in sorted(APPS_DIR.glob("*.json")):
        try:
            entry = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            apps.append({"id": f.stem, "name": f.stem, "category": "other", "kind": "app", "invalid": [t("bad_json", err=e)]})
            continue
        errs = validate_entry(entry, cats)
        if isinstance(entry, dict):
            if errs:
                entry = {**{"id": f.stem, "name": f.stem, "category": "other", "kind": "app"}, **entry, "invalid": errs}
            apps.append(entry)
    return apps


def get_app(app_id: str) -> dict | None:
    return next((a for a in load_apps() if a.get("id") == app_id), None)


def entry_path(app_id: str) -> Path:
    if not ID_RE.match(app_id):
        raise ValueError(t("bad_id"))
    return APPS_DIR / f"{app_id}.json"


def read_entry(app_id: str) -> dict:
    try:
        data = json.loads(entry_path(app_id).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise LookupError(t("not_registered")) from None
    except json.JSONDecodeError as e:
        raise ValueError(t("bad_json", err=e)) from None
    if not isinstance(data, dict):
        raise ValueError(t("not_object"))
    return data


def _write_entry(entry: dict) -> None:
    ensure_home()
    _write_json(entry_path(entry["id"]), entry, trailing_newline=True)


def _new_id(entry: dict) -> str:
    base = ""
    for source in (entry.get("name"), Path((entry.get("command") or [""])[-1]).stem):
        base = re.sub(r"[^a-z0-9._-]+", "-", str(source or "").lower()).strip("-._")[:56]
        if base:
            break
    base = base or "tool"
    candidate, n = base, 2
    while (APPS_DIR / f"{candidate}.json").exists():
        candidate, n = f"{base}-{n}", n + 1
    return candidate


def _clean_entry(entry: dict) -> dict:
    """Drop empty optional fields that the UI sends as blanks."""
    out = {k: v for k, v in entry.items() if k not in ("status", "invalid")}
    for key in ("url", "description", "models_dir", "model_arg", "default_name"):
        if isinstance(out.get(key), str):
            out[key] = out[key].strip()
            if not out[key]:
                del out[key]
    for key in ("port", "vram_gb"):
        if out.get(key) in ("", None):
            out.pop(key, None)
    if out.get("command") == []:
        del out["command"]
    if out.get("presets") == []:
        del out["presets"]
    return out


@_storage_write
def create_entry(entry: dict) -> dict:
    entry = _clean_entry(entry)
    ensure_home()
    if not entry.get("id"):
        entry["id"] = _new_id(entry)
    errs = validate_entry(entry) or check_command(entry)
    if errs:
        raise ValueError(t("invalid_entry_detail", detail=" / ".join(errs)))
    if entry_path(entry["id"]).exists():
        raise ValueError(t("id_exists", id=entry["id"]))
    _write_entry(entry)
    return entry


@_storage_write
def update_entry(app_id: str, patch: dict) -> dict:
    current = read_entry(app_id)
    entry = _clean_entry({**current, **patch, "id": app_id})
    errs = validate_entry(entry) or check_command(entry)
    if errs:
        raise ValueError(t("invalid_entry_detail", detail=" / ".join(errs)))
    if entry != current:
        HISTORY_DIR.mkdir(parents=True, exist_ok=True)
        shutil.copy2(entry_path(app_id), HISTORY_DIR / f"{app_id}-{datetime.now():%Y%m%d-%H%M%S-%f}.json")
    _write_entry(entry)
    return entry


@_storage_write
def remove_entry(app_id: str) -> Path:
    src = entry_path(app_id)
    if not src.exists():
        raise LookupError(t("not_registered"))
    app = get_app(app_id)
    if app and not app.get("invalid") and tracked_pid(app_id):
        raise ValueError(t("running_cannot_remove"))
    REMOVED_DIR.mkdir(parents=True, exist_ok=True)
    dest = REMOVED_DIR / f"{app_id}-{datetime.now():%Y%m%d-%H%M%S-%f}.json"
    shutil.move(str(src), dest)
    return dest


def load_state() -> dict:
    try:
        state = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return (state if isinstance(state, dict) else {})


def save_state(state: dict) -> None:
    _write_json(STATE_FILE, state)


# ---------- processes ----------

@lru_cache(maxsize=1)
def _windows_kernel() -> ctypes.WinDLL:
    """Bind process APIs with pointer-sized Windows handles."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
    kernel.CloseHandle.restype = wintypes.BOOL
    kernel.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
    kernel.WaitForSingleObject.restype = wintypes.DWORD
    filetime_pointer = ctypes.POINTER(wintypes.FILETIME)
    kernel.GetProcessTimes.argtypes = (wintypes.HANDLE, *(filetime_pointer,) * 4)
    kernel.GetProcessTimes.restype = wintypes.BOOL
    return kernel


@contextmanager
def _windows_process(pid: int) -> Iterator[int | None]:
    """Hold the process object so its PID stays reserved while it is checked and stopped."""
    query_and_synchronize = 0x00101000  # SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION
    kernel = _windows_kernel()
    handle = kernel.OpenProcess(query_and_synchronize, False, pid)
    try:
        yield handle
    finally:
        if handle:
            kernel.CloseHandle(handle)


def _windows_process_started(handle: int | None) -> str | None:
    """Read the creation FILETIME of a live Windows process."""
    kernel = _windows_kernel()
    if not handle or kernel.WaitForSingleObject(handle, 0) != 0x102:  # WAIT_TIMEOUT
        return None

    created, exited, kernel_time, user_time = (wintypes.FILETIME() for _ in range(4))
    if not kernel.GetProcessTimes(
        handle,
        ctypes.byref(created),
        ctypes.byref(exited),
        ctypes.byref(kernel_time),
        ctypes.byref(user_time),
    ):
        return None
    return f"windows:{created.dwHighDateTime}:{created.dwLowDateTime}"


@lru_cache(maxsize=1)
def _linux_boot_id() -> str:
    """Scope Linux's boot-relative start ticks to a single boot."""
    return Path("/proc/sys/kernel/random/boot_id").read_text(encoding="ascii").strip()


def _linux_process_started(pid: int) -> str | None:
    """Read stat field 22 after the parenthesized command name."""
    try:
        process_stat = Path(f"/proc/{pid}/stat").read_bytes()
        fields = process_stat.rsplit(b")", 1)[1].split()
        boot_id = _linux_boot_id()
        if boot_id and fields[0] not in (b"Z", b"X", b"x") and fields[19].isdigit():
            return f"linux:{boot_id}:{fields[19].decode('ascii')}"
    except (OSError, ValueError, IndexError):
        return None
    return None


class _DarwinProcessInfo(ctypes.Structure):
    """Expose the status and creation time from Darwin's proc_bsdinfo."""

    # Preserve the ABI layout of the unused proc_bsdinfo fields as well.
    _fields_ = (
        ("flags", ctypes.c_uint32),
        ("status", ctypes.c_uint32),
        ("identity_fields", ctypes.c_uint32 * 10),
        ("names", ctypes.c_char * 48),
        ("group_fields", ctypes.c_uint32 * 6),
        ("start_seconds", ctypes.c_uint64),
        ("start_microseconds", ctypes.c_uint64),
    )


@lru_cache(maxsize=1)
def _darwin_pid_info() -> Callable[..., int]:
    """Bind the macOS libproc interface for resolving process creation times."""
    pid_info = ctypes.CDLL("/usr/lib/libproc.dylib").proc_pidinfo
    pid_info.argtypes = (ctypes.c_int, ctypes.c_int, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_int)
    pid_info.restype = ctypes.c_int
    return pid_info


def _posix_process_started(pid: int) -> str | None:
    """Read a start timestamp without adopting a process on unsupported platforms."""
    if sys.platform.startswith("linux"):
        return _linux_process_started(pid)
    if sys.platform == "darwin":
        info = _DarwinProcessInfo()
        size = ctypes.sizeof(info)
        if _darwin_pid_info()(pid, 3, 0, ctypes.byref(info), size) == size and info.status != 5 and info.start_seconds:
            # PROC_PIDTBSDINFO is flavor 3 and SZOMB is status 5.
            return f"darwin:{info.start_seconds}:{info.start_microseconds}"
    return None


def _process_started(pid: int) -> str | None:
    """Read the launch identity of a process that is still alive."""
    if IS_WINDOWS:
        with _windows_process(pid) as handle:
            return _windows_process_started(handle)
    return _posix_process_started(pid)


def _stored_process(state: dict, app_id: str) -> tuple[int, str] | None:
    """Read a complete identity; legacy entries containing only a PID cannot be verified."""
    record = state.get(app_id)
    if isinstance(record, dict):
        pid, started = record.get("pid"), record.get("started")
        if type(pid) is int and 0 < pid < 2 ** 32 and isinstance(started, str) and started:
            return pid, started
    return None


def _connect(host_port: tuple[str, int]) -> bool:
    try:
        with socket.create_connection(host_port, timeout=0.25):
            return True
    except OSError:
        return False


def open_ports(ports: set[int]) -> set[int]:
    """Check ports concurrently. On Windows a closed localhost port does not
    refuse quickly, so serial checks would cost the full timeout each."""
    targets = [(h, p) for p in sorted(ports) for h in ("127.0.0.1", "::1")]
    if not targets:
        return set()
    with ThreadPoolExecutor(max_workers=min(32, len(targets))) as pool:
        return {hp[1] for hp, ok in zip(targets, pool.map(_connect, targets)) if ok}


def port_open(port: int) -> bool:
    return port in open_ports({port})


def tracked_pid(app_id: str) -> int | None:
    """Use the shared record so a stop in another launcher takes effect here."""
    identity = _stored_process(load_state(), app_id)
    if identity:
        pid, started = identity
        if _process_started(pid) == started:
            return pid
    return None


def app_status(app: dict, listening_ports: set[int] | None = None) -> dict:
    app_id = app["id"]
    pid = tracked_pid(app_id)
    port = app.get("port")
    listening = (port in listening_ports) if listening_ports is not None else bool(port) and port_open(port)
    if app.get("kind") == "server":
        if listening:
            state = "running"
        elif pid:
            state = "starting"
        else:
            state = "error" if app_id in _errors else "idle"
    else:
        state = "running" if pid else ("error" if app_id in _errors else "idle")
    err = _errors.get(app_id) if state in ("error", "idle") else None
    return {
        "state": state,
        "pid": pid,
        "external": state == "running" and pid is None,
        "error": t(err[0], **err[1]) if err else None,
    }


SCRIPT_EXTS = {".bat", ".cmd", ".ps1", ".exe", ".py", ".sh", ".js", ".mjs", ".ts"}


BLOCKED_PROGRAMS = {
    "del", "erase", "rd", "rmdir", "rm", "remove-item", "ri", "format", "diskpart", "cipher", "sdelete",
    "reg", "regedit", "shutdown", "bcdedit", "vssadmin", "wbadmin", "takeown", "icacls", "mshta", "dd", "mkfs",
}
PS_HOSTS = {"powershell", "pwsh"}
PS_SWITCHES = {"-noprofile", "-nologo", "-noexit", "-noninteractive", "-sta", "-mta"}
PS_WITH_VALUE = {"-executionpolicy", "-ep", "-windowstyle", "-w"}
SHELL_HOSTS = {"bash", "sh", "zsh"}
JS_HOSTS = {"node", "bun", "deno"}
JS_EVAL = {"-e", "--eval", "-p", "--print", "eval"}
CMD_META = set("&|<>^")


def _program_name(arg: str) -> str:
    name = re.split(r"[\\/]", arg)[-1].lower()
    return re.sub(r"\.(exe|com|cmd|bat)$", "", name)


def check_safety(command: list | None) -> list[str]:
    """Refuse inline code and well-known destructive programs in a command."""
    if not (isinstance(command, list) and command and all(isinstance(c, str) for c in command)):
        return []
    prog, args = _program_name(command[0]), command[1:]
    if prog in BLOCKED_PROGRAMS:
        return [t("blocked_program", name=command[0])]
    inline = t("inline_code")
    if Path(command[0]).suffix.lower() in (".bat", ".cmd"):
        # Windows runs a batch file through cmd.exe, which would execute & | < > ^ in arguments.
        if any(ch in CMD_META for a in args for ch in a):
            return [inline]
    elif prog == "cmd":
        if any(ch in CMD_META for a in args for ch in a):
            return [inline]
        for i, a in enumerate(args):
            if a.lower() in ("/c", "/k"):
                nxt = args[i + 1] if i + 1 < len(args) else ""
                if Path(nxt).suffix.lower() not in (".bat", ".cmd"):
                    return [inline]
                break
    elif prog in PS_HOSTS:
        i = 0
        while i < len(args):
            a = args[i].lower()
            if a in PS_SWITCHES:
                i += 1
            elif a in PS_WITH_VALUE:
                i += 2
            elif a in ("-file", "-f"):
                if i + 1 >= len(args) or Path(args[i + 1]).suffix.lower() != ".ps1":
                    return [inline]
                break
            else:
                return [inline]
    elif prog in ("python", "pythonw", "py", "python3"):
        for a in args:
            if not a.startswith("-") or a.startswith("--"):
                break
            if not a.startswith(("-X", "-W")) and "c" in a[1:]:
                return [inline]
    elif prog in JS_HOSTS:
        if any(a.lower() in JS_EVAL or a.lower().startswith(("--eval=", "--print=")) for a in args):
            return [inline]
    elif prog in SHELL_HOSTS:
        if any(a.startswith("-") and not a.startswith("--") and "c" in a[1:] for a in args):
            return [inline]
    elif prog == "wsl" and args:
        return [inline]
    return []


def check_command(entry: dict) -> list[str]:
    """Errors for a command (or preset command) whose program or script file does not exist."""
    errs = _check_one_command(entry.get("command"), entry.get("cwd"))
    for p in entry.get("presets") or []:
        if isinstance(p, dict):
            errs += [f"{p.get('name')}: {e}" for e in _check_one_command(p.get("command"), entry.get("cwd"))]
    return errs


def _check_one_command(cmd, cwd) -> list[str]:
    if not (isinstance(cmd, list) and cmd and isinstance(cwd, str) and Path(cwd).is_dir()):
        return []

    def find(arg: str) -> bool:
        p = Path(os.path.expandvars(arg))
        if p.is_absolute():
            return p.is_file()
        return (Path(cwd) / p).is_file()

    errs = []
    program = cmd[0]
    if any(sep in program for sep in ("/", "\\")) or Path(program).is_absolute():
        ok = find(program)
    else:
        ok = shutil.which(program) is not None or find(program)
    if not ok:
        errs.append(t("no_program", path=program))
    for arg in cmd[1:]:
        if not arg.startswith("-") and Path(arg).suffix.lower() in SCRIPT_EXTS and not find(arg):
            errs.append(t("no_file", path=arg))
    return errs


def resolve_command(command: list[str], cwd: str) -> list[str]:
    """Turn relative script/program names that exist in cwd into absolute paths.

    cmd.exe does not always search the current directory (e.g. when
    NoDefaultCurrentDirectoryInExePath applies), so `cmd /c run.bat` can fail
    even though run.bat sits in cwd.
    """
    out = []
    for arg in command:
        p = Path(arg)
        if not p.is_absolute() and p.suffix.lower() in SCRIPT_EXTS and (Path(cwd) / p).is_file():
            arg = str((Path(cwd) / p).resolve())
        out.append(arg)
    return out


def load_selections() -> dict[str, dict]:
    """Per app: the chosen preset/model ("preset", "model") and what the last start used ("started")."""
    try:
        data = json.loads(SELECTION_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        data = None
    if not isinstance(data, dict):
        # Earlier versions kept only {id: preset} in last_preset.json.
        try:
            old = json.loads(LAST_PRESET_FILE.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            old = {}
        data = {k: {"preset": v, "model": "", "started": {"preset": v, "model": ""}}
                for k, v in (old.items() if isinstance(old, dict) else []) if isinstance(v, str)}
    return {k: v for k, v in data.items() if isinstance(v, dict)}


@_storage_write
def _save_selection(app_id: str, preset: str, model: str, started: bool = False) -> None:
    data = load_selections()
    selection = data.get(app_id, {})
    selection.update(preset=preset, model=model)
    if started:
        selection["started"] = {"preset": preset, "model": model}
    data[app_id] = selection
    _write_json(SELECTION_FILE, data)


def _visible_selection(app: dict, stored: dict) -> tuple[dict, dict]:
    """Drop stored choices that no longer exist (preset renamed, model file moved)."""
    names = {p.get("name") for p in app.get("presets") or [] if isinstance(p, dict)}
    base = Path(app["models_dir"]) if isinstance(app.get("models_dir"), str) else None

    def clean(sel) -> dict:
        sel = sel if isinstance(sel, dict) else {}
        preset = sel.get("preset") if sel.get("preset") in names else ""
        model = sel.get("model") if isinstance(sel.get("model"), str) else ""
        if model and not (base and ".." not in Path(model).parts and (base / model).is_file()):
            model = ""
        return {"preset": preset, "model": model, "model_name": Path(model).stem if model else ""}

    return clean(stored), clean(stored.get("started"))


MODEL_SCAN_LIMIT = 300


def list_models(app: dict) -> list[dict]:
    """GGUF files under the app's models_dir (3 levels deep). Split files show only their first part."""
    root = app.get("models_dir")
    if not (isinstance(root, str) and Path(root).is_dir()):
        return []
    base = Path(root).resolve()
    out = []
    for dirpath, dirnames, filenames in os.walk(base):
        depth = len(Path(dirpath).relative_to(base).parts)
        dirnames[:] = [] if depth >= 3 else sorted(d for d in dirnames if not d.startswith((".", "_")))
        for f in sorted(filenames):
            low = f.lower()
            if not low.endswith(".gguf") or "mmproj" in low:
                continue
            if re.search(r"-\d{5}-of-\d{5}\.gguf$", low) and not re.search(r"-00001-of-\d{5}\.gguf$", low):
                continue
            p = Path(dirpath) / f
            try:
                size = p.stat().st_size
            except OSError:
                continue
            out.append({"path": p.relative_to(base).as_posix(), "name": p.stem, "size_gb": round(size / 1024 ** 3, 1)})
            if len(out) >= MODEL_SCAN_LIMIT:
                return out
    return out


def resolve_model(app: dict, model: str) -> Path:
    """Absolute path of a model chosen from list_models; anything else is refused."""
    if not any(m["path"] == model for m in list_models(app)):
        raise ValueError(t("no_model", name=model))
    return (Path(app["models_dir"]).resolve() / model).resolve()


def with_model(command: list[str], arg: str, model_path: Path) -> list[str]:
    out = list(command)
    if arg in out[:-1]:
        out[out.index(arg) + 1] = str(model_path)
    else:
        out += [arg, str(model_path)]
    return out


@_storage_write
def start_app(app: dict, preset: str | None = None, model: str | None = None) -> dict:
    app_id = app["id"]
    if app.get("invalid"):
        raise ValueError(t("invalid_entry_detail", detail=" / ".join(app["invalid"])))
    raw_command = app.get("command")
    if preset:
        match = next((p for p in app.get("presets") or [] if isinstance(p, dict) and p.get("name") == preset), None)
        if match is None:
            raise ValueError(t("no_preset", name=preset))
        raw_command = match["command"]
    if model:
        raw_command = with_model(raw_command or [], app.get("model_arg") or "-m", resolve_model(app, model))
    unsafe = check_safety(raw_command)
    if unsafe:
        raise ValueError(t("invalid_entry_detail", detail=" / ".join(unsafe)))
    kind = app["kind"]
    cwd = os.path.normpath(app["cwd"])
    command = resolve_command(raw_command or [], cwd)
    env = {**os.environ, **app.get("env", {})}

    if kind == "terminal":
        open_terminal(cwd, command or None)
        _save_selection(app_id, preset or "", model or "", started=True)
        return {"ok": True}

    if tracked_pid(app_id) or (app.get("port") and port_open(app["port"])):
        return {"ok": True, "already": True}

    _errors.pop(app_id, None)
    flags = 0
    with ExitStack() as resources:
        log = None
        if kind == "server":
            ensure_home()
            log = resources.enter_context((LOGS_DIR / f"{app_id}.log").open("ab", buffering=0))
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            log.write(f"\n===== {timestamp} start: {subprocess.list2cmdline(command)}\n".encode("utf-8"))
            if IS_WINDOWS:
                flags = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
            env.setdefault("PYTHONUNBUFFERED", "1")
        elif IS_WINDOWS:
            flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
        try:
            proc = subprocess.Popen(
                command,
                cwd=cwd,
                env=env,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=(subprocess.STDOUT if log else None),
                creationflags=flags,
                start_new_session=not IS_WINDOWS,
            )
        except OSError as error:
            _errors[app_id] = ("cannot_start", {"err": str(error)})
            raise ValueError(t("cannot_start", err=error)) from error

    state = load_state()
    started = _process_started(proc.pid)
    if started is None:
        exit_code = proc.poll()
        if exit_code is not None:
            _errors[app_id] = ("exited", {"code": exit_code})
            raise ValueError(t("exited", code=exit_code))
        proc.terminate()
        raise ValueError(t("process_identity_unavailable"))

    state[app_id] = {"pid": proc.pid, "started": started}
    try:
        save_state(state)
    except OSError:
        if proc.poll() is None:
            proc.terminate()
        raise
    _save_selection(app_id, preset or "", model or "", started=True)

    if kind == "server":
        threading.Thread(target=_watch_server, args=(app, proc), daemon=True).start()
    return {"ok": True, "pid": proc.pid}


def _watch_server(app: dict, proc: subprocess.Popen) -> None:
    port = app.get("port")
    deadline = time.time() + 600
    while time.time() < deadline:
        if proc.poll() is not None:
            _errors[app["id"]] = ("exited", {"code": proc.returncode})
            return
        if port and port_open(port):
            if app.get("url") and app.get("open_on_start", True):
                webbrowser.open(app["url"])
            return
        if not port:
            return
        time.sleep(1)


def _stop_windows_process(pid: int, started: str) -> bool:
    """Keep the verified Windows process handle open for the whole tree stop."""
    with _windows_process(pid) as handle:
        if _windows_process_started(handle) != started:
            return False

        result = subprocess.run(
            ["taskkill", "/PID", str(pid), "/T", "/F"],
            capture_output=True,
            text=True,
            errors="replace",
            creationflags=NO_WINDOW,
        )
        if result.returncode and _windows_process_started(handle) == started:
            raise ValueError(t("cannot_stop", err=result.stderr.strip()))
    return True


def _stop_posix_process(pid: int, started: str) -> bool:
    """Stop a verified group or process, using a pidfd where the kernel supports it."""
    if _posix_process_started(pid) != started:
        return False

    try:
        is_group_leader = os.getpgid(pid) == pid
        if hasattr(os, "pidfd_open") and hasattr(signal, "pidfd_send_signal"):
            try:
                handle = os.pidfd_open(pid)
            except OSError as error:
                if error.errno != errno.ENOSYS:
                    raise
            else:
                try:
                    if _posix_process_started(pid) != started:
                        return False
                    # Linux 6.9 added delivery to the process group through the PID handle.
                    group_flag = (1 << 2 if is_group_leader else 0)
                    signal.pidfd_send_signal(handle, signal.SIGTERM, None, group_flag)
                    return True
                except OSError as error:
                    if not is_group_leader or error.errno != errno.EINVAL:
                        raise
                finally:
                    os.close(handle)

        # Older kernels and macOS require a PID-based signal. Check again immediately before it.
        if _posix_process_started(pid) != started:
            return False
        if is_group_leader:
            os.killpg(pid, signal.SIGTERM)
        else:
            os.kill(pid, signal.SIGTERM)
    except ProcessLookupError:
        return False
    return True


@_storage_write
def stop_app(app: dict) -> dict:
    app_id = app["id"]
    state = load_state()
    identity = _stored_process(state, app_id)
    if not identity:
        return {"ok": False, "error": t("not_ours")}

    stop_process = (_stop_windows_process if IS_WINDOWS else _stop_posix_process)
    if not stop_process(*identity):
        return {"ok": False, "error": t("not_ours")}

    _errors.pop(app_id, None)
    state.pop(app_id, None)
    save_state(state)
    return {"ok": True}


def open_terminal(cwd: str, command: list[str] | None = None) -> None:
    if IS_WINDOWS:
        shell = shutil.which("pwsh") or "powershell"
        args = [shell, "-NoExit", "-NoLogo"]
        if command:
            # Single-quoted PowerShell strings are literal: no $(...) expansion, no ; or | splitting.
            quoted = " ".join("'" + re.sub("['‘’‚‛]", lambda m: m.group(0) * 2, c) + "'" for c in command)
            args += ["-Command", "& " + quoted]
        subprocess.Popen(args, cwd=cwd, creationflags=subprocess.CREATE_NEW_CONSOLE)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", "-a", "Terminal", cwd])
    else:
        term = shutil.which("x-terminal-emulator") or shutil.which("gnome-terminal") or "xterm"
        subprocess.Popen([term], cwd=cwd)


def open_path(path: str) -> None:
    # Only folders: os.startfile on a file would run it.
    if not Path(path).is_dir():
        raise ValueError(t("no_cwd", cwd=path))
    if IS_WINDOWS:
        os.startfile(path)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


def gpu_info() -> dict | None:
    exe = shutil.which("nvidia-smi")
    if not exe:
        return None
    try:
        out = subprocess.run(
            [exe, "--query-gpu=name,memory.used,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=3, creationflags=NO_WINDOW,
        ).stdout.strip().splitlines()
    except (OSError, subprocess.TimeoutExpired):
        return None
    if not out:
        return None
    name, used, total = [s.strip() for s in out[0].split(",")]
    return {"name": name, "used_gb": round(int(used) / 1024, 1), "total_gb": round(int(total) / 1024, 1)}


# ---------- start at sign-in (Windows) ----------

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_VALUE = "AI Launcher"


def startup_command() -> str:
    if FROZEN:
        return f'"{sys.executable}" --minimized'
    pythonw = Path(sys.executable).with_name("pythonw.exe")
    exe = pythonw if pythonw.is_file() else Path(sys.executable)
    return f'"{exe}" -I "{APP_DIR / "launcher.py"}" serve --open'


def startup_enabled() -> bool:
    if not IS_WINDOWS:
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, RUN_VALUE)
            return True
    except OSError:
        return False


def set_startup(enabled: bool) -> bool:
    if not IS_WINDOWS:
        raise ValueError(t("bad_settings", key="startup"))
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
        if enabled:
            winreg.SetValueEx(k, RUN_VALUE, 0, winreg.REG_SZ, startup_command())
        else:
            try:
                winreg.DeleteValue(k, RUN_VALUE)
            except FileNotFoundError:
                pass
    return startup_enabled()


# ---------- per-process GPU memory (Windows) ----------
# nvidia-smi reports N/A per process under WDDM, so read the same counters Task Manager uses.

_gpu_proc_cache: dict = {"t": 0.0, "data": {}}


def _gpu_memory_by_pid() -> dict[int, int]:
    """Dedicated GPU memory in bytes per process id, from the "GPU Process Memory" counters."""
    import ctypes
    from ctypes import wintypes
    pdh = ctypes.WinDLL("pdh")
    query, counter = wintypes.HANDLE(), wintypes.HANDLE()
    if pdh.PdhOpenQueryW(None, None, ctypes.byref(query)) != 0:
        return {}
    try:
        if pdh.PdhAddEnglishCounterW(query, "\\GPU Process Memory(*)\\Dedicated Usage", None, ctypes.byref(counter)) != 0:
            return {}
        if pdh.PdhCollectQueryData(query) != 0:
            return {}

        class Value(ctypes.Structure):
            _fields_ = [("status", wintypes.DWORD), ("large", ctypes.c_longlong)]

        class Item(ctypes.Structure):
            _fields_ = [("name", wintypes.LPWSTR), ("value", Value)]

        PDH_FMT_LARGE, PDH_MORE_DATA = 0x400, 0x800007D2
        size, count = wintypes.DWORD(0), wintypes.DWORD(0)
        rc = pdh.PdhGetFormattedCounterArrayW(counter, PDH_FMT_LARGE, ctypes.byref(size), ctypes.byref(count), None)
        if (rc & 0xFFFFFFFF) != PDH_MORE_DATA or not size.value:
            return {}
        buf = ctypes.create_string_buffer(size.value)
        if pdh.PdhGetFormattedCounterArrayW(counter, PDH_FMT_LARGE, ctypes.byref(size), ctypes.byref(count), buf) != 0:
            return {}
        items = ctypes.cast(buf, ctypes.POINTER(Item))
        out: dict[int, int] = {}
        for i in range(count.value):
            m = re.match(r"pid_(\d+)_", items[i].name or "")
            if m and items[i].value.status == 0:
                out[int(m.group(1))] = out.get(int(m.group(1)), 0) + max(0, items[i].value.large)
        return out
    finally:
        pdh.PdhCloseQuery(query)


def _process_children() -> dict[int, list[int]]:
    import ctypes
    from ctypes import wintypes

    class Entry(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                    ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                    ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD),
                    ("szExeFile", ctypes.c_wchar * 260)]

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)  # TH32CS_SNAPPROCESS
    if not snap or snap == wintypes.HANDLE(-1).value:
        return {}
    children: dict[int, list[int]] = {}
    try:
        e = Entry()
        e.dwSize = ctypes.sizeof(Entry)
        ok = k32.Process32FirstW(snap, ctypes.byref(e))
        while ok:
            if e.th32ProcessID != e.th32ParentProcessID:
                children.setdefault(e.th32ParentProcessID, []).append(e.th32ProcessID)
            ok = k32.Process32NextW(snap, ctypes.byref(e))
    finally:
        k32.CloseHandle(snap)
    return children


def _listening_pids() -> dict[int, int]:
    """Local TCP port -> owning process id for listening sockets (IPv4 and IPv6)."""
    import ctypes
    from ctypes import wintypes
    iphlp = ctypes.WinDLL("iphlpapi")
    out: dict[int, int] = {}
    for family, row_dwords, port_index, pid_index in ((2, 6, 2, 5), (23, 14, 5, 13)):
        size = wintypes.DWORD(0)
        iphlp.GetExtendedTcpTable(None, ctypes.byref(size), False, family, 3, 0)  # TCP_TABLE_OWNER_PID_LISTENER
        if not size.value:
            continue
        buf = (wintypes.DWORD * (size.value // 4 + 1))()
        if iphlp.GetExtendedTcpTable(buf, ctypes.byref(size), False, family, 3, 0) != 0:
            continue
        for i in range(buf[0]):
            row = 1 + i * row_dwords
            raw = buf[row + port_index] & 0xFFFF
            out.setdefault(((raw & 0xFF) << 8) | (raw >> 8), buf[row + pid_index])
    return out


def gpu_usage_by_app(apps: list[dict]) -> dict[str, float]:
    """GPU memory (GB) used by each running app's process tree. Cached for 3 s."""
    if not IS_WINDOWS or not apps:
        return {}
    now = time.monotonic()
    if now - _gpu_proc_cache["t"] < 3:
        cached = _gpu_proc_cache["data"]
    else:
        try:
            cached = {"mem": _gpu_memory_by_pid(), "children": _process_children(), "ports": _listening_pids()}
        except (OSError, AttributeError, ValueError):
            cached = {"mem": {}, "children": {}, "ports": {}}
        _gpu_proc_cache.update(t=now, data=cached)
    mem, children, ports = cached.get("mem", {}), cached.get("children", {}), cached.get("ports", {})
    if not mem:
        return {}
    out: dict[str, float] = {}
    for app in apps:
        roots = {p for p in (tracked_pid(app["id"]), ports.get(app.get("port")) if isinstance(app.get("port"), int) else None) if p}
        if not roots:
            continue
        seen, stack, total = set(), list(roots), 0
        while stack:
            pid = stack.pop()
            if pid in seen:
                continue
            seen.add(pid)
            total += mem.get(pid, 0)
            stack.extend(children.get(pid, []))
        if total:
            out[app["id"]] = round(total / 1024 ** 3, 1)
    return out


def tail_log(app_id: str, lines: int = 300) -> str:
    if not ID_RE.match(app_id):
        raise ValueError(t("bad_id"))
    path = LOGS_DIR / f"{app_id}.log"
    if not path.exists():
        return ""
    with open(path, "rb") as f:
        f.seek(0, os.SEEK_END)
        size = f.tell()
        f.seek(max(0, size - 256 * 1024))
        raw = f.read()
    # Tools write UTF-8, but cmd.exe messages come in the console code page (e.g. cp932).
    fallback = "mbcs" if IS_WINDOWS else "latin-1"
    out = []
    for line in raw.splitlines()[-lines:]:
        try:
            out.append(line.decode("utf-8"))
        except UnicodeDecodeError:
            out.append(line.decode(fallback, errors="replace"))
    return "\n".join(out)


# ---------- update ----------

class UpdateError(Exception):
    pass


def _version_key(v: str) -> tuple:
    parts = re.findall(r"\d+|[A-Za-z]+", v.lstrip("vV"))
    return tuple((0, int(p)) if p.isdigit() else (-1, p) for p in parts)


def _github(url: str, max_bytes: int = 2 * 1024 * 1024, *, accept: str = "application/vnd.github+json") -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "ai-launcher-updater", "Accept": accept})
    with urllib.request.urlopen(req, timeout=15) as res:  # noqa: S310 — fixed https host
        data = res.read(max_bytes + 1)
    if len(data) > max_bytes:
        raise UpdateError(t("too_large"))
    return data


def check_update(force: bool = False) -> dict:
    repo = load_settings()["update_repo"]
    current = read_version()
    if not repo:
        return {"current": current, "error": t("no_repo")}

    if not isinstance(repo, str) or not REPO_RE.fullmatch(repo) or repo.split("/")[1] in (".", ".."):
        return {"current": current, "error": t("bad_repo")}

    cached = _update_cache.copy()
    if not force and cached.get("repo") == repo and time.time() - cached.get("at", 0) < 3600:
        result = dict(cached["result"])
        latest = result["latest"]
        result.update(current=current, available=bool(latest) and _version_key(latest) > _version_key(current))
        return result

    github_repository = f"https://api.github.com/repos/{repo}"
    try:
        release = json.loads(_github(f"{github_repository}/releases/latest"))
    except urllib.error.HTTPError as e:
        if e.code != 404:
            return {"current": current, "error": t("network", err=f"HTTP {e.code}")}
        try:
            _github(github_repository)
            msg = t("no_release", repo=repo)
        except urllib.error.HTTPError as e2:
            msg = t("repo_not_found", repo=repo) if e2.code == 404 else t("network", err=f"HTTP {e2.code}")
        except (urllib.error.URLError, OSError, UpdateError) as e2:
            msg = t("network", err=getattr(e2, "reason", e2))
        return {"current": current, "error": msg}
    except (urllib.error.URLError, OSError, UpdateError, json.JSONDecodeError) as e:
        return {"current": current, "error": t("network", err=getattr(e, "reason", e))}

    tag = release.get("tag_name") if isinstance(release, dict) else None
    if not isinstance(tag, str) or not tag:
        return {"current": current, "error": t("bad_release")}

    latest = tag.lstrip("vV")
    is_available = bool(latest) and _version_key(latest) > _version_key(current)
    commit = None
    if is_available:
        tag_ref = urllib.parse.quote(f"tags/{tag}", safe="")
        try:
            response = _github(f"{github_repository}/commits/{tag_ref}", 256, accept="application/vnd.github.sha")
            commit = response.decode("ascii").strip()
        except (OSError, UpdateError, UnicodeError) as error:
            return {"current": current, "error": t("network", err=getattr(error, "reason", error))}

        if not re.fullmatch(r"[0-9a-f]{40}", commit):
            return {"current": current, "error": t("bad_release")}

    tag_url = urllib.parse.quote(tag, safe="")
    result = {
        "current": current,
        "latest": latest,
        "available": is_available,
        "repo": repo,
        "tag": tag,
        "commit": commit,
        "url": f"https://github.com/{repo}/releases/tag/{tag_url}",
        "checked_at": datetime.now().isoformat(timespec="seconds"),
        "method": "exe" if FROZEN else ("git" if (APP_DIR / ".git").exists() and shutil.which("git") else "zip"),
    }
    _update_cache.update({"repo": repo, "at": time.time(), "result": result})
    return result


def _backup_install() -> Path:
    """Preserve the current installation without copying update working files."""
    backup_root = BACKUPS_DIR.resolve()
    if backup_root == APP_DIR.resolve():
        raise UpdateError(t("bad_archive"))

    ignored_names = {".git", "__pycache__", "_todelete", "todelete", UPDATE_LOCK_NAME, UPDATE_TRANSACTION_NAME}

    def sources_to_skip(directory: str, names: list[str]) -> list[str]:
        return [
            name for name in names
            if name.casefold() in ignored_names or (Path(directory) / name).resolve() == backup_root
        ]

    destination = backup_root / f"{read_version()}-{datetime.now():%Y%m%d-%H%M%S-%f}"
    shutil.copytree(APP_DIR, destination, ignore=sources_to_skip, symlinks=True)
    return destination


def _git(*arguments: str) -> str:
    """Run Git in the installation and surface a failed operation."""
    result = subprocess.run(
        ["git", "-C", str(APP_DIR), *arguments],
        capture_output=True,
        text=True,
        errors="replace",
        creationflags=NO_WINDOW,
    )
    if result.returncode:
        raise UpdateError(t("git_failed", err=(result.stderr or result.stdout).strip()[:300]))
    return result.stdout.strip()


def _apply_git_update(repo: str, commit: str, version: str) -> Path:
    """Advance the checkout to the exact release commit, preserving local edits."""
    root = APP_DIR.resolve()
    git_root = root / ".git"
    locations = _git("rev-parse", "--path-format=absolute", "--git-dir", "--git-common-dir", "--show-toplevel")
    if git_root.resolve() != git_root or [Path(location).resolve() for location in locations.splitlines()] != [
        git_root, git_root, root,
    ]:
        raise UpdateError(t("update_external_git_dir"))

    if _git("status", "--porcelain", "--untracked-files=no"):
        raise UpdateError(t("update_dirty_checkout"))

    _git(
        "fetch",
        "--no-tags",
        "--no-write-fetch-head",
        "--no-recurse-submodules",
        f"https://github.com/{repo}.git",
        commit,
    )
    _git("merge-base", "--is-ancestor", "HEAD", commit)
    if _git("show", f"{commit}:VERSION") != version:
        raise UpdateError(t("update_version_mismatch"))

    backup = _backup_install()
    _git("merge", "--ff-only", commit)
    return backup


def _archive_path(root: Path, components: list[str]) -> Path:
    """Validate a regular installation path before accessing it."""
    if any(
        not component or
        component in (".", "..") or
        component.casefold() == ".git" or
        component.endswith((" ", ".")) or
        re.search(r'[<>:"|?*\x00-\x1f\\]', component) or
        PureWindowsPath(component).is_reserved()
        for component in components
    ):
        raise UpdateError(t("bad_archive"))

    if components[0].casefold() in ("todelete", "_todelete", UPDATE_LOCK_NAME, UPDATE_TRANSACTION_NAME):
        raise UpdateError(t("bad_archive"))

    relative = Path(*components)
    target = root / relative
    if target.resolve() != target or target.is_symlink() or (target.exists() and not target.is_file()):
        raise UpdateError(t("bad_archive"))

    registry = HOME.resolve()
    if root in registry.parents and (target == registry or registry in target.parents):
        raise UpdateError(t("bad_archive"))
    if registry == root:
        registry_paths = (
            APPS_DIR, LOGS_DIR, REMOVED_DIR, HISTORY_DIR, BACKUPS_DIR, STATE_FILE, CATEGORIES_FILE,
            SETTINGS_FILE, INFO_FILE, SELECTION_FILE, LAST_PRESET_FILE, root / ".storage.lock", root / "webview",
        )
        if any(target == path or path in target.parents for path in map(Path.resolve, registry_paths)):
            raise UpdateError(t("bad_archive"))

    for parent in target.parents:
        if parent == root:
            break
        if parent.exists() and not parent.is_dir():
            raise UpdateError(t("bad_archive"))

    return relative


def _stage_update_archive(data: bytes, root: Path, staging: Path, version: str) -> list[Path]:
    """Validate layout and extract all release files before changing the installation."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            members = archive.infolist()
            if (
                len(members) > UPDATE_MAX_MEMBERS or
                sum(member.file_size for member in members) > UPDATE_MAX_EXPANDED_BYTES
            ):
                raise UpdateError(t("too_large"))

            roots = {member.filename.split("/", 1)[0] for member in members}
            if len(roots) != 1 or "" in roots:
                raise UpdateError(t("bad_archive"))

            plan: dict[str, tuple[zipfile.ZipInfo, Path]] = {}
            for member in members:
                if member.is_dir():
                    continue
                components = member.filename.split("/")[1:]
                if not components or stat.S_IFMT(member.external_attr >> 16) not in (0, stat.S_IFREG):
                    raise UpdateError(t("bad_archive"))

                relative = _archive_path(root, components)
                key = relative.as_posix().casefold()
                if key in plan:
                    raise UpdateError(t("bad_archive"))
                plan[key] = (member, relative)

            paths = [relative for _, relative in plan.values()]
            if not set(UPDATE_REQUIRED_FILES).issubset(relative.as_posix() for relative in paths):
                raise UpdateError(t("bad_archive"))
            if any(parent.as_posix().casefold() in plan for path in paths for parent in path.parents):
                raise UpdateError(t("bad_archive"))

            for member, relative in plan.values():
                temporary = staging / relative
                temporary.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(member) as source, temporary.open("xb") as output:
                    shutil.copyfileobj(source, output)
                if not IS_WINDOWS:
                    temporary.chmod(0o755 if member.external_attr >> 16 & stat.S_IXUSR else 0o644)
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError) as error:
        raise UpdateError(t("bad_archive")) from error

    if (staging / "VERSION").read_text(encoding="utf-8").strip() != version:
        raise UpdateError(t("update_version_mismatch"))

    # Leave the old recovery code in place until the rest of the release has been published.
    final_files = ("desktop.py", "launcher.py", "VERSION")
    return [path for path in paths if path.as_posix() not in final_files] + [
        Path(name) for name in final_files if Path(name) in paths
    ]


def _transaction_path(transaction: Path, relative: Path) -> Path:
    """Reject redirected paths inside the active update transaction."""
    path = transaction / relative
    if path.resolve() != path or path.is_symlink():
        raise UpdateError(t("bad_archive"))
    return path


def _archive_update_transaction(root: Path, transaction: Path) -> None:
    """Move completed or unused update files to a unique review location."""
    review = _transaction_path(root, Path("ToDelete"))
    review.mkdir(exist_ok=True)
    destination = Path(tempfile.mkdtemp(prefix="update-", dir=review))
    _replace_file(transaction, destination / "transaction")


def _rollback_update_files(root: Path, transaction: Path, entries: list) -> None:
    """Undo published files, leaving the originals available for repeated recovery."""
    if not entries or len(entries) > UPDATE_MAX_MEMBERS:
        raise UpdateError(t("bad_archive"))

    files: dict[str, tuple[Path, bool]] = {}
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("path"), str):
            raise UpdateError(t("bad_archive"))
        relative = _archive_path(root, entry["path"].split("/"))
        key = relative.as_posix().casefold()
        had_original = entry.get("had_original")
        if key in files or type(had_original) is not bool:
            raise UpdateError(t("bad_archive"))
        files[key] = (relative, had_original)

    for relative, had_original in reversed(files.values()):
        incoming = _transaction_path(transaction, Path("incoming") / relative)
        original = _transaction_path(transaction, Path("original") / relative)
        if had_original != original.is_file() or (incoming.exists() and not incoming.is_file()):
            raise UpdateError(t("bad_archive"))
        if incoming.is_file():
            continue

        target = root / relative
        if had_original:
            # Keep the original snapshot intact until every replacement has been restored.
            temporary = _transaction_path(transaction, Path("restore") / relative)
            temporary.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(original, temporary)
            _replace_file(temporary, target)
        elif target.is_file():
            # Moving it back also records that this new file was already removed.
            incoming.parent.mkdir(parents=True, exist_ok=True)
            _replace_file(target, incoming)


def _recover_zip_update(root: Path) -> bool:
    """Under the install lock, recover an unfinished ZIP update before serving the app."""
    active = root / UPDATE_TRANSACTION_NAME
    try:
        transaction = _transaction_path(root, Path(UPDATE_TRANSACTION_NAME))
        if not transaction.exists():
            return False
        if not transaction.is_dir():
            raise UpdateError(t("bad_archive"))

        journal_path = _transaction_path(transaction, Path("journal.json"))
        restored = False
        if journal_path.exists():
            journal = json.loads(journal_path.read_text(encoding="utf-8"))
            if not isinstance(journal, dict) or journal.get("format") != 1 or not isinstance(journal.get("files"), list):
                raise UpdateError(t("bad_archive"))
            if journal.get("phase") == "applying":
                _rollback_update_files(root, transaction, journal["files"])
                restored = True
            elif journal.get("phase") != "complete":
                raise UpdateError(t("bad_archive"))

        # With no journal, staging or backup was interrupted before any install file changed.
        _archive_update_transaction(root, transaction)
        return restored
    except (OSError, ValueError, RuntimeError, UpdateError) as error:
        raise UpdateError(t("update_recovery_failed", path=active, error=error)) from error


def recover_update_on_start() -> None:
    """Recover a previous update and reload the source files in a fresh process."""
    if FROZEN:
        return

    root = APP_DIR.resolve()
    active = root / UPDATE_TRANSACTION_NAME
    if not active.exists() and not active.is_symlink():
        return

    try:
        with _file_lock(root / UPDATE_LOCK_NAME):
            restored = _recover_zip_update(root)
    except (OSError, UpdateError) as error:
        raise SystemExit(str(error)) from error

    if restored:
        # The imported launcher module might be from the discarded release.
        print(t("update_recovered"), file=sys.stderr, flush=True)
        arguments = [sys.executable, *sys.orig_argv[1:]]
        if IS_WINDOWS:
            # Windows exec does not preserve redirected standard streams.
            raise SystemExit(subprocess.call(arguments))
        os.execv(sys.executable, arguments)


def _apply_zip_update(repo: str, commit: str, version: str) -> Path:
    """Prepare a recoverable update transaction before touching the live install."""
    root = APP_DIR.resolve()
    transaction = _transaction_path(root, Path(UPDATE_TRANSACTION_NAME))
    data = _github(f"https://api.github.com/repos/{repo}/zipball/{commit}", UPDATE_MAX_BYTES)
    _transaction_path(root, Path("ToDelete")).mkdir(exist_ok=True)
    transaction.mkdir()
    incoming = transaction / "incoming"
    original = transaction / "original"
    journal_path = transaction / "journal.json"
    try:
        files = _stage_update_archive(data, root, incoming, version)
        backup = _backup_install()
        entries: list[dict] = []
        for relative in files:
            target = root / relative
            had_original = target.is_file()
            if had_original:
                snapshot = original / relative
                snapshot.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(target, snapshot)
            entries.append({"path": relative.as_posix(), "had_original": had_original})

        journal = {"format": 1, "phase": "applying", "files": entries}
        _write_json(journal_path, journal, durable=True)
        for relative in files:
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            _replace_file(incoming / relative, target)
        journal["phase"] = "complete"
        _write_json(journal_path, journal, durable=True)
    except (OSError, ValueError, UpdateError):
        _recover_zip_update(root)
        raise

    _recover_zip_update(root)
    return backup


def apply_update(expected: dict) -> dict:
    """Apply only the release and commit the user checked in the settings page."""
    with _file_lock(APP_DIR / UPDATE_LOCK_NAME):
        _recover_zip_update(APP_DIR.resolve())
        info = check_update(force=True)
        if info.get("error"):
            raise UpdateError(info["error"])
        if info.get("available") and any(expected.get(key) != info[key] for key in ("repo", "tag", "commit")):
            raise UpdateError(t("update_changed"))
        if not info.get("available"):
            return {"ok": True, "updated": False, "message": t("up_to_date"), **info}
        if info["method"] == "exe":
            # A running exe cannot replace itself; send the user to the release page.
            webbrowser.open(info["url"])
            return {"ok": True, "updated": False, "opened": info["url"], **info}

        if info["method"] == "git":
            backup = _apply_git_update(info["repo"], info["commit"], info["latest"])
        else:
            backup = _apply_zip_update(info["repo"], info["commit"], info["latest"])

        _update_cache.clear()
        return {
            "ok": True, "updated": True, "version": read_version(), "backup": str(backup), "restart_required": True,
        }


# ---------- HTTP ----------

class LauncherServer(ThreadingHTTPServer):
    """Own the loopback listener and its per-process API credential."""

    # Windows uses the exclusive bind option instead of address reuse.
    allow_reuse_address = not IS_WINDOWS

    # A second live listener must never share the launcher port.
    allow_reuse_port = False

    def __init__(self, port: int) -> None:
        # Each listener has its own credential, including when ports are reused.
        self._session_token = secrets.token_urlsafe(32)
        super().__init__(("127.0.0.1", port), Handler)

    def server_bind(self) -> None:
        """Claim the port exclusively on Windows before starting the UI."""
        if IS_WINDOWS:
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)

        super().server_bind()

    def session_url(self) -> str:
        """Put the credential in a fragment so it stays out of HTTP request URLs."""
        return f"http://127.0.0.1:{self.server_port}/#session={self._session_token}"

    def is_session_token_valid(self, token: str) -> bool:
        """Compare the browser's credential without a secret-dependent early exit."""
        return len(token) == len(self._session_token) and token.isascii() and hmac.compare_digest(
            token,
            self._session_token,
        )


class Handler(BaseHTTPRequestHandler):
    server_version = "AILauncher"

    # Bound idle reads from clients that send only part of a request.
    timeout = REQUEST_TIMEOUT_SECONDS

    # All requests handled here come from the launcher-owned listener.
    server: LauncherServer

    def log_message(self, fmt, *args):  # quiet
        pass

    def end_headers(self):
        # The UI must never load inside another page's frame (clickjacking).
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Security-Policy", "frame-ancestors 'none'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        super().end_headers()

    def _host_ok(self) -> bool:
        host = (self.headers.get("Host") or "").strip().lower()
        m = re.fullmatch(r"(\[[0-9a-f:]+\]|[^:\[\]]+)(?::\d{1,5})?", host)
        return bool(m) and m.group(1) in ("127.0.0.1", "localhost", "[::1]")

    def _set_lang(self) -> None:
        setting = load_settings()["language"]
        if setting in LANGS:
            _lang_override.value = setting
        else:
            accept = (self.headers.get("Accept-Language") or "").lower()
            _lang_override.value = "ja" if accept.startswith("ja") else ("en" if accept else None)

    def _json(self, obj, status=HTTPStatus.OK):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _body(self) -> dict:
        """Read a bounded JSON object with unambiguous HTTP framing."""
        lengths = self.headers.get_all("Content-Length", [])
        if self.headers.get("Transfer-Encoding") is not None or len(lengths) > 1:
            raise ValueError(t("bad_content_length"))

        if not lengths:
            return {}

        if not re.fullmatch(r"[0-9]+", lengths[0]):
            raise ValueError(t("bad_content_length"))

        digits = lengths[0].lstrip("0")
        if not digits:
            return {}

        if len(digits) > len(str(MAX_REQUEST_BODY_BYTES)):
            raise ValueError(t("request_too_large"))

        length = int(digits)
        if length > MAX_REQUEST_BODY_BYTES:
            raise ValueError(t("request_too_large"))

        try:
            raw_body = self.rfile.read(length)
        except TimeoutError as error:
            raise ValueError(t("request_timeout")) from error

        if len(raw_body) != length:
            raise ValueError(t("request_incomplete"))

        data = json.loads(raw_body.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError(t("request_object_expected"))
        return data

    def do_GET(self) -> None:
        """Serve the static UI and require a valid session for API reads."""
        if not self._host_ok():
            return self.send_error(HTTPStatus.FORBIDDEN)

        path = urllib.parse.urlparse(self.path).path
        if path != "/api" and not path.startswith("/api/"):
            return self._static(path)

        if not self._origin_ok() or not self._has_api_session():
            return self.send_error(HTTPStatus.FORBIDDEN)

        self._set_lang()
        if path == "/api/apps":
            apps = load_apps()
            listening = open_ports({a["port"] for a in apps if isinstance(a.get("port"), int) and not a.get("invalid")})
            selections = load_selections()
            for a in apps:
                a["status"] = app_status(a, listening) if not a.get("invalid") else {"state": "error", "error": t("invalid_entry")}
                a["selection"], a["started"] = _visible_selection(a, selections.get(a.get("id"), {}))
            active = [a for a in apps if a["status"]["state"] in ("running", "starting")]
            for app_id, gb in gpu_usage_by_app(active).items():
                next(a for a in apps if a["id"] == app_id)["status"]["vram_used_gb"] = gb
            for app in apps:
                app.pop("env", None)
            return self._json({"categories": load_categories(), "apps": apps})
        if path == "/api/gpu":
            return self._json(gpu_info())
        if path == "/api/settings":
            return self._json({"settings": load_settings(), "version": read_version(), "system_language": system_language(),
                               "app": "exe" if FROZEN else "source",
                               "startup": {"supported": IS_WINDOWS, "enabled": startup_enabled()}})
        if path == "/api/update":
            force = "force=1" in (urllib.parse.urlparse(self.path).query or "")
            return self._json(check_update(force))
        m = re.fullmatch(r"/api/apps/([^/]+)/log", path)
        if m:
            try:
                return self._json({"log": tail_log(urllib.parse.unquote(m.group(1)))})
            except ValueError as e:
                return self._json({"ok": False, "error": str(e)}, HTTPStatus.BAD_REQUEST)
        m = re.fullmatch(r"/api/apps/([^/]+)/models", path)
        if m:
            app = get_app(urllib.parse.unquote(m.group(1)))
            if not app:
                return self._json({"ok": False, "error": t("not_registered")}, HTTPStatus.NOT_FOUND)
            return self._json({"models": list_models(app) if not app.get("invalid") else []})
        m = re.fullmatch(r"/api/apps/([^/]+)/entry", path)
        if m:
            try:
                return self._json({"entry": read_entry(m.group(1))})
            except LookupError as e:
                return self._json({"ok": False, "error": str(e)}, HTTPStatus.NOT_FOUND)
            except ValueError as e:
                return self._json({"ok": False, "error": str(e)}, HTTPStatus.BAD_REQUEST)
        return self.send_error(HTTPStatus.NOT_FOUND)

    def _choice(self, app: dict, body: dict) -> tuple[str, str]:
        """Validated (preset, model) from the request body; "" means the default."""
        preset, model = body.get("preset") or "", body.get("model") or ""
        if not isinstance(preset, str):
            raise ValueError(t("no_preset", name=preset))
        if not isinstance(model, str):
            raise ValueError(t("no_model", name=model))
        if preset and not any(isinstance(p, dict) and p.get("name") == preset for p in app.get("presets") or []):
            raise ValueError(t("no_preset", name=preset))
        if model:
            resolve_model(app, model)
        return preset, model

    def _origin_ok(self) -> bool:
        origin = self.headers.get("Origin")
        if not origin:
            return True
        try:
            parsed = urllib.parse.urlparse(origin)
            port = parsed.port
        except ValueError:
            return False
        return (parsed.scheme == "http" and parsed.hostname in ("127.0.0.1", "localhost", "::1")
                and port == self.server.server_address[1])

    def _has_api_session(self) -> bool:
        """Accept the session credential only in its dedicated request header."""
        tokens = self.headers.get_all("X-AI-Launcher-Session", [])
        return len(tokens) == 1 and self.server.is_session_token_valid(tokens[0])

    def do_POST(self) -> None:
        """Authenticate and read the request before dispatching any write."""
        if (
            not self._host_ok() or
            not self._origin_ok() or
            self.headers.get("X-AI-Launcher") != "1" or
            not self._has_api_session()
        ):
            return self.send_error(HTTPStatus.FORBIDDEN)

        self._set_lang()
        path = urllib.parse.urlparse(self.path).path
        try:
            body = self._body()
            if path == "/api/settings":
                s = save_settings(body)
                self._set_lang()
                return self._json({"ok": True, "settings": s})
            if path == "/api/update":
                return self._json(apply_update(body))
            if path == "/api/startup":
                enabled = body.get("enabled")
                if not isinstance(enabled, bool):
                    raise ValueError(t("bad_settings", key="enabled"))
                return self._json({"ok": True, "enabled": set_startup(enabled)})
            if path == "/api/apps":
                return self._json({"ok": True, "entry": create_entry(body)})
            m = re.fullmatch(r"/api/apps/([^/]+)/(save|remove)", path)
            if m:
                if m.group(2) == "save":
                    return self._json({"ok": True, "entry": update_entry(m.group(1), body)})
                return self._json({"ok": True, "moved_to": str(remove_entry(m.group(1)))})
        except LookupError as e:
            return self._json({"ok": False, "error": str(e)}, HTTPStatus.NOT_FOUND)
        except (ValueError, UpdateError, OSError, json.JSONDecodeError) as e:
            return self._json({"ok": False, "error": str(e)}, HTTPStatus.BAD_REQUEST)
        except (urllib.error.URLError,) as e:
            return self._json({"ok": False, "error": t("network", err=getattr(e, "reason", e))}, HTTPStatus.BAD_GATEWAY)

        m = re.fullmatch(r"/api/apps/([^/]+)/(start|stop|open|folder|select)", path)
        if not m:
            return self.send_error(HTTPStatus.NOT_FOUND)
        try:
            return self._app_action(m.group(1), m.group(2), body)
        except (ValueError, OSError) as e:
            return self._json({"ok": False, "error": str(e)}, HTTPStatus.BAD_REQUEST)

    @_storage_write
    def _app_action(self, app_id: str, action: str, body: dict) -> None:
        """Resolve the registration under the same lock as the ensuing action."""
        app = get_app(app_id)
        if not app:
            return self._json({"ok": False, "error": t("not_registered")}, HTTPStatus.NOT_FOUND)
        if action in ("open", "folder") and app.get("invalid"):
            return self._json({"ok": False, "error": t("invalid_entry_detail", detail=" / ".join(app["invalid"]))},
                              HTTPStatus.BAD_REQUEST)
        if action == "start":
            preset, model = self._choice(app, body)
            return self._json(start_app(app, preset or None, model or None))
        if action == "select":
            preset, model = self._choice(app, body)
            _save_selection(app["id"], preset, model)
            return self._json({"ok": True})
        if action == "stop":
            return self._json(stop_app(app))
        if action == "open" and app.get("url"):
            webbrowser.open(app["url"])
            return self._json({"ok": True})
        if action == "folder":
            open_path(app["cwd"])
            return self._json({"ok": True})
        return self._json({"ok": False}, HTTPStatus.BAD_REQUEST)

    def _static(self, path: str):
        if path == "/":
            path = "/index.html"
        target = (STATIC_DIR / path.lstrip("/")).resolve()
        if STATIC_DIR not in target.parents or not target.is_file():
            return self.send_error(HTTPStatus.NOT_FOUND)
        ctype = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
                 ".svg": "image/svg+xml", ".png": "image/png"}.get(target.suffix, "application/octet-stream")
        body = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


@_storage_write
def write_info(port: int) -> None:
    info = {"install_dir": str(APP_DIR), "port": port, "version": read_version()}
    if FROZEN:
        info["exe"] = sys.executable
    else:
        info["cli"] = str(APP_DIR / "launcher.py")
    _write_json(INFO_FILE, info)


def make_server(port: int) -> LauncherServer:
    """Bind a private listener and publish the CLI and port metadata."""
    ensure_home()
    server = LauncherServer(port)
    try:
        write_info(server.server_port)
    except OSError:
        server.server_close()
        raise
    return server


def serve(port: int, open_browser: bool) -> None:
    """Start the launcher and give its user an authenticated browser URL."""
    with make_server(port) as server:
        address = f"http://127.0.0.1:{server.server_port}/"
        print(f"AI Launcher {read_version()}: {address}  (registry: {APPS_DIR})", flush=True)
        # Existing Windows sign-in entries may already use pythonw without --open.
        if open_browser or sys.stdout is None:
            webbrowser.open_new_tab(server.session_url())
        else:
            print(t("private_url", url=server.session_url()), flush=True)

        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


# ---------- CLI ----------

def cmd_add(args) -> int:
    raw = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
    entry = json.loads(raw)
    errs = validate_entry(entry) or check_command(entry)
    if errs:
        print("NG\n- " + "\n- ".join(errs), file=sys.stderr)
        return 1
    with _storage_lock():
        ensure_home()
        dest = entry_path(entry["id"])
        if dest.exists() and not args.replace:
            print("NG\n- " + t("cli_exists", id=entry["id"]), file=sys.stderr)
            return 1
        if dest.exists():
            HISTORY_DIR.mkdir(parents=True, exist_ok=True)
            shutil.copy2(dest, HISTORY_DIR / f"{entry['id']}-{datetime.now():%Y%m%d-%H%M%S-%f}.json")
        _write_entry(entry)
    print(f"OK {dest}")
    return 0


@_storage_write
def cmd_remove(args) -> int:
    if not ID_RE.match(args.id):
        print("NG " + t("bad_id"), file=sys.stderr)
        return 1
    src = APPS_DIR / f"{args.id}.json"
    if not src.exists():
        print("NG " + t("cli_not_registered", id=args.id), file=sys.stderr)
        return 1
    REMOVED_DIR.mkdir(parents=True, exist_ok=True)
    dest = REMOVED_DIR / f"{args.id}-{datetime.now():%Y%m%d-%H%M%S-%f}.json"
    shutil.move(str(src), dest)
    print("OK " + t("cli_moved", dest=dest))
    return 0


def cmd_list(args) -> int:
    apps = load_apps()
    if args.json:
        print(json.dumps(apps, ensure_ascii=False, indent=2))
        return 0
    for a in apps:
        mark = "NG" if a.get("invalid") else "  "
        print(f"{mark} {a['id']:<28} {a.get('category', ''):<8} {a.get('kind', ''):<9} {a.get('name', '')}")
        for e in a.get("invalid", []):
            print(f"     - {e}")
    return 0


def cmd_validate(args) -> int:
    targets = [Path(args.file)] if args.file else sorted(APPS_DIR.glob("*.json"))
    bad = 0
    for f in targets:
        try:
            errs = validate_entry(json.loads(f.read_text(encoding="utf-8")))
        except (OSError, json.JSONDecodeError) as e:
            errs = [str(e)]
        print(("NG " if errs else "OK ") + str(f))
        for e in errs:
            print(f"   - {e}")
        bad += bool(errs)
    return 1 if bad else 0


def cmd_schema(args) -> int:
    print(json.dumps({"registry_dir": str(APPS_DIR), "categories": load_categories(), "fields": SCHEMA}, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    recover_update_on_start()
    p = argparse.ArgumentParser(prog="launcher.py", description=f"AI Launcher {read_version()}")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("serve", help=t("cli_serve"))
    s.add_argument("--port", type=int, default=DEFAULT_PORT)
    s.add_argument("--open", action="store_true", help=t("cli_open"))
    a = sub.add_parser("add", help=t("cli_add"))
    a.add_argument("file")
    a.add_argument("--replace", action="store_true")
    r = sub.add_parser("remove", help=t("cli_remove"))
    r.add_argument("id")
    ls = sub.add_parser("list", help=t("cli_list"))
    ls.add_argument("--json", action="store_true")
    v = sub.add_parser("validate", help=t("cli_validate"))
    v.add_argument("file", nargs="?")
    sub.add_parser("schema", help=t("cli_schema"))
    args = p.parse_args()
    if args.cmd == "serve":
        serve(args.port, args.open)
        return 0
    return {"add": cmd_add, "remove": cmd_remove, "list": cmd_list, "validate": cmd_validate, "schema": cmd_schema}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
