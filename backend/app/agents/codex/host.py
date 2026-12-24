"""JSON-lines host: stdin commands, stdout filtered trace. No credential in argv."""

import json
import os
import sys
import threading
import time
from pathlib import Path

from agenticache.live_tool_shadow import LiveToolShadow
from agenticache.storage.memory_action_decisions import MemoryActionDecisionStore
from agenticache.storage.sqlite_action_experiences import SqliteActionExperienceStore
from app.agents.codex import cache_binding
from app.agents.codex.action_advisor import (
    ADVICE_INSTRUCTIONS,
    CodexActionAdvisor,
    advice_specification,
    experience_scope,
)
from app.agents.codex.app_server import VERSION, AppServer, uses_chatgpt_login
from app.agents.codex.control_tools import ControlTools, ToolFailure, specifications
from app.agents.codex.model_gateway import ModelGateway, OpenAIResponsesUpstream, PreparedInference

INSTRUCTIONS = """You are the coding agent in AgentiCache Workspace. Respond in Vietnamese.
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
For a tool decision, return one tool call without accompanying prose. Read tools still execute live.
"""

LOCAL_PROJECT_INSTRUCTIONS = """You are the coding agent in AgentiCache Workspace.
Respond in Vietnamese.
Work only with the opened project through the provided tools. Inspect files as needed for the task.
Read existing files before editing. Use write_file to edit or create files in your isolated draft.
The read-only sandbox applies to built-in filesystem/shell access,
not to the provided write_file tool.
For implementation requests, call write_file; code pasted in chat is not an edit.
New paths do not need a prior read. Do not refuse provided-tool writes due to the read-only sandbox.
The user opens and saves drafts to real project files. Never claim a draft is saved or deployed.
Tests, shell, network, approval and deployment are unavailable in this project adapter.
Explain actual observations; never invent tool results or claim changes/tests were performed.
For a tool decision, return one tool call without accompanying prose. Read tools still execute live.
Do not delegate.
"""

SEQUENCE_PROJECT_INSTRUCTIONS = """You are the coding agent in AgentiCache Workspace.
Respond in Vietnamese. Continue the user's prompt sequence in your own isolated workspace.
Use only the provided project tools. Inspect relevant existing files before editing.
write_file saves a real file in this experiment branch. Read each existing file before rewriting it.
The read-only sandbox applies to built-in filesystem/shell access,
not to the provided write_file tool.
You can create files and nested folders using write_file with a relative file path.
For implementation requests, actually call write_file for the files needed.
Do not just paste code for the user to save. New files do not need a prior read.
Do not claim this workspace is read-only when write_file is available.
Only claim a file was saved after a successful write_file result.
If no file was saved, say so explicitly.
Preserve code from previous prompts and unrelated files.
Never access the other branch or baseline.
Do not claim tests or deployment. Shell, network, test, approval and deployment are unavailable.
For a tool decision return one tool call without prose. Read tools still execute live.
Do not delegate.
"""


def create_experience_store(root):
    return SqliteActionExperienceStore(root / "action-cache/decisions.sqlite3")


