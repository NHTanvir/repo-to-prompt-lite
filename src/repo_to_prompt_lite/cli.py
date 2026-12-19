"""repo-to-prompt-lite <path|url> [--max-tokens N] [--format txt|md|xml] [-o FILE|-]"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .pack import pack
from .source import SourceError


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="repo-to-prompt-lite", description="Turn a Git repo into one LLM prompt that fits your context window."
    )
    p.add_argument("--version", action="version", version=__version__)
    p.add_argument("source", help="a folder, or a Git URL (https, ssh, file; /tree/<ref>/<path> is understood)")
    p.add_argument("--max-tokens", type=int, help="trim to this many tokens: README, manifests and entry points first")
    p.add_argument("--format", choices=["txt", "md", "xml"], default="txt")
    p.add_argument("--include", action="append", metavar="GLOB", help="only these files (repeatable)")
    p.add_argument("--exclude", action="append", metavar="GLOB", help="skip these files (repeatable)")
    p.add_argument("--ref", help="branch or tag (also taken from a /tree/<ref> URL)")
    p.add_argument("-o", "--output", default="-", help="file to write, or - for stdout (default)")
    p.add_argument("--max-file-kb", type=int, default=256, help="skip files larger than this")
    p.add_argument(
        "--no-redact", action="store_true", help="keep .env and key files and do not scrub tokens (at your own risk)"
    )
    a = p.parse_args(argv)
    try:
        res = pack(a.source, a.max_tokens, a.format, a.include, a.exclude, a.ref, not a.no_redact, a.max_file_kb * 1000)
    except (SourceError, ValueError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    except FileNotFoundError:
        print("error: git was not found on PATH", file=sys.stderr)
        return 3
    if a.output == "-":
        getattr(sys.stdout, "reconfigure", lambda **_k: None)(encoding="utf-8")
        sys.stdout.write(res.text)
    else:
        Path(a.output).write_text(res.text, encoding="utf-8")
    print(res.summary, file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
