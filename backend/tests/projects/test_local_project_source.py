import base64
import json

import pytest

from app.projects.local_project_source import LocalProjectSource
from app.projects.snapshot_models import SourceChanged


@pytest.fixture
def folders(tmp_path):
    root = tmp_path / "projects"
    for name in ("alpha", "beta", "empty"):
        (root / name).mkdir(parents=True)
    (root / "alpha/main.py").write_bytes(b"answer = 1\n")
    (root / "beta/main.py").write_bytes(b"answer = 2\n")
    return root


def test_folder_open_binds_real_source_and_isolates_project_files(folders):
    source = LocalProjectSource(folders)
    assert [item["id"] for item in source.list()] == ["alpha", "beta", "empty"]
    alpha, _ = source.capture("alpha")
    beta, _ = source.capture("beta")
    file = alpha["snapshot"]["files"][0]
    assert base64.b64decode(source.read(alpha, file["file_id"])["content"]) == b"answer = 1\n"
    assert alpha["repository"]["repo_id"] != beta["repository"]["repo_id"]
    with pytest.raises(StopIteration):
        source.read(beta, file["file_id"])


def test_open_supports_an_empty_project_without_fabricating_files(folders):
    binding, contents = LocalProjectSource(folders).capture("empty")
    assert binding["snapshot"]["files"] == [] and contents == {}


@pytest.mark.parametrize("kind", ["changed", "added", "deleted"])
def test_reads_reject_a_changed_folder_snapshot(folders, kind):
    source = LocalProjectSource(folders)
    binding, _ = source.capture("alpha")
    if kind == "changed":
        (folders / "alpha/main.py").write_text("changed", encoding="utf-8")
    elif kind == "added":
        (folders / "alpha/new.py").write_text("new", encoding="utf-8")
    else:
        (folders / "alpha/main.py").unlink()
    with pytest.raises(SourceChanged):
        source.verify("alpha", binding)


def test_descriptor_opens_only_owned_source_and_excludes_private_and_dependency_files(folders):
    project = folders / "alpha"
    (project / "source").mkdir()
    (project / "source/app.py").write_text("print('demo')", encoding="utf-8")
    (project / "source/.env").write_text("PRIVATE=fixture", encoding="utf-8")
    (project / "source/secret.key").write_text("fixture", encoding="utf-8")
    (project / "source/node_modules").mkdir()
    (project / "source/node_modules/index.js").write_text("excluded", encoding="utf-8")
    (project / "tasks/check").mkdir(parents=True)
    (project / "tasks/check/task.json").write_text(
        json.dumps(
            {
                "kind": "cachesec-task",
                "schema_version": 1,
                "task_id": "check",
                "prompt": "Read the app",
                "editable_paths": ["app.py"],
                "test_profile_ref": "test-v1",
                "purpose": "technical-smoke",
            }
        ),
        encoding="utf-8",
    )
    (project / "project.json").write_text(
        json.dumps(
            {
                "kind": "cachesec-project",
                "schema_version": 1,
                "project_id": "alpha",
                "name": "Alpha",
                "source": "source",
                "tasks": ["tasks/check/task.json"],
            }
        ),
        encoding="utf-8",
    )
    binding, contents = LocalProjectSource(folders).capture("alpha")
    assert set(contents) == {"app.py"}
    assert [f["path"] for f in binding["snapshot"]["files"]] == ["app.py"]


@pytest.mark.parametrize(
    "value", ["../alpha", "/alpha", "alpha/main.py", "ALPHA", "alpha\\main.py"]
)
def test_browser_identifiers_cannot_choose_another_path(folders, value):
    with pytest.raises(ValueError):
        LocalProjectSource(folders).capture(value)


def test_hard_link_source_cannot_escape_the_folder(folders):
    import os

    os.link(folders / "beta/main.py", folders / "alpha/linked.py")
    with pytest.raises(Exception, match="regular file|hard-link"):
        LocalProjectSource(folders).capture("alpha")
