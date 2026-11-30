from __future__ import annotations

import subprocess

import pytest

from supnum_worker.platform_info import find_git
from supnum_worker.protocol import Job
from supnum_worker.workspace import WorkspaceError, WorkspaceManager

GIT = find_git()


def _job(**overrides) -> Job:
    payload = {
        "job_id": "job-ws-1",
        "task_id": "task-1",
        "attempt": 1,
        "idempotency_key": "idem-1",
        "agent_role": "frontend-implementer",
        "objective": "Do work",
        "execution": {"mode": "local", "command": ["python", "-c", "print(1)"]},
    }
    payload.update(overrides)
    return Job.from_dict(payload)


def test_prepare_plain_workspace_and_changes(tmp_path):
    manager = WorkspaceManager(tmp_path, keep_workspaces=5)
    job = _job()
    prepared = manager.prepare(job)
    assert prepared.workdir.is_dir()
    assert prepared.root.is_dir()
    (prepared.workdir / "main.py").write_text("print('hi')\n", encoding="utf-8")
    changes = manager.collect_changes(prepared)
    assert "main.py" in changes["changed_files"]
    manager.cleanup(prepared)
    assert not prepared.root.exists()


def test_artifacts_are_collected_and_hashed(tmp_path):
    manager = WorkspaceManager(tmp_path, max_artifact_bytes=1_000_000, inline_artifact_bytes=1024)
    job = _job(artifact_globs=["artifacts/**/*"])
    prepared = manager.prepare(job)
    artifacts = prepared.workdir / "artifacts"
    artifacts.mkdir()
    (artifacts / "report.txt").write_text("evidence", encoding="utf-8")
    collected = manager.collect_artifacts(prepared, job)
    assert len(collected) == 1
    assert collected[0].name == "artifacts/report.txt"
    assert collected[0].size == 8
    assert len(collected[0].sha256) == 64
    assert collected[0].content_base64 is not None
    manager.cleanup(prepared)


def test_unsafe_artifact_glob_is_ignored(tmp_path):
    manager = WorkspaceManager(tmp_path)
    job = _job(artifact_globs=["../outside/**/*"])
    prepared = manager.prepare(job)
    (tmp_path / "outside").mkdir()
    (tmp_path / "outside" / "secret.txt").write_text("secret", encoding="utf-8")
    assert manager.collect_artifacts(prepared, job) == []
    manager.cleanup(prepared)


def test_repository_url_cannot_inject_git_options(tmp_path):
    manager = WorkspaceManager(tmp_path)
    with pytest.raises(WorkspaceError, match="must not start"):
        manager.prepare(_job(repository={"url": "--upload-pack=evil"}))


def test_base_ref_cannot_inject_git_options(tmp_path):
    manager = WorkspaceManager(tmp_path)
    with pytest.raises(WorkspaceError, match="must not start"):
        manager.prepare(_job(repository={"url": "https://example.invalid/repo", "base_ref": "--detach"}))


def test_workspace_escape_is_rejected(tmp_path):
    manager = WorkspaceManager(tmp_path)
    with pytest.raises(WorkspaceError):
        manager._assert_within(tmp_path / "workspaces", tmp_path.parent)


@pytest.mark.skipif(GIT is None, reason="git is required for worktree tests")
def test_git_worktree_job(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    commands = [
        [GIT, "init", "-q", "-b", "main"],
        [GIT, "config", "user.name", "Test"],
        [GIT, "config", "user.email", "test@example.com"],
    ]
    for command in commands:
        subprocess.run(command, cwd=source, check=True, stdout=subprocess.DEVNULL)
    (source / "README.md").write_text("hello\n", encoding="utf-8")
    subprocess.run([GIT, "add", "."], cwd=source, check=True)
    subprocess.run([GIT, "commit", "-q", "-m", "init"], cwd=source, check=True)

    manager = WorkspaceManager(tmp_path / "data")
    job = _job(repository={"url": str(source), "base_ref": "main"})
    prepared = manager.prepare(job)
    try:
        assert (prepared.workdir / "README.md").read_text(encoding="utf-8") == "hello\n"
        assert prepared.branch and prepared.branch.startswith("supnum/")
        (prepared.workdir / "feature.py").write_text("x = 1\n", encoding="utf-8")
        changes = manager.collect_changes(prepared)
        assert "feature.py" in changes["changed_files"]
        assert changes["branch"] == prepared.branch
        assert changes["commit"]
    finally:
        manager.cleanup(prepared)
    assert not prepared.root.exists()
