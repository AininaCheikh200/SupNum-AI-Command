"""Isolated per-job workspaces.

Each job gets a fresh directory under ``<data_dir>/workspaces``; repository jobs
also get a dedicated Git worktree on a job branch. The host home directory is
never mounted or used as a working directory. Evidence is copied out before
cleanup and retention is bounded.
"""

from __future__ import annotations

import base64
import hashlib
import json
import logging
import os
import platform
import re
import shutil
import stat
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .platform_info import find_git
from .protocol import Artifact, Job
from .redaction import redact

_SAFE_ID = re.compile(r"[^A-Za-z0-9._-]")
_DEFAULT_ARTIFACT_GLOBS = ["artifacts/**/*", "test-results/**/*", "coverage/**/*"]
_IGNORED_DIRS = {
    ".git",
    "node_modules",
    ".venv",
    "venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".next",
}


class WorkspaceError(RuntimeError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass
class PreparedWorkspace:
    root: Path
    workdir: Path
    repo_dir: Optional[Path]
    branch: Optional[str]
    attempt: int
    job_id: str
    git_available: bool
    base_ref: Optional[str] = None


def _safe_segment(value: str, limit: int = 80) -> str:
    return _SAFE_ID.sub("-", value)[:limit] or "job"


class WorkspaceManager:
    def __init__(
        self,
        data_dir: os.PathLike[str] | str,
        *,
        git_binary: Optional[str] = None,
        logger: Optional[logging.Logger] = None,
        keep_workspaces: int = 5,
        max_artifact_bytes: int = 2_000_000,
        inline_artifact_bytes: int = 64_000,
    ) -> None:
        self.data_dir = Path(data_dir).resolve()
        self.workspaces_root = self.data_dir / "workspaces"
        self.evidence_root = self.data_dir / "evidence"
        self.git_binary = git_binary or find_git()
        self.logger = logger or logging.getLogger("supnum_worker.workspace")
        self.keep_workspaces = keep_workspaces
        self.max_artifact_bytes = max_artifact_bytes
        self.inline_artifact_bytes = inline_artifact_bytes
        self.workspaces_root.mkdir(parents=True, exist_ok=True)
        self.evidence_root.mkdir(parents=True, exist_ok=True)
        self._restrict(self.workspaces_root)
        self._restrict(self.evidence_root)

    # ------------------------------------------------------------------ prepare
    def prepare(self, job: Job) -> PreparedWorkspace:
        root = self.workspaces_root / f"{_safe_segment(job.job_id)}-{job.attempt}"
        self._assert_within(self.workspaces_root, root)
        if root.exists():
            self.logger.warning("Removing stale workspace %s", root)
            self._remove_tree(root)
        root.mkdir(parents=True, exist_ok=False)
        self._restrict(root)

        repo_url = job.repository.get("url") if job.repository else None
        base_ref = (job.repository.get("base_ref") if job.repository else None) or None
        git_available = bool(self.git_binary)

        if repo_url:
            self._validate_git_argument(repo_url, "repository.url")
            if base_ref:
                self._validate_git_argument(base_ref, "repository.base_ref")
            if not self.git_binary:
                raise WorkspaceError(
                    "GIT_UNAVAILABLE",
                    "job requires a repository clone but git is not installed on this worker",
                )
            repo_dir = root / "repo"
            workdir = root / "worktree"
            self._run_git(
                ["clone", "--no-checkout", str(repo_url), str(repo_dir)],
                cwd=str(root),
                timeout=900,
                what="git clone",
            )
            branch = f"supnum/{_safe_segment(job.job_id, 40)}-{job.attempt}"
            self._run_git(
                ["-C", str(repo_dir), "worktree", "add", "-b", branch, str(workdir), base_ref or "HEAD"],
                cwd=str(root),
                timeout=300,
                what="git worktree add",
            )
            self._configure_git_identity(workdir)
            return PreparedWorkspace(
                root=root,
                workdir=workdir,
                repo_dir=repo_dir,
                branch=branch,
                attempt=job.attempt,
                job_id=job.job_id,
                git_available=True,
                base_ref=base_ref or "HEAD",
            )

        workdir = root / "worktree"
        workdir.mkdir(parents=True, exist_ok=True)
        self._restrict(workdir)
        if git_available:
            self._run_git(["init", "-q"], cwd=str(workdir), timeout=60, what="git init")
            self._configure_git_identity(workdir)
        else:
            self.logger.warning("git is unavailable; changed-file detection uses a filesystem scan")
        return PreparedWorkspace(
            root=root,
            workdir=workdir,
            repo_dir=None,
            branch=None,
            attempt=job.attempt,
            job_id=job.job_id,
            git_available=git_available,
        )

    # ------------------------------------------------------------------ changes
    def collect_changes(self, workspace: PreparedWorkspace) -> Dict[str, Any]:
        workdir = workspace.workdir
        changed: List[str] = []
        branch = workspace.branch
        commit: Optional[str] = None
        diff_stat = ""
        diff_tail = ""
        if workspace.git_available and (workdir / ".git").exists():
            code, output = self._run_git_optional(
                ["-C", str(workdir), "status", "--porcelain"], timeout=60
            )
            if code == 0:
                for line in output.splitlines():
                    if len(line) < 4:
                        continue
                    path = line[3:].strip()
                    if " -> " in path:
                        path = path.split(" -> ", 1)[1]
                    path = path.strip('"')
                    if not path:
                        continue
                    if line.startswith("??") and path.endswith("/"):
                        directory = workdir / path.rstrip("/")
                        if directory.is_dir():
                            for item in directory.rglob("*"):
                                if item.is_file() and not item.is_symlink():
                                    changed.append(item.relative_to(workdir).as_posix())
                            continue
                    changed.append(path)
            code, output = self._run_git_optional(
                ["-C", str(workdir), "rev-parse", "--abbrev-ref", "HEAD"], timeout=30
            )
            if code == 0 and output.strip() and output.strip() != "HEAD":
                branch = output.strip()
            code, output = self._run_git_optional(
                ["-C", str(workdir), "rev-parse", "HEAD"], timeout=30
            )
            if code == 0 and re.match(r"^[0-9a-f]{40}$", output.strip()):
                commit = output.strip()
            code, diff_stat = self._run_git_optional(
                ["-C", str(workdir), "diff", "--stat"], timeout=60
            )
            if code != 0:
                diff_stat = ""
            code, diff_tail = self._run_git_optional(
                ["-C", str(workdir), "diff"], timeout=60
            )
            if code != 0:
                diff_tail = ""
        else:
            changed = self._scan_files(workdir)

        seen = set()
        unique: List[str] = []
        for path in changed:
            normalized = path.replace("\\", "/")
            if normalized and normalized not in seen:
                seen.add(normalized)
                unique.append(normalized)
        return {
            "changed_files": sorted(unique)[:1000],
            "branch": branch,
            "commit": commit,
            "diff_stat": redact(diff_stat[-4000:]),
            "diff_tail": redact(diff_tail[-20000:]),
        }

    def _scan_files(self, workdir: Path) -> List[str]:
        result: List[str] = []
        for path in workdir.rglob("*"):
            if len(result) >= 1000:
                break
            relative_parts = path.relative_to(workdir).parts
            if any(part in _IGNORED_DIRS for part in relative_parts):
                continue
            if path.is_file() and not path.is_symlink():
                result.append(path.relative_to(workdir).as_posix())
        return result

    # ------------------------------------------------------------------ artifacts
    def collect_artifacts(self, workspace: PreparedWorkspace, job: Job) -> List[Artifact]:
        patterns = job.artifact_globs or _DEFAULT_ARTIFACT_GLOBS
        workdir = workspace.workdir.resolve()
        candidates: List[Path] = []
        for pattern in patterns:
            if not isinstance(pattern, str) or not pattern:
                continue
            if pattern.startswith(("/", "\\")) or ".." in Path(pattern).parts:
                self.logger.warning("Ignoring unsafe artifact glob %r", pattern)
                continue
            try:
                for path in workdir.glob(pattern):
                    if not path.is_file() or path.is_symlink():
                        continue
                    try:
                        path.resolve().relative_to(workdir)
                    except ValueError:
                        continue
                    candidates.append(path)
            except (ValueError, OSError) as exc:
                self.logger.warning("Artifact glob %r failed: %s", pattern, exc)

        artifacts: List[Artifact] = []
        total = 0
        seen_paths = set()
        for path in sorted(set(candidates)):
            if path in seen_paths:
                continue
            seen_paths.add(path)
            try:
                size = path.stat().st_size
            except OSError:
                continue
            if size > self.max_artifact_bytes:
                self.logger.warning("Skipping oversized artifact %s (%s bytes)", path, size)
                continue
            if total + size > self.max_artifact_bytes * 4:
                self.logger.warning("Artifact byte budget exhausted; remaining files skipped")
                break
            try:
                data = path.read_bytes()
                digest = hashlib.sha256(data).hexdigest()
                relative = path.relative_to(workdir).as_posix()
                inline = (
                    base64.b64encode(data).decode("ascii")
                    if len(data) <= self.inline_artifact_bytes
                    else None
                )
                artifacts.append(Artifact(name=relative, size=len(data), sha256=digest, content_base64=inline))
                total += len(data)
            except OSError as exc:
                self.logger.warning("Could not read artifact %s: %s", path, exc)
        return artifacts

    # ------------------------------------------------------------------ evidence
    def persist_evidence(
        self,
        workspace: PreparedWorkspace,
        result_payload: Dict[str, Any],
        logs: str,
        changes: Dict[str, Any],
    ) -> Path:
        target = self.evidence_root / f"{_safe_segment(workspace.job_id)}-{workspace.attempt}"
        if target.exists():
            self._remove_tree(target)
        target.mkdir(parents=True, exist_ok=True)
        self._restrict(target)
        (target / "result.json").write_text(
            json.dumps(result_payload, indent=2, sort_keys=True), encoding="utf-8"
        )
        (target / "logs.txt").write_text(redact(logs), encoding="utf-8")
        (target / "changes.json").write_text(
            json.dumps(changes, indent=2, sort_keys=True), encoding="utf-8"
        )
        self._prune_evidence(20)
        return target

    def _prune_evidence(self, keep: int) -> None:
        try:
            entries = sorted(
                (path for path in self.evidence_root.iterdir() if path.is_dir()),
                key=lambda path: path.stat().st_mtime,
                reverse=True,
            )
        except OSError:
            return
        for old in entries[keep:]:
            self._remove_tree(old)

    # ------------------------------------------------------------------ cleanup
    def cleanup(self, workspace: PreparedWorkspace, preserve: bool = False) -> None:
        if preserve:
            self.logger.info("Preserving workspace for inspection: %s", workspace.root)
            return
        if workspace.git_available and workspace.repo_dir and workspace.repo_dir.is_dir():
            self._run_git_optional(
                ["-C", str(workspace.repo_dir), "worktree", "remove", "--force", str(workspace.workdir)],
                timeout=120,
            )
            self._run_git_optional(
                ["-C", str(workspace.repo_dir), "worktree", "prune"], timeout=60
            )
        self._remove_tree(workspace.root)
        self._prune_workspaces(self.keep_workspaces)

    def _prune_workspaces(self, keep: int) -> None:
        if keep < 0:
            return
        try:
            entries = sorted(
                (path for path in self.workspaces_root.iterdir() if path.is_dir()),
                key=lambda path: path.stat().st_mtime,
                reverse=True,
            )
        except OSError:
            return
        for old in entries[keep:]:
            self._remove_tree(old)

    # ------------------------------------------------------------------ helpers
    def _configure_git_identity(self, workdir: Path) -> None:
        for key, value in (
            ("user.name", "SUPNUM Worker"),
            ("user.email", "worker@supnum.local"),
            ("core.autocrlf", "false"),
        ):
            self._run_git_optional(["-C", str(workdir), "config", key, value], timeout=30)

    @staticmethod
    def _validate_git_argument(value: str, field_name: str) -> None:
        """Reject values that git would parse as an option.

        Git accepts options after positional arguments, so a job-supplied
        ``--upload-pack=...`` or ``--ext-diff`` must never reach the command line.
        """
        if value.startswith("-"):
            raise WorkspaceError("INVALID_GIT_ARGUMENT", f"{field_name} must not start with '-'")
        if any(char in value for char in "\x00\r\n"):
            raise WorkspaceError("INVALID_GIT_ARGUMENT", f"{field_name} contains control characters")

    def _run_git(self, args: List[str], cwd: str, timeout: float, what: str) -> str:
        code, output = self._run_git_optional(args, timeout=timeout, cwd=cwd)
        if code != 0:
            raise WorkspaceError("GIT_FAILED", f"{what} failed: {redact(output[-2000:])}")
        return output

    def _run_git_optional(
        self, args: List[str], timeout: float, cwd: Optional[str] = None
    ) -> Tuple[int, str]:
        if not self.git_binary:
            return 127, "git is not available"
        argv = [self.git_binary] + args
        try:
            result = subprocess.run(
                argv,
                cwd=cwd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                timeout=timeout,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
            return result.returncode, result.stdout or ""
        except (OSError, subprocess.SubprocessError) as exc:
            return 127, str(exc)

    def _assert_within(self, root: Path, candidate: Path) -> None:
        try:
            candidate.resolve().relative_to(root.resolve())
        except ValueError as exc:
            raise WorkspaceError("PATH_ESCAPE", f"workspace path escapes {root}") from exc

    def _remove_tree(self, path: Path) -> None:
        self._assert_within(self.data_dir, path)
        if not path.exists():
            return

        def onerror(func, target, exc_info):  # pragma: no cover - Windows read-only files
            try:
                os.chmod(target, stat.S_IWRITE)
                func(target)
            except OSError:
                pass

        shutil.rmtree(path, onerror=onerror)

    def _restrict(self, path: Path) -> None:
        if platform.system().lower().startswith("win"):
            return
        try:
            os.chmod(path, 0o700)
        except OSError:
            pass


def measure_disk(path: os.PathLike[str] | str) -> Optional[int]:
    try:
        return int(shutil.disk_usage(str(path)).free / (1024 * 1024))
    except OSError:
        return None
