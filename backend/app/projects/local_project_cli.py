"""JSON stdin adapter for the trusted local web host, with bounded, safe errors."""

import json
import sys

from app.projects.local_project_source import LocalProjectSource
from app.projects.local_project_writer import LocalProjectWriter, ProjectWriteUnknown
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
        else:
            raise ValueError("Unknown action")
        result = {"data": data}
    except SourceChanged:
        result = {"error": "PROJECT_SOURCE_CHANGED"}
    except FileExistsError:
        result = {"error": "PROJECT_SOURCE_CHANGED"}
    except ProjectWriteUnknown:
        result = {"error": "PROJECT_WRITE_UNKNOWN"}
    except SourceLimitExceeded:
        result = {"error": "PROJECT_SOURCE_LIMIT"}
    except (ValueError, PermissionError):
        result = {"error": "PROJECT_WRITE_REJECTED" if action == "write" else "PROJECT_UNAVAILABLE"}
    except Exception:
        result = {"error": "PROJECT_UNAVAILABLE"}
    print(json.dumps(result), flush=True)


if __name__ == "__main__":
    main()
