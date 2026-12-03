"""Agent tools with fixed Control endpoints, snapshot scope and current authority."""

import base64
import hashlib
import json
import threading
import time
import urllib.error
import urllib.request
from uuid import UUID, uuid4

EDITABLE = "backend/app/quotation_demo/business/quotation_validation.py"


class ToolFailure(Exception):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class ControlTools:
    def __init__(self, token, snapshot_id, emit, cancelled):
        self._token = token
        self.snapshot_id = str(UUID(snapshot_id))
        self.emit, self.cancelled = emit, cancelled
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
        self.revision = None
        self.edits = 0
        self.tool_lock = threading.Lock()
        self.repository = self.request("/repository")
        self.snapshot = self.request("/repository/snapshots/" + self.snapshot_id)
        self.config = self.request("/changes/config")
        if self.snapshot["repository_identity"] != self.repository["repository_identity"]:
            raise ToolFailure("SCOPE_MISMATCH")
        self.check()

    def request(self, path, body=None, *, post=False):
        headers = {"Authorization": "Bearer " + self._token}
        data = None
        if body is not None:
            data = json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        if post or body is not None:
            headers["Idempotency-Key"] = str(uuid4())
        request = urllib.request.Request(
            "http://127.0.0.1:8000/api/v1" + path,
            data=data,
            headers=headers,
            method="POST" if post or body is not None else "GET",
        )
        try:
            with self.opener.open(request, timeout=20) as response:
                if response.url != request.full_url:
                    raise ToolFailure("CONTROL_REDIRECT")
                raw = response.read(2_000_001)
                if len(raw) > 2_000_000:
                    raise ToolFailure("CONTROL_RESPONSE_LIMIT")
                envelope = json.loads(raw)
                if envelope["meta"]["contract_version"] != "v0.2":
                    raise ToolFailure("CONTROL_CONTRACT")
                return envelope["data"]
        except urllib.error.HTTPError as error:
            raise ToolFailure("CONTROL_HTTP_" + str(error.code)) from None
        except (OSError, ValueError, KeyError):
            raise ToolFailure("CONTROL_UNAVAILABLE") from None

    def check(self, *, source=True):
        if self.cancelled.is_set():
            raise ToolFailure("INTERRUPTED")
        repository = self.request("/repository")
        if repository != self.repository:
            raise ToolFailure("AUTHORITY_CHANGED")
        config = self.request("/agent/config")
        if not config.get("automation", {}).get("can_start"):
            raise ToolFailure("AGENT_DENIED")
        # Fresh capture detects changes to any source dependency before tools reuse the snapshot.
        if source:
            current = self.request("/repository/snapshots", post=True)
            if current["manifest_digest"] != self.snapshot["manifest_digest"]:
                raise ToolFailure("STALE_SNAPSHOT")

    def read(self, path):
        file = next((f for f in self.snapshot["files"] if f["path"] == path), None)
        if file is None:
            raise ToolFailure("PATH_DENIED")
        value = self.request(f"/repository/snapshots/{self.snapshot_id}/files/{file['file_id']}")
        content = base64.b64decode(value["content"], validate=True)
        if (
            len(content) != file["byte_size"]
            or "sha256:" + hashlib.sha256(content).hexdigest() != file["digest"]
        ):
            raise ToolFailure("SOURCE_INTEGRITY")
        if self.revision and path == EDITABLE:
            return self.revision["content"]
        return content.decode("utf-8")

    def execute(self, name, arguments):
        with self.tool_lock:
            self.check()
            result = self._execute(name, arguments)
            self.check()
            return result

    def _execute(self, name, args):
        if not isinstance(args, dict):
            raise ToolFailure("INVALID_ARGUMENTS")
        if name == "list_files" and not args:
            return {
                "snapshot_id": self.snapshot_id,
                "manifest_digest": self.snapshot["manifest_digest"],
                "files": self.snapshot["files"],
            }
        if name == "read_file" and set(args) == {"path"} and isinstance(args["path"], str):
            return {"path": args["path"], "content": self.read(args["path"])}
        if (
            name == "search_source"
            and set(args) == {"query"}
            and isinstance(args["query"], str)
            and 1 <= len(args["query"]) <= 200
        ):
            matches = []
            for file in self.snapshot["files"]:
                for number, line in enumerate(self.read(file["path"]).splitlines(), 1):
                    if args["query"].casefold() in line.casefold():
                        matches.append({"path": file["path"], "line": number, "text": line[:1000]})
            return {"matches": matches[:100], "truncated": len(matches) > 100}
        if (
            name == "propose_change"
            and set(args) == {"content"}
            and isinstance(args["content"], str)
            and len(args["content"].encode()) <= 65536
        ):
            if not self.config["can_propose"]:
                raise ToolFailure("PROPOSAL_DENIED")
            if self.edits >= 3:
                raise ToolFailure("REVISION_LIMIT")
            self.edits += 1
            if self.revision:
                path = f"/changes/proposals/{self.revision['proposal_id']}/revisions"
                body = {"expected_revision": self.revision["revision"], "content": args["content"]}
            else:
                path = "/changes/proposals"
                body = {"base_snapshot_id": self.snapshot_id, "content": args["content"]}
            self.revision = self.request(path, body)
            self.emit(
                "proposal",
                {key: self.revision[key] for key in ("proposal_id", "revision", "artifact_digest")},
            )
            return {
                key: self.revision[key]
                for key in ("proposal_id", "revision", "artifact_digest", "diff")
            }
        if name == "run_tests" and not args:
            if not self.revision or not self.config["can_test"]:
                raise ToolFailure("PROPOSAL_AND_TEST_PERMISSION_REQUIRED")
            job = self.request(
                f"/changes/proposals/{self.revision['proposal_id']}/tests",
                {"revision": self.revision["revision"]},
            )
            deadline = time.monotonic() + 180
            while job["status"] in {"queued", "preparing", "running"}:
                self.emit("test", job)
                if self.cancelled.wait(1):
                    raise ToolFailure("INTERRUPTED_TEST_MAY_CONTINUE")
                if time.monotonic() >= deadline:
                    raise ToolFailure("TEST_WAIT_TIMEOUT")
                self.check(source=False)
                job = self.request("/changes/tests/" + job["job_id"])
            self.emit("test", job)
            return job
        raise ToolFailure("TOOL_OR_ARGUMENTS_DENIED")


def specifications():
    definitions = (
        (
            "list_files",
            "List authorized source files in the current isolated snapshot (read-only).",
            {},
        ),
        (
            "search_source",
            "Search source text, returning paths and line numbers (read-only).",
            {"query": {"type": "string"}},
        ),
        (
            "read_file",
            "Read an authorized file, including the latest proposed edit (read-only).",
            {"path": {"type": "string"}},
        ),
        (
            "propose_change",
            "Save complete replacement content for quotation_validation.py as a separate revision. "
            "Does not write or deploy the running app.",
            {"content": {"type": "string"}},
        ),
        (
            "run_tests",
            "Run the fixed Docker test suite on the latest proposal and return real results. "
            "Does not deploy.",
            {},
        ),
    )
    return [
        {
            "type": "function",
            "name": name,
            "description": description,
            "inputSchema": {
                "type": "object",
                "properties": properties,
                "required": list(properties),
                "additionalProperties": False,
            },
        }
        for name, description, properties in definitions
    ]
