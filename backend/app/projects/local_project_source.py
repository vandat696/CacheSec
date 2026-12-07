"""Read-only IDE sources beneath one host-selected demo directory.

Folder selection never registers Control grants, runs a project, or changes deployment.
The browser selects a direct child ID; the trusted host supplies the root.
"""

import base64
import os
import stat
from pathlib import Path
from uuid import NAMESPACE_URL, uuid4, uuid5

from app.artifacts.blob_models import content_digest
from app.artifacts.metadata_encoding import encode_metadata
from app.identity.control_authority import RepositoryScope
from app.projects.filesystem_repository_source import (
    FileSystemRepositorySource,
    RepositorySourceBinding,
)
from app.projects.project_catalog import _regular, load_project
from app.projects.snapshot_models import SourceChanged, SourceLimitExceeded
from app.projects.source_profiles import SourceProfile, require_source_path

IGNORED = frozenset(
    {
        "node_modules",
        "__pycache__",
        "venv",
        "env",
        "dist",
        "build",
        "coverage",
        "test-results",
        "secrets",
        "credentials",
        "tasks",
        "research",
    }
)


def projects_root() -> Path:
    return Path(
        os.environ.get(
            "CACHESEC_PROJECTS_ROOT", str(Path(__file__).resolve().parents[3] / "demo-projects")
        )
    ).absolute()


