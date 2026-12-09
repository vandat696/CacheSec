from pathlib import Path

import pytest

from app.projects.local_project_creator import LocalProjectCreator, ProjectCreateUnknown
from app.projects.local_project_source import LocalProjectSource
from app.projects.snapshot_models import SourceLimitExceeded


@pytest.fixture
def creator(tmp_path):
    root = tmp_path / "repos"
    root.mkdir()
    return LocalProjectCreator(LocalProjectSource(root), tmp_path / "locks")


def test_create_publishes_an_empty_openable_project_in_the_host_root(creator):
    assert creator.create("todo-api") == {"id": "todo-api", "name": "todo-api"}
    assert list((creator.source.root / "todo-api").iterdir()) == []
    binding, contents = creator.source.capture("todo-api")
    assert binding["project_id"] == "todo-api"
    assert binding["snapshot"]["files"] == []
    assert contents == {}
    assert creator.source.list() == [{"id": "todo-api", "name": "todo-api"}]


@pytest.mark.parametrize("name", [
    "../escape", "a/b", "a\\b", "C:/escape", "", ".hidden", "node_modules", "tasks",
    "secrets", "CON", "con.txt", "NUL", "LPT1", "com9.py", "name.", "two words", "x" * 81,
])
def test_invalid_names_never_create_a_path(creator, name):
    with pytest.raises(ValueError):
        creator.create(name)
    assert list(creator.source.root.iterdir()) == []


@pytest.mark.parametrize("name", ["existing", "Existing", "EXISTING"])
def test_existing_files_and_case_aliases_are_never_overwritten(creator, name):
    original = creator.source.root / "Existing"
    original.write_text("keep", encoding="utf-8")
    with pytest.raises(FileExistsError):
        creator.create(name)
    assert original.read_text(encoding="utf-8") == "keep"
    assert len(list(creator.source.root.iterdir())) == 1


def test_project_limit_blocks_publication(creator, monkeypatch):
    monkeypatch.setattr(creator.source, "list", lambda: [None] * 256)
    with pytest.raises(SourceLimitExceeded):
        creator.create("extra")
    assert not (creator.source.root / "extra").exists()


def test_post_publication_failure_reports_unknown_and_keeps_user_data(creator, monkeypatch):
    def fail_after_publication(name):
        (creator.source.root / name / "new.txt").write_text("keep", encoding="utf-8")
        raise ValueError("Changed by another process")
    monkeypatch.setattr(creator.source, "folder", fail_after_publication)
    with pytest.raises(ProjectCreateUnknown):
        creator.create("created")
    assert (creator.source.root / "created/new.txt").read_text(encoding="utf-8") == "keep"


def test_mkdir_race_keeps_the_competing_folder(creator, monkeypatch):
    original = Path.mkdir
    target = creator.source.root / "race"
    def competing_mkdir(path, *args, **kwargs):
        if path == target:
            original(path)
            (path / "existing.txt").write_text("keep", encoding="utf-8")
        return original(path, *args, **kwargs)
    monkeypatch.setattr(Path, "mkdir", competing_mkdir)
    with pytest.raises(FileExistsError):
        creator.create("race")
    assert (target / "existing.txt").read_text(encoding="utf-8") == "keep"
