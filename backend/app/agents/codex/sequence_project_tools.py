"""Agent writes are published only to its owned experiment branch, never to the baseline."""

from app.agents.codex.control_tools import ToolFailure
from app.agents.codex.local_project_tools import LocalProjectTools
from app.projects.local_project_writer import LocalProjectWriter, ProjectWriteUnknown
from app.projects.snapshot_models import SourceChanged, SourceLimitExceeded


class SequenceProjectTools(LocalProjectTools):
    sequence_workspace = True

    def __init__(self, token, workspace, branch, emit, cancelled):
        self.workspace, self.branch = workspace, branch
        source = workspace.branch_source(branch)
        super().__init__(token, workspace.binding(branch), emit, cancelled, source=source)
        self.config["local_staged_edits"] = False
        self.config["sequence_workspace"] = True

    def _execute(self, name, args):
        if name == "list_files":
            return {
                **super()._execute(name, args),
                "write_tool": "write_file",
                "write_mode": "persistent-branch",
            }
        if name != "write_file":
            return super()._execute(name, args)
        if not isinstance(args, dict) or set(args) != {"path", "content"}:
            raise ToolFailure("INVALID_ARGUMENTS")
        path, content = args["path"], args["content"]
        self.source.write_path(self.binding["project_id"], path)
        if path in self.contents and path not in self.read_paths:
            raise ToolFailure("READ_BEFORE_EDIT_REQUIRED")
        try:
            saved = LocalProjectWriter(self.source).write(self.binding, path, content)
            try:
                self.workspace.update(self.branch, saved["binding"])
            except Exception as error:
                raise ProjectWriteUnknown("Workspace metadata acknowledgement failed") from error
        except SourceChanged:
            raise ToolFailure("STALE_SNAPSHOT") from None
        except SourceLimitExceeded:
            raise ToolFailure("PROJECT_SOURCE_LIMIT") from None
        except ProjectWriteUnknown:
            raise ToolFailure("PROJECT_WRITE_UNKNOWN") from None
        self.binding = saved["binding"]
        self.snapshot = self.binding["snapshot"]
        self.snapshot_id = self.snapshot["snapshot_id"]
        self.contents = self.source.verify(self.binding["project_id"], self.binding)
        self.read_paths.discard(path)
        self.edits += 1
        self.emit(
            "workspace_saved",
            {
                "sequence_id": self.workspace.id,
                "project_id": self.binding["project_id"],
                "path": path,
                "manifest_digest": self.snapshot["manifest_digest"],
                "snapshot_id": self.snapshot_id,
                "location": self.workspace.location(self.branch),
            },
        )
        return {
            "status": "saved",
            "path": path,
            "digest": next(
                file["digest"] for file in self.snapshot["files"] if file["path"] == path
            ),
        }