class CodexHost:
    def __init__(self, setup, *, emit=None, experiment_stop=None, tools_factory=None):
        self.event_sink = emit
        self.setup = setup
        self.tools_factory = tools_factory
        self.experiment_stop = experiment_stop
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
        self.tools = self.create_tools()
        self.experience_store = None
        local_project = getattr(self.tools, "local_project", False)
        self.gateway = ModelGateway(
            mode="verified" if setup.get("cache_mode") == "verified" else "off",
            cache=None if local_project else MemoryActionDecisionStore(),
            namespace=self.cache_namespace(),
            check=self.check_model,
            permitted=frozenset(f["path"] for f in self.tools.snapshot["files"]),
            upstream=OpenAIResponsesUpstream(chatgpt=uses_chatgpt_login()),
            emit=self.emit,
            verify_request=self.verify_model_request,
            dependency_digest=lambda: cache_binding.dependencies(self.tools),
            prepare_request=self.prepare_model_request,
            inference_finished=self.model_request_finished,
            ttl_seconds=cache_binding.EXACT_TTL_SECONDS,
        )
        root = Path(__file__).resolve().parents[3] / ".local/codex-agent"
        root.mkdir(parents=True, exist_ok=True)
        try:
            self.server = AppServer(
                root,
                self.notification,
                self.tool,
                self.failed,
                gateway=self.gateway,
                profile_key=self.cache_namespace()
                if getattr(self.tools, "local_project", False)
                else None,
            )
        except Exception:
            self.gateway.close()
            raise
        try:
            self.initialize()
        except Exception:
            self.close()
            raise
        threading.Thread(target=self.watchdog, daemon=True).start()

    def cache_namespace(self):
        return cache_binding.namespace(
            self.setup, self.tools, self.instructions(), self.tool_specifications(), VERSION
        )

    def create_tools(self):
        if getattr(self, "tools_factory", None):
            return self.tools_factory(self.emit, self.cancelled)
        if self.setup.get("local_project"):
            from app.agents.codex.local_project_tools import LocalProjectTools

            return LocalProjectTools(
                self.setup["token"], self.setup["local_project"], self.emit, self.cancelled
            )
        return ControlTools(
            self.setup["token"], self.setup["snapshot_id"], self.emit, self.cancelled
        )

    def instructions(self):
        if getattr(self.tools, "sequence_workspace", False):
            return SEQUENCE_PROJECT_INSTRUCTIONS + ADVICE_INSTRUCTIONS
        return (
            LOCAL_PROJECT_INSTRUCTIONS + ADVICE_INSTRUCTIONS
            if getattr(self.tools, "local_project", False)
            else INSTRUCTIONS
        )

    def tool_specifications(self):
        tools = specifications()
        if getattr(self.tools, "local_project", False):
            from app.agents.codex.local_project_tools import write_specification

            write = write_specification()
            if getattr(self.tools, "sequence_workspace", False):
                write = {
                    **write,
                    "description": (
                        "Create or edit a UTF-8 file in this branch's persistent workspace. "
                        "Read an existing file before editing. Saves the branch file; "
                        "never writes the baseline, tests or deploys."
                    ),
                }
            reads = [
                tool
                for tool in tools
                if tool["name"] in {"list_files", "search_source", "read_file"}
            ]
            reads = [
                {
                    **tool,
                    "inputSchema": {
                        **tool["inputSchema"],
                        "properties": {
                            **tool["inputSchema"]["properties"],
                            "start_line": {"type": "integer", "minimum": 1},
                            "end_line": {"type": "integer", "minimum": 1},
                        },
                    },
                    "description": (
                        "Read current source. Optional start_line/end_line select an inclusive "
                        "range; supply both. Whole-file replacement requires all current lines."
                    ),
                }
                if tool["name"] == "read_file"
                else tool
                for tool in reads
            ]
            if getattr(self.tools, "sequence_workspace", False):
                reads = [
                    {
                        **tool,
                        "description": (
                            "List source files in your writable experiment branch. "
                            "An empty list is an empty project, not a read-only restriction. "
                            "Use write_file to create the requested files."
                        ),
                    }
                    if tool["name"] == "list_files"
                    else tool
                    for tool in reads
                ]
            return reads + [write, advice_specification()]
        return tools

    def action_advisor(self):
        if not getattr(self.tools, "local_project", False):
            return None
        advisor = getattr(self.tools, "action_advisor", None)
        if advisor is None:

            def store():
                if self.experience_store is None:
                    root = Path(__file__).resolve().parents[3] / ".local"
                    self.experience_store = create_experience_store(root)
                return self.experience_store

            advisor = CodexActionAdvisor(
                self.tools,
                mode=lambda: self.gateway.mode,
                top_k=self.setup.get("advice_top_k", cache_binding.DEFAULT_TOP_K),
                scope=lambda: experience_scope(self.cache_namespace(), self.model),
                sharing=lambda: cache_binding.sharing_domain(
                    self.setup,
                    self.tools,
                    self.model,
                    VERSION,
                    self.instructions(),
                    self.tool_specifications(),
                ),
                store=store,
                emit=self.emit,
            )
            self.tools.action_advisor = advisor
        return advisor

    def prepare_model_request(self, request, decision_id):
        advisor = self.action_advisor()
        return (
            advisor.before_inference(request, decision_id)
            if advisor
            else PreparedInference(request)
        )

    def model_request_finished(self, *args, **kwargs):
        advisor = self.action_advisor()
        if advisor:
            advisor.inference_finished(*args, **kwargs)

    def check_model(self):
        if self.experiment_stop and self.experiment_stop.is_set():
            raise ToolFailure("INTERRUPTED")
        self.tools.check()
        if getattr(self.tools, "sequence_workspace", False):
            self.gateway.namespace = self.cache_namespace()
            self.gateway.permitted = frozenset(f["path"] for f in self.tools.snapshot["files"])

    def verify_model_request(self, request):
        if request.get("client_metadata", {}).get("thread_id") != self.thread:
            raise ToolFailure("CODEX_MODEL_REQUEST_SCOPE_CHANGED")

    def initialize(self):
        self.server.call(
            "initialize",
            {
                "clientInfo": {"name": "cachesec_workspace", "version": "0.1.0"},
                "capabilities": {"experimentalApi": True},
            },
        )
        self.server.send({"method": "initialized"})
        models = self.server.call("model/list", {})["data"]
        defaults = [model["model"] for model in models if model.get("isDefault")]
        if len(defaults) != 1:
            raise ToolFailure("CODEX_MODEL_UNAVAILABLE")
        self.model = defaults[0]
        self.start_thread()

    def start_thread(self):
        result = self.server.call(
            "thread/start",
            {
                "cwd": self.server.cwd,
                "model": self.model,
                "modelProvider": "cachesec_boundary",
                "sandbox": "read-only",
                "approvalPolicy": "never",
                "ephemeral": True,
                "environments": [],
                "runtimeWorkspaceRoots": [],
                "baseInstructions": self.instructions(),
                "developerInstructions": self.instructions(),
                "dynamicTools": self.tool_specifications(),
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
                "cache_mode": self.gateway.mode,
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
        if getattr(self, "event_sink", None):
            self.event_sink(kind, data)
            return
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
        if params.get("threadId", self.thread) != self.thread:
            return
        if method == "turn/started":
            self.turn = params["turn"]["id"]
            self.emit("turn", {"turn_id": self.turn, "status": "inProgress"})
        elif method == "turn/completed":
            value = params["turn"]
            advisor = self.action_advisor()
            if advisor:
                advisor.finish_turn(value["status"])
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
            code = getattr(getattr(self, "gateway", None), "last_failure", None)
            error = params.get("error", {})
            if (
                not code
                and isinstance(error, dict)
                and error.get("codexErrorInfo") == "usageLimitExceeded"
            ):
                code = "CODEX_QUOTA_EXCEEDED"
            if params.get("willRetry") is True and code != "CODEX_QUOTA_EXCEEDED":
                return
            self.shadow.invalidate("provider_error")
            self.emit("error", {"code": code or "CODEX_TURN_ERROR"})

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
            source = (
                self.gateway.decision_source(call_id, name, args)
                if getattr(self, "gateway", None)
                else "model"
            )
            self.emit(
                "tool_start",
                {
                    "call_id": call_id,
                    "tool": name,
                    "arguments": args,
                    "decision_source": source,
                    "decision_id": self.gateway.tool_decision_id(call_id)
                    if getattr(self, "gateway", None)
                    else None,
                },
            )
            tool_started = time.monotonic()
            advisor = self.action_advisor()
            before, cost = None, {}
            execution_success = False
            try:
                if self.count > 30:
                    raise ToolFailure("TOOL_LIMIT")
                before = advisor.before(args) if advisor and isinstance(args, dict) else None
                if getattr(self, "gateway", None):
                    cost = self.gateway.tool_evidence(call_id, name, args)
                if advisor:
                    advisor.chosen(cost.get("decision_id"), call_id, name, args, source)
                if name == "recall_actions" and advisor:
                    if args != {}:
                        raise ToolFailure("INVALID_ARGUMENTS")
                    result = advisor.recall()
                else:
                    result = self.tools.execute(name, args)
                execution_success = True
                cost["tool_ms"] = (time.monotonic() - tool_started) * 1000
                if getattr(self, "gateway", None):
                    self.gateway.tool_completed(
                        name,
                        args,
                        True,
                        call_id=call_id,
                        duration_ms=(time.monotonic() - tool_started) * 1000,
                    )
                if advisor and before and name != "recall_actions":
                    advisor.observe(
                        name,
                        args,
                        result,
                        True,
                        before=before,
                        evidence_id=call_id,
                        source=source,
                        cost=cost,
                    )
                success = True
            except ToolFailure as error:
                self.shadow.invalidate("tool_error")
                result, success = {"error": str(error)}, False
            except Exception:
                self.shadow.invalidate("tool_error")
                result, success = {"error": "TOOL_FAILED"}, False
            if (
                not execution_success
                and advisor
                and before
                and name in {"list_files", "read_file", "search_source"}
                and self.count <= 30
            ):
                try:
                    cost["tool_ms"] = (time.monotonic() - tool_started) * 1000
                    advisor.observe(
                        name,
                        args,
                        result,
                        False,
                        before=before,
                        evidence_id=call_id,
                        source=source,
                        cost=cost,
                    )
                except Exception:
                    self.emit("experience_error", {"code": "EXPERIENCE_RECORD_FAILED"})
            if advisor:
                advisor.tool_outcome(call_id, success, cost.get("tool_ms"))
            self.emit(
                "tool_end", {"call_id": call_id, "tool": name, "success": success, "result": result}
            )
            outcome = str(result.get("status", "success")) if success else "failed"
            self.shadow.completed(call_id, name, outcome)
            if not success and getattr(self, "gateway", None):
                self.gateway.tool_completed(
                    name,
                    args,
                    False,
                    call_id=call_id,
                    duration_ms=(time.monotonic() - tool_started) * 1000,
                )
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
            advisor = self.action_advisor()
            if advisor:
                advisor.begin_turn(prompt)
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
            if getattr(self, "gateway", None) and self.gateway.lock.locked():
                raise ToolFailure("PREVIOUS_MODEL_REQUEST_STOPPING")
            self.cancelled.clear()
            self.tools.check()
            advisor = self.action_advisor()
            if advisor:
                advisor.begin_turn(prompt)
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
        if getattr(self, "gateway", None):
            self.gateway.close()


def main():
    host = None
    try:
        setup = json.loads(sys.stdin.readline())
        setup["advice_top_k"] = os.getenv("AGENTICACHE_TOP_K", cache_binding.DEFAULT_TOP_K)
        if (
            setup.get("cache_mode") == "compare"
            and setup.get("sequence_id")
            and setup.get("local_project")
        ):
            from app.agents.codex.sequence_host import CodexSequenceHost

            host = CodexSequenceHost(setup)
        elif setup.get("cache_mode", "off") == "compare":
            from app.agents.codex.comparison_host import CodexComparisonHost

            host = CodexComparisonHost(setup)
        else:
            host = CodexHost(setup)
        for line in sys.stdin:
            try:
                value = json.loads(line)
                if value.get("action") == "close":
                    break
                host.command(value)
            except Exception as error:
                host.shadow.invalidate("command_error")
                code = (
                    str(error)
                    if isinstance(error, ToolFailure)
                    else (
                        "CODEX_RPC_TIMEOUT"
                        if isinstance(error, TimeoutError)
                        else "CODEX_COMMAND_FAILED"
                    )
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
