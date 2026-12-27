"""j045: HTTP Accept-Language resolver.

Public entry points:

parse_header     reads a header into a list of Preference values
match_exact      Part 1
match_prefix     Part 2
match_wildcard   Part 3
match_quality    Part 4, with a switch for the refused-last variant
best_language    picks one language to serve (variant)
lookup_language  picks one language and may shorten the client's tag (variant)
"""

from __future__ import annotations

import re
from typing import Iterable, NamedTuple, Optional, Sequence


class Preference(NamedTuple):
    """One entry of the header: a lower-case tag or "*", and its quality in thousandths (0 to 1000)."""

    tag: str
    quality: int


# The character classes are spelled out because \w and \d also accept non-ASCII text.
_TAG = re.compile(r"[A-Za-z]{1,8}(?:-[A-Za-z0-9]{1,8})*")
_QUALITY = re.compile(r"[Qq]=(0(?:\.[0-9]{0,3})?|1(?:\.0{0,3})?)")
_FULL = 1000
_SPACES = " \t"  # the only optional whitespace that HTTP allows


def parse_header(header: str) -> list[Preference]:
    """Return the header entries in their written order.

    A missing quality means 1000. Empty entries between commas are skipped.
    Raise ValueError for a malformed tag, quality or parameter.
    """
    if not isinstance(header, str):
        raise ValueError("the header must be a string")
    preferences: list[Preference] = []
    for raw in header.split(","):
        entry = raw.strip(_SPACES)
        if not entry:
            continue
        tag, *parameters = (piece.strip(_SPACES) for piece in entry.split(";"))
        if tag != "*" and not _TAG.fullmatch(tag):
            raise ValueError(f"malformed language tag: {tag!r}")
        if len(parameters) > 1:
            raise ValueError(f"too many parameters: {entry!r}")
        quality = _FULL
        if parameters:
            found = _QUALITY.fullmatch(parameters[0])
            if not found:
                raise ValueError(f"malformed quality: {parameters[0]!r}")
            # "0.5" becomes "05", then "0500", which is 500 thousandths.
            quality = int(found.group(1).replace(".", "").ljust(4, "0"))
        preferences.append(Preference(tag.lower(), quality))
    return preferences


def match_exact(header: str, supported: Sequence[str]) -> list[str]:
    """Part 1: return the supported languages that the header names in full, in header order.

    Raise ValueError when the header has a parameter or any tag is malformed.
    """
    spelling = {tag.lower(): tag for tag in _clean_supported(supported)}
    wanted = dict.fromkeys(p.tag for p in _parse_plain(header))  # drops repeats, keeps order
    return [spelling[tag] for tag in wanted if tag in spelling]


def match_prefix(header: str, supported: Sequence[str]) -> list[str]:
    """Part 2: like Part 1, but an entry also matches every longer tag that extends it at a hyphen.

    Return the matches in header order, then in server order. Each language appears once.
    Raise ValueError when the header has a parameter or any tag is malformed.
    """
    return _rank([p for p in _parse_plain(header) if p.tag != "*"], supported)


def match_wildcard(header: str, supported: Sequence[str]) -> list[str]:
    """Part 3: like Part 2, but the entry "*" matches every supported language.

    Raise ValueError when the header has a parameter or any tag is malformed.
    """
    return _rank(_parse_plain(header), supported)


def match_quality(header: str, supported: Sequence[str], keep_refused: bool = False) -> list[str]:
    """Part 4: return the acceptable languages from the highest quality to the lowest.

    A language whose quality is 0 is left out. When keep_refused is True, it goes to the end.
    Raise ValueError when the header or a supported tag is malformed.
    """
    return _rank(parse_header(header), supported, keep_refused)


def best_language(header: Optional[str], supported: Sequence[str], default: str) -> str:
    """Return the first language of Part 4, or the default when there is none.

    A header that is None, empty or malformed also gives the default.
    Raise ValueError when a supported tag is malformed or the default is not supported.
    """
    fallback = _supported_default(supported, default)
    try:
        ranked = match_quality(header or "", supported)
    except ValueError:  # the supported tags passed above, so the client's header is at fault
        return fallback
    return ranked[0] if ranked else fallback


