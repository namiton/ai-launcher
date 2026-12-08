"""Regression tests for launcher authentication, shared storage, and updates."""
from __future__ import annotations

import importlib
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import types
import unittest
import zipfile
from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
from http.client import HTTPConnection
from pathlib import Path
from unittest.mock import call, patch
from urllib.parse import parse_qs, urlsplit

import launcher


@contextmanager
def running_server() -> Iterator[launcher.LauncherServer]:
    """Run an isolated HTTP listener for a test."""
    with launcher.LauncherServer(0) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server
        finally:
            server.shutdown()
            thread.join()


def session_headers(server: launcher.LauncherServer) -> dict[str, str]:
    """Read the credential from the fixture's own launch URL."""
    token = parse_qs(urlsplit(server.session_url()).fragment)["session"][0]
    return {"X-AI-Launcher-Session": token}


def request(
    server: launcher.LauncherServer,
    method: str,
    path: str,
    headers: dict[str, str] | None = None,
    body: bytes | None = None,
) -> tuple[int, bytes]:
    """Send one request to the test listener."""
    connection = HTTPConnection("127.0.0.1", server.server_port, timeout=3)
    try:
        connection.request(method, path, body, headers or {})
        response = connection.getresponse()
        return response.status, response.read()
    finally:
        connection.close()


