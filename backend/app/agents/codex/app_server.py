"""Pinned Codex app-server transport in an isolated, private host profile."""

import json
import os
import shutil
import subprocess
import tempfile
import threading
from concurrent.futures import Future
from pathlib import Path

from app.agents.codex.managed_profile import ManagedCodexProfile

VERSION = "codex-cli 0.164.0"


def login_path():
    return Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))) / "auth.json"


def uses_chatgpt_login():
    login = json.loads(login_path().read_text(encoding="utf-8"))
    mode = login.get("auth_mode")
    if mode == "apikey" and login.get("OPENAI_API_KEY"):
        return False
    if mode in {"chatgpt", "chatgptAuthTokens"} and login.get("tokens"):
        return True
    if mode is not None:
        raise RuntimeError("CODEX_LOGIN_UNSUPPORTED")
    if login.get("tokens") and login.get("OPENAI_API_KEY"):
        raise RuntimeError("CODEX_LOGIN_AMBIGUOUS")
    if login.get("tokens"):
        return True
    if login.get("OPENAI_API_KEY"):
        return False
    raise RuntimeError("CODEX_LOGIN_REQUIRED")


def executable():
    launcher = shutil.which("codex")
    if not launcher:
        raise RuntimeError("CODEX_NOT_INSTALLED")
    path = Path(launcher)
    if path.suffix.lower() in {".cmd", ".bat", ".ps1"}:
        binaries = list(
            (path.parent / "node_modules/@openai/codex/node_modules/@openai").glob(
                "codex-win32-*/vendor/*/bin/codex.exe"
            )
        )
        if len(binaries) != 1:
            raise RuntimeError("CODEX_EXECUTABLE_AMBIGUOUS")
        path = binaries[0]
    if subprocess.check_output([str(path), "--version"], text=True, timeout=15).strip() != VERSION:
        raise RuntimeError("CODEX_VERSION_MISMATCH")
    return str(path)


class AppServer:
    def __init__(
        self, private_root, notification, server_request, failed, *, gateway=None, profile_key=None
    ):
        self.notification, self.server_request, self.failed = notification, server_request, failed
        self.gateway = gateway
        self.pending, self.sequence = {}, 0
        self.lock = threading.RLock()
        self.directory = (
            ManagedCodexProfile(Path(private_root), profile_key)
            if profile_key
            else tempfile.TemporaryDirectory(prefix="host-", dir=private_root)
        )
        try:
            self._launch()
        except Exception:
            self.directory.cleanup()
            raise

    def _launch(self):
        home = Path(self.directory.name)
        # Keep the user's config, MCP servers, hooks, plugins and sessions out of this host.
        # Only the existing local login is copied; it is never passed to tools/model/browser.
        login = login_path()
        if not login.is_file():
            self.directory.cleanup()
            raise RuntimeError("CODEX_LOGIN_REQUIRED")
        shutil.copyfile(login, home / "auth.json")
        os.chmod(home / "auth.json", 0o600)
        configuration = 'web_search = "disabled"\n'
        if self.gateway:
            configuration += (
                '[model_providers.cachesec_boundary]\nname = "AgentiCache private boundary"\n'
                'wire_api = "responses"\nrequires_openai_auth = true\nsupports_websockets = false\n'
                "request_max_retries = 0\nstream_max_retries = 0\n"
                "base_url = " + json.dumps(self.gateway.base_url) + "\n"
            )
        (home / "config.toml").write_text(configuration, encoding="utf-8")
        work = home / "workspace"
        work.mkdir()
        self.cwd = str(work)
        flags = [
            arg
            for feature in (
                "apps",
                "plugins",
                "hooks",
                "shell_tool",
                "unified_exec",
                "multi_agent",
                "multi_agent_v2",
                "browser_use",
                "computer_use",
                "view_image",
                "code_mode",
                "skill_search",
                "enable_request_compression",
            )
            for arg in ("--disable", feature)
        ]
        allowed = {
            "PATH",
            "PATHEXT",
            "SYSTEMROOT",
            "SYSTEMDRIVE",
            "WINDIR",
            "COMSPEC",
            "TEMP",
            "TMP",
            "TMPDIR",
            "HOME",
            "USERPROFILE",
            "APPDATA",
            "LOCALAPPDATA",
            "PROGRAMFILES",
            "PROGRAMFILES(X86)",
            "PROGRAMDATA",
            "USERNAME",
            "LANG",
            "LC_ALL",
            "NUMBER_OF_PROCESSORS",
        }
        env = {k: v for k, v in os.environ.items() if k.upper() in allowed}
        env["CODEX_HOME"] = str(home)
        self.process = subprocess.Popen(
            [executable(), "app-server", *flags],
            cwd=work,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            encoding="utf-8",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        threading.Thread(target=self._read, daemon=True).start()

    def send(self, message):
        with self.lock:
            self.process.stdin.write(json.dumps(message) + "\n")
            self.process.stdin.flush()

    def call(self, method, params):
        with self.lock:
            self.sequence += 1
            identifier = self.sequence
            future = Future()
            self.pending[identifier] = future
            self.send({"id": identifier, "method": method, "params": params})
        return future.result(timeout=40)

    def _read(self):
        try:
            for line in self.process.stdout:
                if len(line) > 2_000_000:
                    raise RuntimeError("CODEX_EVENT_LIMIT")
                message = json.loads(line)
                if "method" in message:
                    if "id" in message:
                        threading.Thread(
                            target=self.server_request, args=(message,), daemon=True
                        ).start()
                    else:
                        self.notification(message)
                else:
                    with self.lock:
                        future = self.pending.pop(message.get("id"), None)
                    if future:
                        if "error" in message:
                            future.set_exception(RuntimeError("CODEX_PROTOCOL_ERROR"))
                        else:
                            future.set_result(message.get("result"))
        except Exception:
            pass
        finally:
            with self.lock:
                for future in self.pending.values():
                    future.set_exception(RuntimeError("CODEX_DISCONNECTED"))
                self.pending.clear()
            self.failed()

    def close(self):
        if self.process.poll() is None:
            self.process.stdin.close()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=5)
        self.directory.cleanup()
