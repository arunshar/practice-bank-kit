"""Count and Say (bank question i060), standard library only."""

from itertools import groupby
from typing import Iterable, Iterator

MAX_TERM = 30
MAX_STREAM_TERM = 100
MAX_SEED_LENGTH = 100

_DIGITS = frozenset("0123456789")


def _check_index(n: int, upper: int) -> None:
    # bool is a subclass of int, so it needs its own check.
    if not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= upper:
        raise ValueError(f"n must be an int from 1 to {upper}, got {n!r}")


def _check_digits(text: str) -> None:
    if not isinstance(text, str) or not _DIGITS.issuperset(text):
        raise ValueError("expected a string of the digits 0 to 9")


def _describe(chars: Iterable[str]) -> Iterator[str]:
    """Yield the description of ``chars`` one character at a time.

    groupby reads its input lazily and keeps only the current run.
    """
    for digit, run in groupby(chars):
        yield from str(sum(1 for _ in run))
        yield digit


def say(digits: str) -> str:
    """Return the spoken description of a string of the digits 0 to 9."""
    _check_digits(digits)
    return "".join(_describe(digits))


def term_from(seed: str, n: int) -> str:
    """Return term ``n`` of the sequence whose term 1 is ``seed``."""
    _check_digits(seed)
    if not 1 <= len(seed) <= MAX_SEED_LENGTH:
        raise ValueError(f"seed must have 1 to {MAX_SEED_LENGTH} digits")
    _check_index(n, MAX_TERM)
    term = seed
    for _ in range(n - 1):
        term = "".join(_describe(term))
    return term


def count_and_say(n: int) -> str:
    """Return term ``n`` of the sequence that starts from "1"."""
    return term_from("1", n)


def iter_term(n: int) -> Iterator[str]:
    """Return an iterator over the characters of term ``n``, starting from "1"."""
    # This is a plain function, so a bad n raises here and not at the first read.
    _check_index(n, MAX_STREAM_TERM)
    chars: Iterator[str] = iter("1")
    # One lazy stage per term. At most 99 stages are nested, which stays well
    # under Python's default recursion limit.
    for _ in range(n - 1):
        chars = _describe(chars)
    return chars
