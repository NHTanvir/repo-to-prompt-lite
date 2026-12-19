"""Local folder or Git URL. `/tree/<ref>/<path>` is resolved against `git ls-remote`, longest matching ref first, so `feature/x` works."""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

URL_RX = re.compile(r"^(?:(?:https?|ssh|git|file)://|[\w.-]+@[\w.-]+:)")
TREE_RX = re.compile(r"^(?P<base>.+?)/(?:-/)?tree/(?P<rest>.+)$")


class SourceError(Exception):
    pass


@dataclass
class Source:
    local: Path | None
    url: str | None
    ref: str | None
    subpath: str
    name: str


def is_url(spec: str) -> bool:
    return bool(URL_RX.match(spec))


def ls_remote(url: str) -> list[str]:
    r = subprocess.run(
        ["git", "ls-remote", "--heads", "--tags", "--", url], capture_output=True, text=True, check=False, env=_env()
    )
    if r.returncode != 0:
        raise SourceError(f"git ls-remote failed for {url}: {r.stderr.strip()[:300]}")
    refs = []
    for line in r.stdout.splitlines():
        parts = line.split("\t")
        if len(parts) == 2 and not parts[1].endswith("^{}"):
            refs.append(re.sub(r"^refs/(?:heads|tags)/", "", parts[1]))
    return refs


def _env() -> dict[str, str]:
    import os

    return {**os.environ, "GIT_TERMINAL_PROMPT": "0"}


def pick_ref(rest: str, refs: list[str]) -> tuple[str, str]:
    """The longest ref that is a prefix of `rest` on a segment boundary; what is left is the subfolder."""
    best = ""
    for r in refs:
        if (rest == r or rest.startswith(r + "/")) and len(r) > len(best):
            best = r
    if not best:
        raise SourceError(f"no branch or tag of the repository matches '{rest}'")
    return best, rest[len(best) :].strip("/")


def repo_name(url: str) -> str:
    tail = re.sub(r"\.git$", "", url.rstrip("/"))
    parts = re.split(r"[/:]", tail)
    return "/".join(parts[-2:]) if len(parts) >= 2 else tail


def resolve(spec: str, ref: str | None = None) -> Source:
    if not is_url(spec):
        p = Path(spec).expanduser().resolve()
        if not p.is_dir():
            raise SourceError(f"{spec} is not a folder or a Git URL")
        return Source(p, None, ref, "", p.name)
    m = TREE_RX.match(spec)
    if not m:
        return Source(None, re.sub(r"\.git$", "", spec) if spec.startswith("http") else spec, ref, "", repo_name(spec))
    base, rest = m["base"], m["rest"]
    clone_url = base if not base.startswith("http") else base
    found, sub = pick_ref(rest, ls_remote(clone_url))
    return Source(None, clone_url, ref or found, sub, repo_name(base))
