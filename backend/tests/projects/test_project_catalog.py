import json

import pytest

from app.projects.project_catalog import discover_projects, load_project


def project(root, identity):
    source = root / "source"
    source.mkdir(parents=True)
    (source / "app.py").write_text("print('must never execute')", encoding="utf-8")
    task = root / "tasks/check/task.json"
    task.parent.mkdir(parents=True)
    task.write_text(
        json.dumps(
            {
                "kind": "cachesec-task",
                "schema_version": 1,
                "task_id": "check",
                "prompt": "Inspect the app",
                "editable_paths": ["app.py"],
                "test_profile_ref": "trusted-profile",
                "purpose": "technical-smoke",
            }
        ),
        encoding="utf-8",
    )
    descriptor = {
        "kind": "cachesec-project",
        "schema_version": 1,
        "project_id": identity,
        "name": identity,
        "source": "source",
        "tasks": ["tasks/check/task.json"],
    }
    (root / "project.json").write_text(json.dumps(descriptor), encoding="utf-8")
    return descriptor


def test_discovers_two_projects_without_executing_or_changing_them(tmp_path):
    project(tmp_path / "first", "first")
    project(tmp_path / "second", "second")
    before = {str(p): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    projects = discover_projects(tmp_path)
    assert [p.descriptor.project_id for p in projects] == ["first", "second"]
    assert all(p.tasks[0].test_profile_ref == "trusted-profile" for p in projects)
    assert before == {str(p): p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}


@pytest.mark.parametrize(
    "change",
    [
        {"source": "../outside"},
        {"tasks": ["../task.json"]},
        {"source": "missing"},
        {"shell": "whoami"},
        {"schema_version": 2},
    ],
)
def test_bad_descriptor_is_rejected_before_execution(tmp_path, change):
    data = project(tmp_path / "project", "one")
    (tmp_path / "project/project.json").write_text(json.dumps(data | change), encoding="utf-8")
    with pytest.raises((ValueError, OSError)):
        load_project(tmp_path / "project")


def test_duplicate_identity_is_not_silently_overwritten(tmp_path):
    project(tmp_path / "first", "same")
    project(tmp_path / "second", "SAME")
    with pytest.raises(ValueError, match="Duplicate project"):
        discover_projects(tmp_path)
