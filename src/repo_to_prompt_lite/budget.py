"""Token estimates offline, filling by tier, head and tail truncation, and the list of what was dropped."""

from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from .rank import order_key, tier


def counter() -> Any:
    """tiktoken's cl100k_base when it happens to be installed, otherwise characters / 4."""
    try:
        import tiktoken

        enc = tiktoken.get_encoding("cl100k_base")
        return lambda s: len(enc.encode(s, disallowed_special=()))
    except Exception:
        return lambda s: math.ceil(len(s) / 4)


@dataclass
class Item:
    path: str
    text: str
    truncated: bool = False
    tokens: int = 0


@dataclass
class Fit:
    kept: list[Item] = field(default_factory=list)
    dropped: list[str] = field(default_factory=list)
    tokens: int = 0


def truncate(text: str, max_tokens: int, count: Any) -> tuple[str, bool]:
    """Keep the head and the tail of a long file with a marker between them."""
    if count(text) <= max_tokens:
        return text, False
    lines = text.splitlines()
    head_n = max(1, int(len(lines) * 0.6))
    tail_n = max(1, int(len(lines) * 0.2))
    while head_n + tail_n > 1 and count("\n".join(lines[:head_n] + lines[-tail_n:])) > max_tokens:
        head_n = max(1, int(head_n * 0.8))
        tail_n = max(1, int(tail_n * 0.8))
        if head_n == 1 and tail_n == 1:
            break
    omitted = len(lines) - head_n - tail_n
    return "\n".join(
        [*lines[:head_n], f"[... {omitted} lines omitted to fit the token budget ...]", *lines[-tail_n:]]
    ), True


def fit(files: dict[str, str], max_tokens: int | None, count: Any, reserve: int = 400) -> Fit:
    """Choose files in tier order until the budget is used. Without a budget everything is kept."""
    result = Fit()
    order = sorted(files, key=order_key)
    if max_tokens is None:
        for p in order:
            t = count(files[p])
            result.kept.append(Item(p, files[p], False, t))
            result.tokens += t
        result.kept.sort(key=lambda i: i.path)
        return result
    remaining = max(0, max_tokens - reserve)
    skipped: dict[str, list[tuple[str, int]]] = defaultdict(list)
    for p in order:
        t = count(files[p])
        if t <= remaining:
            result.kept.append(Item(p, files[p], False, t))
            remaining -= t
            result.tokens += t
        elif tier(p) <= 1 and remaining >= 300:
            text, cut = truncate(files[p], min(remaining, max(600, remaining // 2)), count)
            tt = count(text)
            result.kept.append(Item(p, text, cut, tt))
            remaining -= tt
            result.tokens += tt
            result.dropped.append(f"{p} (truncated)")
        else:
            skipped[p.split("/")[0] if "/" in p else p].append((p, t))
    for top, items in sorted(skipped.items()):
        if len(items) == 1 and "/" not in top:
            result.dropped.append(f"{items[0][0]} (~{items[0][1]} tokens)")
        else:
            result.dropped.append(f"{top}/ ({len(items)} files, ~{sum(t for _, t in items)} tokens)")
    result.kept.sort(key=lambda i: i.path)
    return result
