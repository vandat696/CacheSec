import os

import pytest

from app.projects.local_project_source import LocalProjectSource
from app.projects.local_project_writer import LocalProjectWriter, ProjectWriteUnknown
from app.projects.snapshot_models import SourceChanged, SourceLimitExceeded


@pytest.fixture
def editor(tmp_path):
    root = tmp_path / "projects"
    (root / "demo").mkdir(parents=True)
    (root / "demo/main.py").write_bytes(b"\xef\xbb\xbfvalue = 1\r\n")
    source = LocalProjectSource(root)
    binding, _ = source.capture("demo")
    return root / "demo", source, binding, LocalProjectWriter(source, tmp_path / "locks")


def test_save_writes_real_bytes_preserves_bom_crlf_and_returns_fresh_source(editor):
    root, source, binding, writer = editor
    saved = writer.write(binding, "main.py", "value = 2\n")
    assert (root / "main.py").read_bytes() == b"\xef\xbb\xbfvalue = 2\r\n"
    assert saved["binding"]["snapshot"]["snapshot_id"] != binding["snapshot"]["snapshot_id"]
    assert source.verify("demo", saved["binding"])["main.py"] == (root / "main.py").read_bytes()
    with pytest.raises(SourceChanged):
        writer.write(binding, "main.py", "stale replacement")


def test_create_adds_real_nested_file_without_overwriting_existing_content(editor):
    root, _, binding, writer = editor
    saved = writer.write(binding, "src/new.py", "answer = 42\n")
    assert (root / "src/new.py").read_bytes() == b"answer = 42\n"
    assert (root / "main.py").read_bytes() == b"\xef\xbb\xbfvalue = 1\r\n"
    assert {f["path"] for f in saved["binding"]["snapshot"]["files"]} == {"main.py", "src/new.py"}


@pytest.mark.parametrize(
    "path",
    ["../outside.py", "C:/outside.py", ".env", "secrets/key.py", "build/x.py", "project.json"],
)
def test_write_denies_outside_private_excluded_and_host_descriptor_paths(editor, path):
    root, _, binding, writer = editor
    with pytest.raises(ValueError):
        writer.write(binding, path, "untrusted")
    assert [p.name for p in root.iterdir()] == ["main.py"]


def test_external_edit_is_never_overwritten(editor):
    root, _, binding, writer = editor
    (root / "main.py").write_bytes(b"external change")
    with pytest.raises(SourceChanged):
        writer.write(binding, "main.py", "editor change")
    assert (root / "main.py").read_bytes() == b"external change"


def test_new_file_rejects_case_aliased_directories_and_excessive_depth(editor):
    root, _, binding, writer = editor
    (root / "src").mkdir()
    with pytest.raises(ValueError):
        writer.write(binding, "SRC/new.py", "new")
    with pytest.raises(SourceLimitExceeded):
        writer.write(binding, "nested/" * 22 + "new.py", "new")
    assert not (root / "src/new.py").exists()


def test_changing_descriptor_source_with_identical_files_still_blocks_save(tmp_path):
    import json

    root = tmp_path / "projects"
    project = root / "demo"
    for directory in ("first", "second", "tasks/check"):
        (project / directory).mkdir(parents=True)
    for directory in ("first", "second"):
        (project / directory / "main.py").write_bytes(b"same source")
    (project / "tasks/check/task.json").write_text(
        json.dumps(
            {
                "kind": "cachesec-task",
                "schema_version": 1,
                "task_id": "check",
                "prompt": "Edit",
                "editable_paths": ["main.py"],
                "test_profile_ref": "fixture-v1",
                "purpose": "technical-smoke",
            }
        ),
        encoding="utf-8",
    )
    descriptor = {
        "kind": "cachesec-project",
        "schema_version": 1,
        "project_id": "demo",
        "name": "Demo",
        "source": "first",
        "tasks": ["tasks/check/task.json"],
    }
    (project / "project.json").write_text(json.dumps(descriptor), encoding="utf-8")
    source = LocalProjectSource(root)
    binding, _ = source.capture("demo")
    descriptor["source"] = "second"
    (project / "project.json").write_text(json.dumps(descriptor), encoding="utf-8")
    with pytest.raises(SourceChanged):
        LocalProjectWriter(source, tmp_path / "locks").write(binding, "main.py", "wrong target")
    assert (project / "first/main.py").read_bytes() == b"same source"
    assert (project / "second/main.py").read_bytes() == b"same source"


def test_failed_atomic_replace_keeps_original_and_cleans_temporary_file(editor, monkeypatch):
    root, _, binding, writer = editor
    monkeypatch.setattr(os, "replace", lambda *_: (_ for _ in ()).throw(PermissionError("fixture")))
    with pytest.raises(PermissionError):
        writer.write(binding, "main.py", "new")
    assert (root / "main.py").read_bytes() == b"\xef\xbb\xbfvalue = 1\r\n"
    assert list(root.glob(".cachesec-save-*")) == []


def test_failure_before_publication_cleans_only_new_empty_directories(editor, monkeypatch):
    import tempfile

    root, _, binding, writer = editor
    monkeypatch.setattr(tempfile, "mkstemp", lambda **_: (_ for _ in ()).throw(OSError("fixture")))
    with pytest.raises(OSError):
        writer.write(binding, "nested/new.py", "new")
    assert not (root / "nested").exists()


def test_exclusive_creation_cannot_replace_a_concurrent_new_file(editor, monkeypatch):
    root, _, binding, writer = editor
    link = os.link

    def raced(source, target):
        target.write_bytes(b"created elsewhere")
        return link(source, target)

    monkeypatch.setattr(os, "link", raced)
    with pytest.raises(FileExistsError):
        writer.write(binding, "new.py", "editor")
    assert (root / "new.py").read_bytes() == b"created elsewhere"


def test_failure_after_publication_reports_unknown_instead_of_success(editor, monkeypatch):
    root, source, binding, writer = editor
    capture = source.capture

    def unavailable_after_commit(project):
        if (root / "main.py").read_bytes() != b"\xef\xbb\xbfvalue = 1\r\n":
            raise OSError("fixture verification unavailable")
        return capture(project)

    monkeypatch.setattr(source, "capture", unavailable_after_commit)
    with pytest.raises(ProjectWriteUnknown):
        writer.write(binding, "main.py", "new")
    assert (root / "main.py").read_bytes() == b"\xef\xbb\xbfnew"


def test_oversized_or_binary_content_is_rejected_without_writing(editor):
    root, _, binding, writer = editor
    with pytest.raises(SourceLimitExceeded):
        writer.write(binding, "new.py", "a" * 1048577)
    with pytest.raises(ValueError):
        writer.write(binding, "new.py", "\x00")
    assert not (root / "new.py").exists()
