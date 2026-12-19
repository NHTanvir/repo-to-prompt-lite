"""Secrets: some files are never read, and known token shapes are replaced with [REDACTED:kind]."""

from __future__ import annotations

import fnmatch
import re
from collections import Counter
from pathlib import PurePosixPath

DENY = (
    ".env",
    ".env.*",
    "*.pem",
    "*.key",
    "*.p12",
    "*.pfx",
    "id_rsa*",
    "id_ed25519*",
    "*.keystore",
    "*.jks",
    "credentials*",
    ".npmrc",
    ".pypirc",
    ".netrc",
    "secrets.*",
    "*.tfstate",
    "*.tfstate.*",
)
ALLOW = (".env.example", ".env.sample", ".env.template", ".env.dist", "*.pub")


def denied(path: str) -> bool:
    name = PurePosixPath(path).name
    return not any(fnmatch.fnmatch(name, a) for a in ALLOW) and any(fnmatch.fnmatch(name, d) for d in DENY)


PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("private-key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)")),
    ("aws-access-key", re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b")),
    ("aws-secret", re.compile(r"(?i)aws.{0,20}(?:secret|private).{0,10}[=:]\s*['\"]?[A-Za-z0-9/+=]{40}['\"]?")),
    ("github-token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{30,}\b|\bgithub_pat_[A-Za-z0-9_]{40,}\b")),
    ("slack-token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b")),
    ("google-api-key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("stripe-key", re.compile(r"\b(?:sk|rk)_live_[0-9A-Za-z]{20,}\b")),
    ("anthropic-key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}\b")),
    ("openai-key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}\b")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
]


def redact(text: str) -> tuple[str, Counter[str]]:
    counts: Counter[str] = Counter()
    for kind, rx in PATTERNS:
        text, n = rx.subn(f"[REDACTED:{kind}]", text)
        if n:
            counts[kind] += n
    return text, counts
