"""Exact-file source adapter for one fixed branch; paths never come from the browser."""

import base64
from uuid import UUID, uuid5

from app.artifacts.blob_models import content_digest
from app.artifacts.metadata_encoding import encode_metadata
from app.projects.local_project_source import LocalProjectSource
from app.projects.local_sequence_workspace import BRANCH_FOLDERS
from app.projects.project_catalog import _regular
from app.projects.snapshot_models import SourceChanged


class LocalSequenceSource:
    def __init__(self, workspace, branch):
        self.workspace, self.branch = workspace, branch
        self.physical = LocalProjectSource(workspace.root)
        self.branch_id = BRANCH_FOLDERS[branch]

    def folder(self, project_id):
        if project_id != self.workspace.project_id:
            raise ValueError("Wrong sequence project")
        for path in (self.workspace.root.parent.parent, self.workspace.root.parent):
            _regular(path, True)
        return self.physical.folder(self.branch_id)

    def write_path(self, project_id, path):
        self.folder(project_id)
        return self.physical.write_path(self.branch_id, path)

    def capture(self, project_id):
        self.folder(project_id)
        self.workspace.verify_baseline()
        raw, contents = self.physical.capture(self.branch_id)
        snapshot = raw["snapshot"]
        repository = self.workspace.baseline["repository"]
        snapshot["repository_identity"] = repository["repository_identity"]
        snapshot["source_profile_digest"] = content_digest(
            encode_metadata(
                {
                    "kind": "local-sequence-source-v1",
                    "schema_version": 1,
                    "baseline_profile": self.workspace.baseline["snapshot"][
                        "source_profile_digest"
                    ],
                    "paths": sorted(contents),
                }
            )
        )
        scope = UUID(self.workspace.id)
        snapshot["snapshot_id"] = str(uuid5(scope, snapshot["manifest_digest"]))
        for file in snapshot["files"]:
            file["file_id"] = str(uuid5(scope, file["path"]))
        return {
            "project_id": project_id,
            "repository": repository,
            "snapshot": snapshot,
            "sequence": {"id": self.workspace.id, "branch": self.branch},
        }, contents

    def verify(self, project_id, expected):
        current, contents = self.capture(project_id)
        if (
            current["sequence"] != expected.get("sequence")
            or current["repository"] != expected["repository"]
            or any(
                current["snapshot"][key] != expected["snapshot"][key]
                for key in ("manifest_digest", "source_profile_digest")
            )
        ):
            raise SourceChanged("Sequence source changed outside the agent")
        return contents

    def read(self, expected, file_id):
        contents = self.verify(expected["project_id"], expected)
        file = next(file for file in expected["snapshot"]["files"] if file["file_id"] == file_id)
        raw = contents[file["path"]]
        if content_digest(raw) != file["digest"]:
            raise SourceChanged("Sequence file changed")
        return {
            "snapshot_id": expected["snapshot"]["snapshot_id"],
            "file_id": file_id,
            "encoding": "base64",
            "content": base64.b64encode(raw).decode("ascii"),
        }
