"""Scoped source reads and isolated edit buffers for a selected local project."""

import threading
import urllib.request

from app.agents.codex.control_tools import ControlTools, NoRedirect, ToolFailure
from app.agents.codex.source_read import merge_ranges, source_read, valid_read_arguments
from app.artifacts.blob_models import content_digest
from app.projects.local_project_source import LocalProjectSource
from app.projects.local_project_writer import editor_bytes
from app.projects.snapshot_models import SourceChanged


class LocalProjectTools(ControlTools):
    local_project = True

    def __init__(self, token, binding, emit, cancelled, *, source=None):
        self._token, self.binding = token, binding
        self.emit, self.cancelled = emit, cancelled
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        self.repository, self.snapshot = binding["repository"], binding["snapshot"]
        self.snapshot_id = self.snapshot["snapshot_id"]
        self.source = source if source is not None else LocalProjectSource()
        self.control_repository = self.request("/repository")
        self.config = {
            "can_propose": True,
            "can_test": False,
            "local_staged_edits": True,
            "control_authority": self.control_repository,
        }
        self.edits, self.tool_lock = 0, threading.Lock()
        self.staged = {}
        self.read_paths = set()
        self.read_coverage = {}
        self.check()

    def check(self, *, source=True):
        if self.cancelled.is_set():
            raise ToolFailure("INTERRUPTED")
        if self.request("/repository") != self.control_repository:
            raise ToolFailure("AUTHORITY_CHANGED")
        if not self.request("/agent/config").get("automation", {}).get("can_start"):
            raise ToolFailure("AGENT_DENIED")
        if source:
            try:
                self.contents = self.source.verify(self.binding["project_id"], self.binding)
            except SourceChanged:
                raise ToolFailure("STALE_SNAPSHOT") from None

    def _execute(self, name, args):
        if not isinstance(args, dict):
            raise ToolFailure("INVALID_ARGUMENTS")
        if name == "list_files" and not args:
            files = {f["path"]: dict(f) for f in self.snapshot["files"]}
            for path, raw in self.staged.items():
                files[path] = {
                    **files.get(path, {}),
                    "path": path,
                    "digest": content_digest(raw),
                    "byte_size": len(raw),
                }
            return {
                "snapshot_id": self.snapshot_id,
                "files": list(files.values()),
                "manifest_digest": self.snapshot["manifest_digest"],
            }
        if name == "read_file":
            if not valid_read_arguments(args):
                raise ToolFailure("INVALID_ARGUMENTS")
            contents = {**self.contents, **self.staged}
            if args["path"] not in contents:
                raise ToolFailure("PATH_DENIED")
            result = source_read(contents[args["path"]], args)
            receipt = result["read_receipt"]
            previous = self.read_coverage.get(args["path"])
            spans = previous[1] if previous and previous[0] == receipt["digest"] else ()
            spans = merge_ranges((*spans, (receipt["start_line"], receipt["end_line"])))
            self.read_coverage[args["path"]] = (receipt["digest"], spans)
            self.read_paths.discard(args["path"])
            if spans == ((1, receipt["total_lines"]),):
                self.read_paths.add(args["path"])
            return result
        if name == "write_file" and set(args) == {"path", "content"}:
            path, text = args["path"], args["content"]
            self.source.write_path(self.binding["project_id"], path)
            if (path in self.contents or path in self.staged) and path not in self.read_paths:
                raise ToolFailure("READ_BEFORE_EDIT_REQUIRED")
            raw = editor_bytes(text, self.contents.get(path))
            desired = {**self.contents, **self.staged, path: raw}
            if len(desired) > 256 or sum(map(len, desired.values())) > 20971520:
                raise ToolFailure("PROJECT_SOURCE_LIMIT")
            self.staged[path] = raw
            self.read_paths.discard(path)
            self.emit(
                "local_change",
                {
                    "project_id": self.binding["project_id"],
                    "base_manifest_digest": self.snapshot["manifest_digest"],
                    "path": path,
                    "content": raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n"),
                },
            )
            return {"status": "draft", "path": path, "digest": content_digest(raw)}
        if name == "search_source" and set(args) == {"query"} and isinstance(args["query"], str):
            if not 1 <= len(args["query"]) <= 200:
                raise ToolFailure("INVALID_ARGUMENTS")
            matches = []
            for path, raw in {**self.contents, **self.staged}.items():
                try:
                    lines = raw.decode("utf-8").splitlines()
                except UnicodeError:
                    continue
                for number, line in enumerate(lines, 1):
                    if args["query"].casefold() in line.casefold():
                        matches.append({"path": path, "line": number, "text": line[:1000]})
            return {"matches": matches[:100], "truncated": len(matches) > 100}
        raise ToolFailure("PROJECT_TOOL_UNAVAILABLE")


def write_specification():
    return {
        "type": "function",
        "name": "write_file",
        "description": (
            "Edit or create one UTF-8 file in this branch's isolated draft. "
            "Read existing files first. "
            "Does not save project source; the user opens and saves the draft in the editor."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
            "required": ["path", "content"],
            "additionalProperties": False,
        },
    }
