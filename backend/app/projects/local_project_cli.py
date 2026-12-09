"""JSON stdin adapter for the trusted local web host, with bounded, safe errors."""

import json
import sys

from app.projects.local_project_creator import LocalProjectCreator, ProjectCreateUnknown
from app.projects.local_project_source import LocalProjectSource
from app.projects.local_project_writer import LocalProjectWriter, ProjectWriteUnknown
from app.projects.local_sequence_workspace import LocalSequenceWorkspace
from app.projects.snapshot_models import SourceChanged, SourceLimitExceeded


def main():
    action = None
    try:
        raw = sys.stdin.buffer.read(2000001)
        if len(raw) > 2000000:
            raise ValueError("Request limit")
        request = json.loads(raw)
        source = LocalProjectSource()
        action = request["action"]
        if action == "list":
            data = source.list()
        elif action == "create":
            data = LocalProjectCreator(source).create(request["project_id"])
        elif action == "open":
            data, _ = source.capture(request["project_id"])
        elif action == "read":
            data = source.read(request["binding"], request["file_id"])
        elif action == "verify":
            source.verify(request["binding"]["project_id"], request["binding"])
            data = {"valid": True}
        elif action == "write":
            data = LocalProjectWriter(source).write(
                request["binding"], request["path"], request["content"]
            )
        elif action in {"sequence_snapshot", "sequence_read"}:
            workspace = LocalSequenceWorkspace.load(
                source, request["project_id"], request["sequence_id"], request["owner"]
            )
            binding = workspace.binding(request["branch"])
            if action == "sequence_snapshot":
                data = {**binding, "location": workspace.location(request["branch"])}
            else:
                if binding["snapshot"]["snapshot_id"] != request["snapshot_id"]:
                    raise SourceChanged("Sequence file view changed")
                data = workspace.branch_source(request["branch"]).read(binding, request["file_id"])
        else:
            raise ValueError("Unknown action")
        result = {"data": data}
    except SourceChanged:
        result = {"error": "PROJECT_SOURCE_CHANGED"}
    except FileExistsError:
        result = {
            "error": "PROJECT_ALREADY_EXISTS" if action == "create" else "PROJECT_SOURCE_CHANGED"
        }
    except ProjectCreateUnknown:
        result = {"error": "PROJECT_CREATE_UNKNOWN"}
    except ProjectWriteUnknown:
        result = {"error": "PROJECT_WRITE_UNKNOWN"}
    except SourceLimitExceeded:
        result = {
            "error": "PROJECT_CATALOG_LIMIT" if action == "create" else "PROJECT_SOURCE_LIMIT"
        }
    except (ValueError, PermissionError):
        code = "PROJECT_UNAVAILABLE"
        if action in {"sequence_snapshot", "sequence_read"}:
            code = "PROJECT_SEQUENCE_UNAVAILABLE"
        elif action == "create":
            code = "PROJECT_CREATE_REJECTED"
        elif action == "write":
            code = "PROJECT_WRITE_REJECTED"
        result = {"error": code}
    except Exception:
        result = {"error": "PROJECT_UNAVAILABLE"}
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