def release_archive(files: dict[str, bytes]) -> bytes:
    """Build a source archive fixture in memory."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, contents in files.items():
            archive.writestr(f"release/{name}", contents)
    return buffer.getvalue()


class LauncherSecurityTests(unittest.TestCase):
    """Exercise launcher boundaries with isolated registry and install fixtures."""

    def setUp(self) -> None:
        """Keep any on-disk test fixtures in the workspace's review folder."""
        review = Path(__file__).resolve().parents[1] / "ToDelete"
        review.mkdir(exist_ok=True)
        workspace = Path(tempfile.mkdtemp(prefix="launcher-tests-", dir=review))

        # All server and subprocess writes must stay inside this fixture.
        self.registry = workspace / "registry"

        # Updates may only touch fixture files.
        self.installation = workspace / "installation"
        self.installation.mkdir()
        (self.installation / "VERSION").write_text("1.0.0\n", encoding="utf-8")
        (self.installation / "launcher.py").write_bytes(b"old\n")
        fixtures = ExitStack()
        self.addCleanup(fixtures.close)
        fixtures.enter_context(patch.multiple(
            launcher,
            HOME=self.registry,
            APPS_DIR=self.registry / "apps",
            LOGS_DIR=self.registry / "logs",
            SETTINGS_FILE=self.registry / "settings.json",
            CATEGORIES_FILE=self.registry / "categories.json",
            STATE_FILE=self.registry / "state.json",
            SELECTION_FILE=self.registry / "selection.json",
            LAST_PRESET_FILE=self.registry / "last_preset.json",
            BACKUPS_DIR=self.registry / "backups",
            INFO_FILE=self.registry / "launcher.json",
            APP_DIR=self.installation,
            VERSION_FILE=self.installation / "VERSION",
            _update_cache={},
        ))
        fixtures.enter_context(patch.object(launcher, "startup_enabled", return_value=False))

    def test_reads_and_writes_require_the_session(self) -> None:
        """Keep registry reads and state changes behind the same private session."""
        with running_server() as server:
            self.assertEqual(request(server, "GET", "/")[0], 200)
            for path in ("/api/apps", "/api/apps/sample/entry", "/api/apps/sample/log", "/api/settings"):
                self.assertEqual(request(server, "GET", path)[0], 403)

            self.assertEqual(request(server, "POST", "/api/settings", {"X-AI-Launcher": "1"})[0], 403)
            self.assertFalse(launcher.SETTINGS_FILE.exists())
            headers = session_headers(server)
            self.assertEqual(request(server, "GET", "/api/settings", headers)[0], 200)
            bad_headers = {**headers, "X-AI-Launcher": "1", "Content-Length": "-1"}
            self.assertEqual(request(server, "POST", "/api/settings", bad_headers)[0], 400)
            self.assertFalse(launcher.SETTINGS_FILE.exists())
            status, payload = request(
                server, "POST", "/api/settings", {**headers, "X-AI-Launcher": "1"}, b'{"theme":"dark"}',
            )
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(payload)["settings"]["theme"], "dark")

    def test_restart_rejects_the_previous_session(self) -> None:
        """Replace rather than reuse the credential on a server restart."""
        with running_server() as server:
            previous_headers = session_headers(server)
        with running_server() as restarted:
            self.assertEqual(request(restarted, "GET", "/api/settings", previous_headers)[0], 403)
            self.assertEqual(request(restarted, "GET", "/api/settings", session_headers(restarted))[0], 200)

    def test_desktop_binds_its_own_server(self) -> None:
        """Skip a port already bound by a different process or server."""
        with patch.dict(sys.modules, {"webview": types.ModuleType("webview")}):
            desktop = importlib.import_module("desktop")
        with launcher.LauncherServer(0) as occupied:
            with patch.object(desktop, "PORT_RANGE", (occupied.server_port, 0)):
                with desktop._start_server() as owned:
                    try:
                        self.assertNotEqual(owned.server_port, occupied.server_port)
                        self.assertEqual(json.loads(launcher.INFO_FILE.read_text(encoding="utf-8"))["port"], owned.server_port)
                    finally:
                        owned.shutdown()

    def test_shared_settings_lock_serializes_processes(self) -> None:
        """Keep updates from two processes in the same registry."""
        command = (
            "import launcher; print('ready', flush=True); "
            "launcher.save_settings({'theme': 'dark'}); print('done', flush=True)"
        )
        environment = {**os.environ, "AI_LAUNCHER_HOME": str(self.registry)}
        with ExitStack() as resources:
            with launcher._storage_lock():
                child = resources.enter_context(subprocess.Popen(
                    [sys.executable, "-B", "-c", command],
                    env=environment,
                    cwd=Path(launcher.__file__).resolve().parent,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                ))
                self.assertEqual(child.stdout.readline().strip(), "ready")
                with self.assertRaises(subprocess.TimeoutExpired):
                    child.wait(timeout=0.4)
                launcher.save_settings({"language": "ja"})
            output, errors = child.communicate(timeout=15)
            self.assertEqual(child.returncode, 0, errors)
            self.assertEqual(output.strip(), "done")

        settings = launcher.load_settings()
        self.assertEqual((settings["language"], settings["theme"]), ("ja", "dark"))

    def test_failed_settings_replace_preserves_previous_file(self) -> None:
        """Leave a complete prior JSON document when replacement fails."""
        launcher.save_settings({"theme": "dark"})
        with patch.object(launcher, "_replace_file", side_effect=OSError("replace failed")):
            with self.assertRaises(OSError):
                launcher.save_settings({"theme": "light"})
        self.assertEqual(launcher.load_settings()["theme"], "dark")

    def test_tracking_uses_shared_state_after_another_server_stops_a_tool(self) -> None:
        """Do not reuse a process handle after another server clears the record."""
        process = types.SimpleNamespace(pid=12345, poll=lambda: None)
        with patch.dict(launcher._procs, {"sample": process}):
            launcher.save_state({"sample": process.pid})
            self.assertEqual(launcher.tracked_pid("sample"), process.pid)
            launcher.save_state({})
            self.assertIsNone(launcher.tracked_pid("sample"))

    def test_update_rechecks_the_release_commit(self) -> None:
        """Require a new confirmation when the release or its tag changes."""
        launcher.save_settings({"update_repo": "owner/project"})
        release = b'{"tag_name": "v2.0.0"}'
        with patch.object(launcher, "_github", side_effect=[release, b"a" * 40, release, b"b" * 40]) as github:
            checked = launcher.check_update(force=True)
            self.assertEqual(checked["commit"], "a" * 40)
            self.assertEqual(
                github.call_args,
                call("https://api.github.com/repos/owner/project/commits/tags%2Fv2.0.0", 256,
                     accept="application/vnd.github.sha"),
            )
            with patch.object(launcher, "_apply_zip_update") as apply_zip, self.assertRaises(launcher.UpdateError):
                launcher.apply_update(checked)
            apply_zip.assert_not_called()

    def test_git_update_fetches_and_merges_only_the_release_commit(self) -> None:
        """Use the checked repository and object for both fetch and merge."""
        commit = "a" * 40
        git_root = self.installation / ".git"
        locations = f"{git_root}\n{git_root}\n{self.installation}"
        with patch.object(launcher, "_git", side_effect=[locations, "", "", "", "2.0.0", ""]) as git:
            backup = launcher._apply_git_update("owner/project", commit, "2.0.0")
        self.assertIn(
            call("fetch", "--no-tags", "--no-write-fetch-head", "--no-recurse-submodules",
                 "https://github.com/owner/project.git", commit),
            git.call_args_list,
        )
        self.assertEqual(git.call_args, call("merge", "--ff-only", commit))
        self.assertEqual((backup / "VERSION").read_text(encoding="utf-8").strip(), "1.0.0")

    def test_zip_validates_before_publishing_and_restores_on_failure(self) -> None:
        """Reject invalid releases and restore file contents after a write error."""
        commit = "a" * 40
        files = {
            "launcher.py": b"new\n",
            "static/app.js": b"new",
            "static/index.html": b"new",
            "VERSION": b"2.0.0\n",
        }
        with patch.object(launcher, "_github", return_value=release_archive(files)) as github:
            with patch.object(launcher, "UPDATE_MAX_EXPANDED_BYTES", 1):
                with self.assertRaises(launcher.UpdateError):
                    launcher._apply_zip_update("owner/project", commit, "2.0.0")
            with self.assertRaises(launcher.UpdateError):
                launcher._apply_zip_update("owner/project", commit, "2.0.1")
            self.assertEqual((self.installation / "launcher.py").read_bytes(), b"old\n")

            replace = launcher._replace_file

            def reject_version(source: Path, destination: Path) -> None:
                if destination == self.installation / "VERSION":
                    raise OSError("version marker replacement failed")
                replace(source, destination)

            with patch.object(launcher, "_replace_file", side_effect=reject_version):
                with self.assertRaises(OSError):
                    launcher._apply_zip_update("owner/project", commit, "2.0.0")
            self.assertEqual((self.installation / "launcher.py").read_bytes(), b"old\n")
            self.assertFalse((self.installation / "static" / "app.js").exists())
            self.assertEqual(launcher.read_version(), "1.0.0")

            backup = launcher._apply_zip_update("owner/project", commit, "2.0.0")
            self.assertEqual(launcher.read_version(), "2.0.0")
            self.assertEqual((self.installation / "launcher.py").read_bytes(), b"new\n")
            self.assertEqual((backup / "launcher.py").read_bytes(), b"old\n")
            github.assert_called_with(f"https://api.github.com/repos/owner/project/zipball/{commit}",
                                      launcher.UPDATE_MAX_BYTES)
