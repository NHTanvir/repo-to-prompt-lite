"""repo-to-prompt-lite: turn a Git repo into one LLM prompt that fits your context window."""

from .pack import Packed, pack

__version__ = "0.1.0"
__all__ = ["Packed", "pack"]
