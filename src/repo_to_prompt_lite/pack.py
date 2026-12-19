"""The whole pipeline as one synchronous function: source -> list -> filter -> redact -> fit -> render."""

from __future__ import annotations

import tempfile
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from . import clone as clone_mod
from . import listing, redact, render, source
from .budget import counter, fit
from .guard import head_commit
from .textdetect import is_text, read_text


@dataclass
class Packed:
    text: str
    meta: render.Meta
    skipped_binary: int = 0
    skipped_denied: list[str] = field(default_factory=list)
    skipped_large: list[str] = field(default_factory=list)

    @property
    def summary(self) -> str:
        red = sum(self.meta.redactions.values())
        return f"{self.meta.files} files, ~{self.meta.tokens} tokens, {red} redaction(s), {len(self.meta.dropped)} dropped group(s), {self.skipped_binary} binary and {len(self.skipped_denied)} secret file(s) skipped"


def pack(
    spec: str | Path,
    max_tokens: int | None = None,
    fmt: str = "txt",
    include: list[str] | None = None,
    exclude: list[str] | None = None,
    ref: str | None = None,
    redact_secrets: bool = True,
    max_file_bytes: int = 256_000,
) -> Packed:
    if fmt not in render.RENDERERS:
        raise ValueError(f"format must be one of {', '.join(render.RENDERERS)}")
    src = source.resolve(str(spec), ref)
    tmp: tempfile.TemporaryDirectory[str] | None = None
    try:
        commit = ""
        if src.url:
            tmp = tempfile.TemporaryDirectory(prefix="r2p-")
            root = Path(tmp.name) / "repo"
            commit, got = clone_mod.clone(src.url, src.ref, root)
            src.ref = got
        else:
            root = src.local  # type: ignore[assignment]
            commit = head_commit(root)
        paths = listing.list_files(root, src.subpath, include, exclude)
        texts: dict[str, str] = {}
        out = Packed("", render.Meta(src.name, src.ref or "", commit))
        counts: Counter[str] = Counter()
        for p in paths:
            f = root / p
            if redact_secrets and redact.denied(p):
                out.skipped_denied.append(p)
                continue
            try:
                size = f.stat().st_size
            except OSError:
                continue
            if size > max_file_bytes:
                out.skipped_large.append(p)
                continue
            if not is_text(f):
                out.skipped_binary += 1
                continue
            body = read_text(f)
            if redact_secrets:
                body, c = redact.redact(body)
                counts += c
            texts[p] = body
        fitted = fit(texts, max_tokens, counter())
        m = out.meta
        m.files, m.tokens, m.redactions = len(fitted.kept), fitted.tokens, dict(counts)
        m.dropped = [*fitted.dropped, *[f"{p} (over {max_file_bytes // 1000} KB)" for p in out.skipped_large]]
        out.text = render.RENDERERS[fmt](fitted.kept, m)
        return out
    finally:
        if tmp:
            tmp.cleanup()
