"""Count the valid IPv4 addresses that appear in lines of text."""

from __future__ import annotations

import heapq
import re
from collections import Counter
from typing import Callable, Dict, Iterable, List, Mapping, Tuple

# A longest run of letters, digits, underscores and dots. In a str pattern, \w
# covers the letters and digits of every script, plus the underscore.
_TOKEN = re.compile(r"[\w.]+")
_DIGITS = frozenset("0123456789")

Counts = List[Tuple[str, int]]
Fetch = Callable[[str, Dict[str, str]], Mapping[str, object]]


def _is_part(part: str) -> bool:
    # The length test runs before int(), so a huge digit run is never converted.
    if not 1 <= len(part) <= 3 or not _DIGITS.issuperset(part):
        return False
    if len(part) > 1 and part[0] == "0":
        return False
    return int(part) <= 255


def _is_address(token: str) -> bool:
    parts = token.split(".")
    return len(parts) == 4 and all(_is_part(part) for part in parts)


def _tally(lines: Iterable[str], trim_end_dots: bool = False) -> Counter:
    seen: Counter = Counter()
    for line in lines:
        for match in _TOKEN.finditer(line):
            token = match.group()
            if trim_end_dots:
                token = token.rstrip(".")
            if _is_address(token):
                seen[token] += 1
    return seen


def _rank(pair: Tuple[str, int]) -> Tuple[int, str]:
    address, count = pair
    return -count, address


def count_addresses(lines: Iterable[str]) -> Counts:
    """Return (address, count) pairs for the valid IPv4 addresses in lines.

    Higher counts come first. Equal counts are ordered by the address string,
    from small to large. Return [] when there is no valid address.
    """
    return sorted(_tally(lines).items(), key=_rank)


def count_addresses_in_prose(lines: Iterable[str]) -> Counts:
    """Return the same kind of list as count_addresses. Dots at the end of a
    token are treated as punctuation and are not part of the token."""
    return sorted(_tally(lines, trim_end_dots=True).items(), key=_rank)


def top_addresses(lines: Iterable[str], k: int) -> Counts:
    """Return the first k pairs of count_addresses(lines), or all of them when
    there are fewer than k. Raise ValueError when k is negative."""
    if k < 0:
        raise ValueError("k must not be negative")
    return heapq.nsmallest(k, _tally(lines).items(), key=_rank)


def solve(data: str) -> str:
    """Read N from the first line of data and scan the next N lines.

    Return one "<ip> <count>" line per distinct address, in the order of
    count_addresses, joined with newlines. Return "" when there is none. Raise
    ValueError when N is not a whole number of at least 1, or when fewer than N
    text lines follow it.
    """
    rows = data.split("\n")
    if rows[-1] == "":
        rows.pop()  # The final newline does not start another line.
    header = rows[0].strip() if rows else ""
    if not header or not _DIGITS.issuperset(header) or int(header) < 1:
        raise ValueError("the first line must be a whole number of at least 1")
    n = int(header)
    if len(rows) - 1 < n:
        raise ValueError(f"expected {n} text lines, found {len(rows) - 1}")
    return "\n".join(f"{ip} {count}" for ip, count in count_addresses(rows[1 : n + 1]))


def count_from_urls(
    urls: Iterable[str],
    headers: Mapping[str, str],
    field: str,
    fetch: Fetch,
) -> Counts:
    """Call fetch(url, headers) for each URL, take the string stored under field
    in each response, and return count_addresses of the combined text.

    Raise ValueError when a response has no string under field. Errors raised by
    fetch are not caught. The headers argument is not changed.
    """
    texts = []
    for url in urls:
        value = fetch(url, dict(headers)).get(field)
        if not isinstance(value, str):
            raise ValueError(f"no string field {field!r} in the response of {url}")
        texts.append(value)
    return count_addresses("\n".join(texts).split("\n"))
