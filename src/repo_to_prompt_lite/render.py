"""txt (gitingest-like), md and xml with escaped paths."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .budget import Item


@dataclass
class Meta:
    name: str
    ref: str = ""
    commit: str = ""
    files: int = 0
    tokens: int = 0
    dropped: list[str] = field(default_factory=list)
    redactions: dict[str, int] = field(default_factory=dict)


def _attr(s: str) -> str:
    return s.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")


def _body(s: str) -> str:
    """Only the markers that would end a block early are escaped; the code stays readable."""
    return re.sub(r"</(file|repo|tree|dropped)>", r"&lt;/\1>", s)


def head_line(m: Meta) -> str:
    return f"{m.name}" + (f" @ {m.ref}" if m.ref else "") + (f" ({m.commit[:10]})" if m.commit else "")


def txt(items: list[Item], m: Meta) -> str:
    out = [
        f"Repository: {head_line(m)}",
        f"Files: {m.files}   Estimated tokens: {m.tokens}",
        "",
        "Directory structure:",
        *[f"  {i.path}" for i in items],
        "",
    ]
    for i in items:
        out += ["=" * 48, f"FILE: {i.path}", "=" * 48, i.text.rstrip("\n"), ""]
    if m.dropped:
        out += [
            "=" * 48,
            "NOT INCLUDED (over the token budget or filtered)",
            "=" * 48,
            *[f"- {d}" for d in m.dropped],
            "",
        ]
    return "\n".join(out)


def md(items: list[Item], m: Meta) -> str:
    out = [
        f"# {head_line(m)}",
        "",
        f"{m.files} files, about {m.tokens} tokens.",
        "",
        "## Files",
        "",
        *[f"- `{i.path}`" for i in items],
        "",
    ]
    for i in items:
        fence = "```"
        while fence in i.text:
            fence += "`"
        out += [
            f"## {i.path}",
            "",
            f"{fence}{i.path.rsplit('.', 1)[-1] if '.' in i.path else ''}",
            i.text.rstrip("\n"),
            fence,
            "",
        ]
    if m.dropped:
        out += ["## Not included", "", *[f"- {d}" for d in m.dropped], ""]
    return "\n".join(out)


def xml(items: list[Item], m: Meta) -> str:
    out = [
        f'<repo name="{_attr(m.name)}" ref="{_attr(m.ref)}" commit="{_attr(m.commit)}" files="{m.files}" est_tokens="{m.tokens}">',
        "<tree>" + _body("\n".join(i.path for i in items)) + "</tree>",
    ]
    for i in items:
        flag = ' truncated="true"' if i.truncated else ""
        out.append(f'<file path="{_attr(i.path)}"{flag}>{_body(i.text)}</file>')
    if m.dropped:
        out.append("<dropped>" + _body(" · ".join(m.dropped)) + "</dropped>")
    out.append("</repo>")
    return "\n".join(out) + "\n"


RENDERERS = {"txt": txt, "md": md, "xml": xml}
