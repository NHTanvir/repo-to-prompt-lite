"""What to read. Inside a git repo, git itself decides (so every .gitignore rule behaves as in git); elsewhere a gitwildmatch subset."""

from __future__ import annotations

import fnmatch
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

SKIP_DIRS = {
    ".git",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".tox",
    ".idea",
    ".vscode",
}


def glob_regex(pattern: str, anchored: bool) -> re.Pattern[str]:
    """gitwildmatch subset: `*` and `?` stay inside one segment, `**` crosses them, `[abc]` classes work."""
    out = ""
    i = 0
    while i < len(pattern):
        c = pattern[i]
        if c == "*":
            if pattern[i : i + 3] == "**/":
                out += "(?:.*/)?"
                i += 3
                continue
            if pattern[i : i + 2] == "**":
                out += ".*"
                i += 2
                continue
            out += "[^/]*"
        elif c == "?":
            out += "[^/]"
        elif c == "[":
            j = pattern.find("]", i + 1)
            if j == -1:
                out += re.escape(c)
            else:
                body = pattern[i + 1 : j].replace("!", "^", 1) if pattern[i + 1 : i + 2] == "!" else pattern[i + 1 : j]
                out += f"[{body}]"
                i = j
        else:
            out += re.escape(c)
        i += 1
    prefix = "" if anchored else "(?:.*/)?"
    return re.compile(f"^{prefix}{out}(?:/.*)?$")


@dataclass
class Rule:
    regex: re.Pattern[str]
    negate: bool
    dir_only: bool
    base: str


def parse_gitignore(text: str, base: str) -> list[Rule]:
    rules = []
    for raw in text.splitlines():
        line = raw.rstrip()
        if not line or line.startswith("#"):
            continue
        neg = line.startswith("!")
        line = line[1:] if neg else line
        dir_only = line.endswith("/")
        line = line.rstrip("/")
        anchored = "/" in line
        line = line.lstrip("/")
        if line:
            rules.append(Rule(glob_regex(line, anchored), neg, dir_only, base))
    return rules


def ignored(rel: str, is_dir: bool, rules: list[Rule]) -> bool:
    """The last matching rule wins, as in git. A rule only applies below the folder of its .gitignore."""
    verdict = False
    for r in rules:
        if r.base and not rel.startswith(r.base + "/"):
            continue
        sub = rel[len(r.base) + 1 :] if r.base else rel
        parts = sub.split("/")
        for i in range(1, len(parts) + 1):
            part_is_dir = is_dir if i == len(parts) else True
            if r.dir_only and not part_is_dir:
                continue
            if r.regex.match("/".join(parts[:i])) and (not r.dir_only or part_is_dir):
                verdict = not r.negate
                break
    return verdict


def in_git_repo(root: Path) -> bool:
    try:
        r = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--is-inside-work-tree"], capture_output=True, text=True, check=False
        )
    except FileNotFoundError:
        return False
    return r.returncode == 0 and r.stdout.strip() == "true"


def git_files(root: Path) -> list[str]:
    r = subprocess.run(
        ["git", "-C", str(root), "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        capture_output=True,
        check=True,
    )
    return sorted({p for p in r.stdout.decode("utf-8", "replace").split("\0") if p and (root / p).is_file()})


def walk_files(root: Path) -> list[str]:
    rules: list[Rule] = []
    out: list[str] = []
    for dirpath, dirs, files in os.walk(root):
        rel_dir = os.path.relpath(dirpath, root).replace(os.sep, "/")
        rel_dir = "" if rel_dir == "." else rel_dir
        gi = Path(dirpath) / ".gitignore"
        if gi.is_file():
            rules += parse_gitignore(gi.read_text(encoding="utf-8", errors="replace"), rel_dir)
        dirs[:] = sorted(
            d for d in dirs if d not in SKIP_DIRS and not ignored(f"{rel_dir}/{d}".lstrip("/"), True, rules)
        )
        for f in sorted(files):
            rel = f"{rel_dir}/{f}".lstrip("/")
            if not ignored(rel, False, rules):
                out.append(rel)
    return out


def list_files(
    root: Path, subpath: str = "", include: list[str] | None = None, exclude: list[str] | None = None
) -> list[str]:
    files = git_files(root) if in_git_repo(root) else walk_files(root)
    if subpath:
        sp = subpath.strip("/") + "/"
        files = [f for f in files if f.startswith(sp) or f == sp.rstrip("/")]
    if include:
        files = [f for f in files if any(fnmatch.fnmatch(f, p) or fnmatch.fnmatch(Path(f).name, p) for p in include)]
    if exclude:
        files = [
            f for f in files if not any(fnmatch.fnmatch(f, p) or fnmatch.fnmatch(Path(f).name, p) for p in exclude)
        ]
    return files
