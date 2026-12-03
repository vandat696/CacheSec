"""Read versioned project/task descriptors from an operator-selected root.

Discovery never registers authority, executes commands, reads source contents or
interprets a test profile reference as a grant. Runtime admission is separate.
"""

import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.projects.source_profiles import require_repository_identity, require_source_path


class ProjectDescriptor(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    kind: Literal["cachesec-project"]
    schema_version: Literal[1]
    project_id: str
    name: str = Field(min_length=1, max_length=200)
    source: str
    tasks: tuple[str, ...] = Field(min_length=1, max_length=256)


class TaskDescriptor(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    kind: Literal["cachesec-task"]
    schema_version: Literal[1]
    task_id: str
    prompt: str = Field(min_length=1, max_length=32000)
    editable_paths: tuple[str, ...] = Field(min_length=1, max_length=256)
    test_profile_ref: str
    purpose: Literal["technical-smoke", "research-draft"]


@dataclass(frozen=True)
class CatalogProject:
    root: Path
    source_root: Path
    descriptor: ProjectDescriptor
    tasks: tuple[TaskDescriptor, ...]


def _regular(path: Path, directory: bool) -> None:
    for current in (*reversed(path.parents), path):
        info = current.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & getattr(
            stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0
        ):
            raise ValueError("Project paths cannot use filesystem aliases")
    info = path.lstat()
    if directory and not stat.S_ISDIR(info.st_mode):
        raise ValueError("Project directory required")
    if not directory and (not stat.S_ISREG(info.st_mode) or info.st_nlink != 1):
        raise ValueError("Regular descriptor required")


def _child(root: Path, relative: str, directory: bool = False) -> Path:
    require_source_path(relative)
    path = root / relative
    _regular(path, directory)
    return path


def _read(path: Path, model):
    with path.open("rb") as stream:
        raw = stream.read(65537)
    if len(raw) > 65536:
        raise ValueError("Descriptor exceeds byte limit")
    return model.model_validate_json(raw)


def load_project(root: Path) -> CatalogProject:
    if not root.is_absolute() or root == Path(root.anchor) or ".." in root.parts:
        raise ValueError("Explicit absolute project root required")
    _regular(root, True)
    descriptor = _read(_child(root, "project.json"), ProjectDescriptor)
    require_repository_identity(descriptor.project_id)
    source = _child(root, descriptor.source, True)
    if source == root:
        raise ValueError("Separate source root required")
    tasks = []
    seen = set()
    for relative in descriptor.tasks:
        if not relative.startswith("tasks/") or not relative.endswith("/task.json"):
            raise ValueError("Task descriptors must belong to tasks/<task>/task.json")
        path = _child(root, relative)
        if path.is_relative_to(source):
            raise ValueError("Task descriptors must be outside source")
        task = _read(path, TaskDescriptor)
        require_repository_identity(task.task_id)
        require_repository_identity(task.test_profile_ref)
        if task.task_id.lower() in seen:
            raise ValueError("Duplicate task identity")
        seen.add(task.task_id.lower())
        for editable in task.editable_paths:
            _child(source, editable)
        if len({p.lower() for p in task.editable_paths}) != len(task.editable_paths):
            raise ValueError("Duplicate editable path")
        tasks.append(task)
    return CatalogProject(root, source, descriptor, tuple(tasks))


def discover_projects(root: Path) -> tuple[CatalogProject, ...]:
    if not root.is_absolute() or root == Path(root.anchor) or ".." in root.parts:
        raise ValueError("Explicit absolute catalog root required")
    _regular(root, True)
    projects = []
    seen = set()
    for child in sorted(root.iterdir()):
        if child.is_dir() and (child / "project.json").exists():
            project = load_project(child)
            identity = project.descriptor.project_id.lower()
            if identity in seen:
                raise ValueError("Duplicate project identity")
            seen.add(identity)
            projects.append(project)
    return tuple(projects)
