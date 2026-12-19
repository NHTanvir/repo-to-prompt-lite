"""A shallow single-branch clone through your own git credentials (no token flag), with the checked-out ref verified."""

from __future__ import annotations

import subprocess
from pathlib import Path

from .source import SourceError, _env


def git(args: list[str], cwd: Path | None = None) -> str:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=False, env=_env())
    if r.returncode != 0:
        raise SourceError(f"git {args[0]} failed: {r.stderr.strip()[:400]}")
    return r.stdout.strip()


def clone(url: str, ref: str | None, dest: Path) -> tuple[str, str]:
    """(commit, ref actually checked out). A different branch than requested is an error, never a silent fallback."""
    git(["clone", "--depth", "1", "--single-branch", *(["--branch", ref] if ref else []), "--", url, str(dest)])
    commit = git(["rev-parse", "HEAD"], dest)
    head = git(["rev-parse", "--abbrev-ref", "HEAD"], dest)
    if ref and head != ref:
        tag = subprocess.run(
            ["git", "describe", "--tags", "--exact-match"], cwd=dest, capture_output=True, text=True, check=False
        ).stdout.strip()
        if tag != ref:
            raise SourceError(f"asked for '{ref}' but the clone is on '{head}'")
        head = tag
    return commit, head
