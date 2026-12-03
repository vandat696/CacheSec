"""List descriptors under an explicitly chosen catalog root; never run project code."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "backend"), str(ROOT)]


def main():
    from app.projects.project_catalog import discover_projects

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", required=True, type=Path)
    args = parser.parse_args()
    projects = discover_projects(args.root.absolute())
    print(
        json.dumps(
            [
                {
                    "project_id": p.descriptor.project_id,
                    "name": p.descriptor.name,
                    "source": str(p.source_root),
                    "tasks": [t.task_id for t in p.tasks],
                }
                for p in projects
            ],
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
