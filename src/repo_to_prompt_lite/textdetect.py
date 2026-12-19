"""Text or binary: a NUL byte or a failed UTF-8 decode in the first 8 KB is binary; known text extensions never are."""

from __future__ import annotations

import codecs
from pathlib import Path

TEXT_EXT = {
    ".md",
    ".markdown",
    ".txt",
    ".rst",
    ".adoc",
    ".org",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".ini",
    ".cfg",
    ".csv",
    ".tsv",
    ".xml",
    ".html",
    ".css",
    ".svg",
    ".py",
    ".js",
    ".ts",
    ".tsx",
    ".jsx",
    ".rs",
    ".go",
    ".java",
    ".kt",
    ".c",
    ".h",
    ".cpp",
    ".hpp",
    ".cs",
    ".rb",
    ".php",
    ".sh",
    ".bat",
    ".ps1",
    ".sql",
    ".lock",
    ".gradle",
    ".swift",
    ".lua",
    ".r",
    ".scala",
    ".vue",
    ".svelte",
    ".tex",
}
LIMIT = 8192


def is_text(path: Path) -> bool:
    if path.suffix.lower() in TEXT_EXT or path.name in ("Makefile", "Dockerfile", "LICENSE", "README"):
        return True
    try:
        head = path.read_bytes()[:LIMIT]
    except OSError:
        return False
    if head.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return True
    if b"\x00" in head:
        return False
    try:
        codecs.getincrementaldecoder("utf-8")().decode(head, final=False)  # a cut inside a multi-byte character is fine
    except UnicodeDecodeError:
        return False
    return True


def read_text(path: Path) -> str:
    raw = path.read_bytes()
    if raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return raw.decode("utf-16", errors="replace")
    return raw.decode("utf-8-sig", errors="replace")
