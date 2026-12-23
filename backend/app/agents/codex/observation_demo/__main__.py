"""Run one read-only, synthetic Codex smoke and export a redacted report."""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from threading import Timer
from uuid import uuid4

from agenticache.read_shadow import CacheEngine
from agenticache.storage.sqlite_read_decisions import SqliteReadDecisionStore

from .observation import CodexObservation

ROOT = Path(__file__).resolve().parents[5]
PRIVATE = ROOT / "backend" / ".local" / "action-cache"
PROMPT = (
    "Inspect the fictitious quotation repository using only the cachesec_fixture tools. "
    "Locate the definition of review_expiration and explain its treatment of a missing "
    "date from the current source. Do not edit files or use shell commands."
)
SUPPORTED = "codex-cli 0.164.0"


def codex_command():
    launcher = shutil.which("codex")
    if not launcher:
        raise ValueError("Codex CLI is missing")
    path = Path(launcher)
    if path.suffix.lower() in (".cmd", ".bat", ".ps1"):
        package = path.parent / "node_modules/@openai/codex/node_modules/@openai"
        binaries = list(package.glob("codex-win32-*/vendor/*/bin/codex.exe"))
        if len(binaries) != 1:
            raise ValueError("Cannot resolve a unique native Codex executable")
        return [str(binaries[0])]
    return [str(path)]


def run(*, json_report=False):
    command = codex_command()
    version = subprocess.check_output(command + ["--version"], text=True, timeout=20).strip()
    if version != SUPPORTED:
        raise ValueError(f"Expected {SUPPORTED}; found {version}")
    PRIVATE.mkdir(parents=True, exist_ok=True)
    observer = CodexObservation(
        CacheEngine(SqliteReadDecisionStore(PRIVATE / "experience.sqlite"))
    )
    # These TOML values are controlled by this launcher; never interpolate user input or a shell.
    server = Path(__file__).with_name("tool_server.py")
    fixture_args = json.dumps(["-E", "-s", str(server)], ensure_ascii=False)
    config = [
        "-c",
        f"mcp_servers.cachesec_fixture.command={json.dumps(sys.executable)}",
        "-c",
        f"mcp_servers.cachesec_fixture.args={fixture_args}",
        "-c",
        "mcp_servers.cachesec_fixture.required=true",
    ]
    flags = [
        arg
        for feature in ("apps", "plugins", "hooks", "shell_tool", "unified_exec")
        for arg in ("--disable", feature)
    ]
    result_code = 1
    try:
        with tempfile.TemporaryDirectory(prefix="cachesec-observe-") as work:
            args = [
                *command,
                "exec",
                "--ignore-user-config",
                "--ephemeral",
                "--json",
                "--skip-git-repo-check",
                "--sandbox",
                "read-only",
                *flags,
                *config,
                PROMPT,
            ]
            # No history, source, paths, raw model text or stderr is exported in the report.
            with subprocess.Popen(
                args,
                cwd=work,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                encoding="utf-8",
            ) as child:
                deadline = Timer(120, child.kill)
                deadline.start()
                try:
                    for line in child.stdout:
                        observer.consume(json.loads(line))
                    result_code = child.wait()
                finally:
                    deadline.cancel()
                    if child.poll() is None:
                        child.kill()
    except (ValueError, KeyError, TypeError, OSError, subprocess.TimeoutExpired):
        observer.failed = True
        print("Failed to complete or decode the Codex stream.", file=sys.stderr)
    report = observer.finish(result_code)
    report.update({"cli_version": version, "run_id": str(uuid4())})
    output = PRIVATE / (report["run_id"] + ".json")
    with output.open("x", encoding="utf-8") as file:
        json.dump(report, file, indent=2)
    if json_report:
        print(json.dumps(report))
    else:
        print(f"{report['status']} | {len(observer.events)} events | {output}")
    if not report["observed_search_read"]:
        print("No complete search -> read decision observed.", file=sys.stderr)
        return 1
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--live",
        action="store_true",
        required=True,
        help="Use your Codex login and send only the built-in synthetic task.",
    )
    parser.add_argument("--json-report", action="store_true", help="Emit sanitized JSON to stdout.")
    options = parser.parse_args()
    try:
        return run(json_report=options.json_report)
    except (ValueError, OSError, subprocess.SubprocessError) as error:
        print(error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
