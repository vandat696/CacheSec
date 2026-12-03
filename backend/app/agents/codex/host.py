"""JSON-lines host: stdin commands, stdout filtered trace. No credential in argv."""

import json
import sys
import threading
import time
from pathlib import Path

from app.agents.codex.app_server import VERSION, AppServer
from app.agents.codex.control_tools import ControlTools, ToolFailure, specifications
from cachesec.live_tool_shadow import LiveToolShadow

INSTRUCTIONS = """You are the coding agent in CacheSec Workspace. Respond in Vietnamese.
Use the provided tools to inspect the authorized quotation repository and perform the user's task.
Source exists only through these tools. Start by listing/searching/reading files as needed.
Only quotation_validation.py can be proposed for editing.
Read before editing; preserve unrelated code.
For a requested change, use propose_change then run_tests; inspect failures and correct when needed.
Explain actual outcomes; never invent tool results.
Ask the user in your response when scope is unclear.
There are no shell, network, deployment, approval or source-write tools.
Human reviews the proposal in Workspace.
Do not delegate. Limit edits to three revisions per turn. Keep progress messages concise.
"""


class CodexHost:
    def __init__(self, setup):
        self.cancelled = threading.Event()
        self.closed = False
        self.output_lock = threading.Lock()
        self.shadow = LiveToolShadow(self.emit)
        self.turn = None
        self.started = None
        self.thread = None
        self.calls = set()
        self.count = 0
        self.completed_turns = set()
        self.tools = ControlTools(setup["token"], setup["snapshot_id"], self.emit, self.cancelled)
        root = Path(__file__).resolve().parents[3] / ".local/codex-agent"
        root.mkdir(parents=True, exist_ok=True)
        self.server = AppServer(root, self.notification, self.tool, self.failed)
        try:
            self.initialize()
        except Exception:
            self.close()
            raise
        threading.Thread(target=self.watchdog, daemon=True).start()

    def initialize(self):
        self.server.call(
            "initialize",
            {
                "clientInfo": {"name": "cachesec_workspace", "version": "0.1.0"},
                "capabilities": {"experimentalApi": True},
            },
        )
        self.server.send({"method": "initialized"})
        result = self.server.call(
            "thread/start",
            {
                "cwd": self.server.cwd,
                "sandbox": "read-only",
                "approvalPolicy": "never",
                "ephemeral": True,
                "environments": [],
                "runtimeWorkspaceRoots": [],
                "baseInstructions": INSTRUCTIONS,
                "developerInstructions": INSTRUCTIONS,
                "dynamicTools": specifications(),
                "experimentalRawEvents": False,
            },
        )
        self.thread = result["thread"]["id"]
        self.emit(
            "ready",
            {
                "thread_id": self.thread,
                "cli_version": VERSION,
                "model": result["model"],
                "snapshot_id": self.tools.snapshot_id,
                "manifest_digest": self.tools.snapshot["manifest_digest"],
            },
        )

    def watchdog(self):
        while not self.closed:
            time.sleep(5)
            if self.closed or self.started is None or self.cancelled.is_set():
                continue
            try:
                if time.monotonic() - self.started > 600:
                    raise ToolFailure("TURN_TIMEOUT")
                self.tools.check(source=False)
            except Exception:
                self.shadow.invalidate("authority_or_timeout")
                self.cancelled.set()
                self.emit("error", {"code": "TURN_AUTHORITY_OR_TIMEOUT"})
                try:
                    if self.turn:
                        self.server.call(
                            "turn/interrupt", {"threadId": self.thread, "turnId": self.turn}
                        )
                except Exception:
                    self.close()
                return

    def emit(self, kind, data):
        with self.output_lock:
            print(json.dumps({"kind": kind, "data": data, "at": time.time()}), flush=True)

    def failed(self):
        if not self.closed:
            self.shadow.invalidate("disconnected")
            self.shadow.finish("failed")
            self.cancelled.set()
            self.emit("error", {"code": "CODEX_DISCONNECTED"})

    def notification(self, message):
        method, params = message["method"], message.get("params", {})
        if method == "turn/started":
            self.turn = params["turn"]["id"]
            self.emit("turn", {"turn_id": self.turn, "status": "inProgress"})
        elif method == "turn/completed":
            value = params["turn"]
            self.shadow.finish(value["status"])
            self.completed_turns.add(value["id"])
            self.turn = None
            self.started = None
            self.emit("turn", {"turn_id": value["id"], "status": value["status"]})
        elif method == "item/agentMessage/delta":
            self.emit("message_delta", {"id": params["itemId"], "text": params["delta"]})
        elif method == "item/completed":
            item = params.get("item", {})
            if item.get("type") == "agentMessage":
                self.emit("message", {"id": item["id"], "text": item["text"]})
            elif item.get("type") not in {"userMessage", "reasoning", "dynamicToolCall"}:
                self.emit("activity", {"type": item.get("type", "unknown"), "status": "completed"})
        elif method == "thread/tokenUsage/updated":
            self.emit("usage", params.get("tokenUsage", {}))
        elif method == "error":
            self.shadow.invalidate("provider_error")
            self.emit("error", {"code": "CODEX_TURN_ERROR"})

    def tool(self, message):
        params = message.get("params", {})
        if message["method"] != "item/tool/call":
            self.server.send(
                {
                    "id": message["id"],
                    "error": {
                        "code": -32601,
                        "message": "Unsupported request; permission not granted",
                    },
                }
            )
            return
        call_id, name, args = params.get("callId"), params.get("tool"), params.get("arguments")
        if (
            params.get("threadId") != self.thread
            or params.get("turnId") != self.turn
            or call_id in self.calls
            or self.cancelled.is_set()
        ):
            self.shadow.invalidate("call_denied")
            result, success = {"error": "CALL_DENIED"}, False
        else:
            self.calls.add(call_id)
            self.count += 1
            self.shadow.requested(call_id, name)
            self.emit("tool_start", {"call_id": call_id, "tool": name, "arguments": args})
            try:
                if self.count > 30:
                    raise ToolFailure("TOOL_LIMIT")
                result = self.tools.execute(name, args)
                success = True
            except ToolFailure as error:
                self.shadow.invalidate("tool_error")
                result, success = {"error": str(error)}, False
            except Exception:
                self.shadow.invalidate("tool_error")
                result, success = {"error": "TOOL_FAILED"}, False
            self.emit(
                "tool_end", {"call_id": call_id, "tool": name, "success": success, "result": result}
            )
            outcome = str(result.get("status", "success")) if success else "failed"
            self.shadow.completed(call_id, name, outcome)
        self.server.send(
            {
                "id": message["id"],
                "result": {
                    "success": success,
                    "contentItems": [{"type": "inputText", "text": json.dumps(result)}],
                },
            }
        )

    def command(self, value):
        action = value.get("action")
        if action == "stop":
            self.shadow.invalidate("interrupted")
            self.cancelled.set()
            if self.turn:
                self.server.call("turn/interrupt", {"threadId": self.thread, "turnId": self.turn})
            self.emit("stopped", {})
            return
        prompt = value.get("prompt")
        if action != "send" or not isinstance(prompt, str) or not 1 <= len(prompt.strip()) <= 4000:
            raise ToolFailure("INVALID_COMMAND")
        if self.turn:
            self.tools.check()
            self.shadow.invalidate("steered")
            self.server.call(
                "turn/steer",
                {
                    "threadId": self.thread,
                    "expectedTurnId": self.turn,
                    "input": [{"type": "text", "text": prompt}],
                },
            )
        else:
            if self.tools.tool_lock.locked():
                raise ToolFailure("PREVIOUS_TOOL_STOPPING")
            self.cancelled.clear()
            self.tools.check()
            self.count = 0
            self.tools.edits = 0
            self.started = time.monotonic()
            self.shadow.begin()
            result = self.server.call(
                "turn/start",
                {
                    "threadId": self.thread,
                    "input": [{"type": "text", "text": prompt}],
                    "effort": "medium",
                },
            )
            self.turn = (
                result["turn"]["id"]
                if result["turn"]["status"] == "inProgress"
                and result["turn"]["id"] not in self.completed_turns
                else None
            )
        self.emit("user", {"text": prompt})

    def close(self):
        self.shadow.finish("closed")
        self.closed = True
        self.cancelled.set()
        self.server.close()


def main():
    host = None
    try:
        setup = json.loads(sys.stdin.readline())
        host = CodexHost(setup)
        for line in sys.stdin:
            try:
                value = json.loads(line)
                if value.get("action") == "close":
                    break
                host.command(value)
            except Exception as error:
                host.shadow.invalidate("command_error")
                code = str(error) if isinstance(error, ToolFailure) else (
                    "CODEX_RPC_TIMEOUT" if isinstance(error, TimeoutError)
                    else "CODEX_COMMAND_FAILED"
                )
                host.emit("error", {"code": code})
                if isinstance(error, TimeoutError):
                    break  # Unknown dispatch result: close instead of allowing a duplicate turn.
    except Exception:
        print(
            json.dumps(
                {"kind": "error", "data": {"code": "CODEX_START_FAILED"}, "at": time.time()}
            ),
            flush=True,
        )
    finally:
        if host:
            host.close()


if __name__ == "__main__":
    main()
