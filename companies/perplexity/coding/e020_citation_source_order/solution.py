"""e020: citations in paragraphs and sources in the order of first use."""
from __future__ import annotations

import re

# [0-9] matches the ten ASCII digits only, while \d would also match other scripts.
_CITATION = re.compile(r"\[([0-9]+)\]")


def extract_citations(paragraphs: list[str], unique: bool = False) -> list[int]:
    """Return the citation numbers as they appear, or each one once when unique is true."""
    numbers = [int(digits) for text in paragraphs for digits in _CITATION.findall(text)]
    # A dict keeps its keys in insertion order, so this drops later repeats only.
    return list(dict.fromkeys(numbers)) if unique else numbers


def _plan(paragraphs: list[str], sources: list[str], base: int) -> tuple[list[str], dict[int, int]]:
    """Build the new source list and the old-number to new-number mapping."""
    # A float such as 1.0 equals 1, but it cannot index a list.
    if not isinstance(base, int) or base not in (0, 1):
        raise ValueError("base must be 0 or 1")
    position: dict[str, int] = {}  # source text -> index in the new list
    mapping: dict[int, int] = {}
    for number in extract_citations(paragraphs, unique=True):
        index = number - base
        # A negative index would silently read from the end of the list.
        if not 0 <= index < len(sources):
            raise ValueError(f"citation [{number}] has no source")
        # A source seen before keeps its place, and a new one goes to the end.
        mapping[number] = position.setdefault(sources[index], len(position)) + base
    return list(position), mapping


def reorder_sources(paragraphs: list[str], sources: list[str], base: int = 1) -> list[str]:
    """Return each cited source once, placed by its first citation."""
    return _plan(paragraphs, sources, base)[0]


def renumber_citations(
    paragraphs: list[str], sources: list[str], base: int = 1
) -> tuple[list[str], list[str], dict[int, int]]:
    """Return the rewritten paragraphs, the new sources and the old-to-new number mapping."""
    new_sources, mapping = _plan(paragraphs, sources, base)

    def replace(match: re.Match[str]) -> str:
        return f"[{mapping[int(match.group(1))]}]"

    # One substitution pass reads only the original text, so swaps such as 1 <-> 2 are safe.
    return [_CITATION.sub(replace, text) for text in paragraphs], new_sources, mapping
