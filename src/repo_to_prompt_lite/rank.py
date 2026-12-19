"""Priority tiers: what to keep first when the budget is tight."""

from __future__ import annotations

import fnmatch
from pathlib import PurePosixPath

MANIFESTS = {
    "package.json",
    "pyproject.toml",
    "setup.py",
    "setup.cfg",
    "Cargo.toml",
    "go.mod",
    "pom.xml",
    "build.gradle",
    "build.gradle.kts",
    "composer.json",
    "Gemfile",
    "Makefile",
    "Dockerfile",
    "docker-compose.yml",
    "tsconfig.json",
    "deno.json",
    "mix.exs",
    "pubspec.yaml",
}
ENTRY = {"main", "index", "app", "cli", "__main__", "server", "manage", "run", "mod", "lib"}
LOCKS = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "uv.lock",
    "Cargo.lock",
    "Gemfile.lock",
    "composer.lock",
    "go.sum",
    "bun.lockb",
    "Pipfile.lock",
}
GENERATED = ("*.min.js", "*.min.css", "*.map", "*.snap", "*.pb.go", "*_pb2.py")
GENERATED_DIRS = {"dist", "build", "out", "target", "vendor", "coverage", ".next", "generated"}
TEST_DIRS = {"test", "tests", "spec", "specs", "__tests__", "e2e", "fixtures", "docs", "doc", "examples", "example"}


def tier(path: str) -> int:
    """0 README, manifests and entry points; 1 source; 2 tests and docs; 3 lockfiles and generated files."""
    p = PurePosixPath(path)
    name, parts = p.name, set(p.parts[:-1])
    if name in LOCKS or any(fnmatch.fnmatch(name, g) for g in GENERATED) or parts & GENERATED_DIRS:
        return 3
    if (
        name.upper().startswith("README")
        or name in MANIFESTS
        or (p.stem in ENTRY and len(p.parts) <= 3 and p.suffix not in (".md", ".txt", ".json"))
    ):
        return 0
    if (
        parts & TEST_DIRS
        or name.startswith(("test_", "conftest"))
        or ".test." in name
        or ".spec." in name
        or p.suffix in (".md", ".rst", ".txt")
    ):
        return 2
    return 1


def order_key(path: str) -> tuple[int, int, str]:
    return tier(path), len(PurePosixPath(path).parts), path