class LocalProjectSource:
    def __init__(self, root: Path | None = None):
        self.root = root if root is not None else projects_root()
        if (
            not self.root.is_absolute()
            or self.root == Path(self.root.anchor)
            or ".." in self.root.parts
        ):
            raise ValueError("Explicit demo root required")
        _regular(self.root, True)

    def folder(self, project_id: str) -> Path:
        require_source_path(project_id)
        if "/" in project_id or project_id.lower() in IGNORED:
            raise ValueError("Direct project ID required")
        matches = [p for p in self.root.iterdir() if p.name.casefold() == project_id.casefold()]
        if len(matches) != 1 or matches[0].name != project_id:
            raise ValueError("Project unavailable")
        _regular(matches[0], True)
        return matches[0]

    def list(self) -> list[dict]:
        folders = []
        for child in sorted(self.root.iterdir()):
            if len(folders) >= 256:
                raise SourceLimitExceeded("Too many projects")
            if child.name.startswith(".") or child.name.lower() in IGNORED:
                continue
            try:
                path = self.folder(child.name)
            except (OSError, ValueError):
                continue
            folders.append({"id": path.name, "name": path.name})
        return folders

    def capture(self, project_id: str) -> tuple[dict, dict[str, bytes]]:
        folder = self.folder(project_id)
        root = load_project(folder).source_root if (folder / "project.json").exists() else folder
        descriptor_digest = None
        if (folder / "project.json").exists():
            _regular(folder / "project.json", False)
            descriptor_digest = content_digest((folder / "project.json").read_bytes())
        paths, visited = [], 0

        def visit(directory: Path, depth: int = 0):
            nonlocal visited
            if depth > 20:
                raise SourceLimitExceeded("Directory depth exceeded")
            for child in sorted(directory.iterdir()):
                visited += 1
                if visited > 10000:
                    raise SourceLimitExceeded("Directory entry limit exceeded")
                if child.name.startswith(".") or child.name.lower() in IGNORED:
                    continue
                relative = child.relative_to(root).as_posix()
                try:
                    require_source_path(relative)
                except ValueError:
                    continue
                info = child.lstat()
                if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & getattr(
                    stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0
                ):
                    raise ValueError("Source aliases are not supported")
                if stat.S_ISDIR(info.st_mode):
                    visit(child, depth + 1)
                elif stat.S_ISREG(info.st_mode):
                    paths.append(relative)
                    if len(paths) > 256:
                        raise SourceLimitExceeded("Source file limit exceeded")

        visit(root)
        identity = "local-project-" + project_id
        scope = RepositoryScope(
            uuid5(NAMESPACE_URL, str(self.root)), uuid5(NAMESPACE_URL, str(folder))
        )
        if paths:
            profile = SourceProfile(scope, identity, tuple(paths))
            source = FileSystemRepositorySource((RepositorySourceBinding(profile, root),))
            contents = {item.path: item.content for item in source.capture(profile)}
            profile_digest = profile.digest
        else:
            contents = {}
            profile_digest = content_digest(
                encode_metadata(
                    {
                        "kind": "local-project-source-profile",
                        "schema_version": 1,
                        "repository_identity": identity,
                        "paths": [],
                    }
                )
            )
        files = [
            {
                "file_id": str(uuid4()),
                "path": path,
                "digest": content_digest(content),
                "byte_size": len(content),
            }
            for path, content in contents.items()
        ]
        manifest = [{k: v for k, v in f.items() if k != "file_id"} for f in files]
        profile_digest = content_digest(
            encode_metadata(
                {
                    "kind": "local-project-source-binding",
                    "schema_version": 1,
                    "profile_digest": profile_digest,
                    "source": root.relative_to(folder).as_posix(),
                    "descriptor_digest": descriptor_digest,
                }
            )
        )
        return {
            "project_id": project_id,
            "repository": {
                "tenant_id": str(scope.tenant_id),
                "repo_id": str(scope.repo_id),
                "repository_identity": identity,
                "authority_epoch": 1,
            },
            "snapshot": {
                "snapshot_id": str(uuid4()),
                "repository_identity": identity,
                "source_profile_digest": profile_digest,
                "manifest_digest": content_digest(
                    encode_metadata(
                        {
                            "kind": "local-project-source-manifest",
                            "schema_version": 1,
                            "files": manifest,
                        }
                    )
                ),
                "files": files,
            },
        }, contents

    def verify(self, project_id: str, expected: dict) -> dict[str, bytes]:
        current, contents = self.capture(project_id)
        if (
            current["project_id"] != expected["project_id"]
            or current["repository"] != expected["repository"]
        ):
            raise SourceChanged("Project binding changed")
        for key in ("repository_identity", "source_profile_digest", "manifest_digest"):
            if current["snapshot"][key] != expected["snapshot"][key]:
                raise SourceChanged("Project source changed")
        return contents

    def write_path(self, project_id: str, path: str) -> Path:
        require_source_path(path)
        if len(path.split("/")) > 21:
            raise SourceLimitExceeded("Directory depth exceeded")
        if any(part.lower() in IGNORED for part in path.split("/")):
            raise ValueError("Excluded source path")
        folder = self.folder(project_id)
        root = load_project(folder).source_root if (folder / "project.json").exists() else folder
        if root == folder and path.lower() == "project.json":
            raise ValueError("Workspace descriptor is host configuration")
        target = root / path
        current = root
        _regular(current, True)
        for part in target.relative_to(root).parts[:-1]:
            if current.exists():
                matches = [
                    p.name for p in current.iterdir() if p.name.casefold() == part.casefold()
                ]
                if matches and matches != [part]:
                    raise ValueError("Source directory is aliased")
            current = current / part
            if current.exists() or current.is_symlink():
                _regular(current, True)
        if target.exists() or target.is_symlink():
            _regular(target, False)
        return target

    def read(self, expected: dict, file_id: str) -> dict:
        contents = self.verify(expected["project_id"], expected)
        file = next(f for f in expected["snapshot"]["files"] if f["file_id"] == file_id)
        content = contents[file["path"]]
        if content_digest(content) != file["digest"] or len(content) != file["byte_size"]:
            raise SourceChanged("File binding changed")
        return {
            "snapshot_id": expected["snapshot"]["snapshot_id"],
            "file_id": file_id,
            "encoding": "base64",
            "content": base64.b64encode(content).decode("ascii"),
        }