def lookup_language(header: Optional[str], supported: Sequence[str], default: str) -> str:
    """Return the supported language that equals a header tag or a shortened form of it.

    Header entries are tried from the highest quality down, and ties keep header order.
    Only the first of repeated entries counts.
    Each tag loses one trailing subtag at a time, and a one-character subtag at the new end
    goes with it. "*" and entries of quality 0 are skipped. A language that Part 4 refuses is
    never chosen by a tag. The default covers every other case, as in best_language.
    Raise ValueError when a supported tag is malformed or the default is not supported.
    """
    fallback = _supported_default(supported, default)
    try:
        preferences = parse_header(header or "")
    except ValueError:
        return fallback
    entries = _first_entries(preferences)
    spelling = {tag.lower(): tag for tag in _clean_supported(supported)}
    # Later copies of a repeated tag are gone here. The dictionary keeps header order, and
    # sorted() is stable.
    for tag, (quality, _) in sorted(entries.items(), key=lambda item: -item[1][0]):
        if tag == "*" or quality == 0:
            continue
        parts = tag.split("-")
        while parts:
            candidate = "-".join(parts)
            if candidate in spelling:
                score = _score(candidate, entries)
                if score is None or score[0] > 0:
                    return spelling[candidate]
            parts.pop()
            while parts and len(parts[-1]) == 1:
                parts.pop()
    return fallback


# ---------------------------------------------------------------------------
# Shared core
# ---------------------------------------------------------------------------


def _parse_plain(header: str) -> list[Preference]:
    """Parse a header of Parts 1 to 3, where parameters do not exist yet."""
    if isinstance(header, str) and ";" in header:
        raise ValueError("parameters are only allowed from Part 4 on")
    return parse_header(header)


def _clean_supported(supported: Iterable[str]) -> list[str]:
    """Check every server tag and drop repeats that differ only in letter case."""
    if isinstance(supported, str):
        raise ValueError("supported must be a list of tags, not one string")
    first_spelling: dict[str, str] = {}
    for tag in supported:
        if not isinstance(tag, str) or not _TAG.fullmatch(tag):
            raise ValueError(f"malformed supported language: {tag!r}")
        first_spelling.setdefault(tag.lower(), tag)
    return list(first_spelling.values())


def _supported_default(supported: Sequence[str], default: str) -> str:
    """Return the server's own spelling of the default language."""
    for tag in _clean_supported(supported):
        if isinstance(default, str) and tag.lower() == default.lower():
            return tag
    raise ValueError(f"the default is not supported: {default!r}")


def _first_entries(preferences: Iterable[Preference]) -> dict[str, tuple[int, int]]:
    """Map each header tag to (quality, position). The first of repeated tags counts."""
    entries: dict[str, tuple[int, int]] = {}
    for position, (tag, quality) in enumerate(preferences):
        entries.setdefault(tag, (quality, position))
    return entries


def _score(tag: str, entries: dict[str, tuple[int, int]]) -> Optional[tuple[int, int]]:
    """Return (quality, position) for one lower-case server tag, or None without a match.

    Only the tag itself, its prefixes at hyphens and "*" can match, so those are the only
    lookups. They run from the most specific to the least specific.
    """
    hits: list[tuple[int, int]] = []
    prefix = tag
    while prefix:
        if prefix in entries:
            hits.append(entries[prefix])
        prefix = prefix.rpartition("-")[0]
    if "*" in entries:
        hits.append(entries["*"])
    if not hits:
        return None
    quality = hits[0][0]  # the most specific entry sets the quality
    return quality, min(position for q, position in hits if q == quality)


def _rank(
    preferences: Iterable[Preference], supported: Sequence[str], keep_refused: bool = False
) -> list[str]:
    """Order the matched server tags by quality, then header position, then server order."""
    entries = _first_entries(preferences)
    scored: list[tuple[int, int, str]] = []
    for tag in _clean_supported(supported):
        score = _score(tag.lower(), entries)
        if score is not None and (score[0] > 0 or keep_refused):
            scored.append((-score[0], score[1], tag))
    scored.sort(key=lambda row: row[:2])  # stable, so equal rows keep the server order
    return [tag for _, _, tag in scored]
