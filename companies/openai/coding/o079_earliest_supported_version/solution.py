"""o079: find the earliest version that supports a feature, with few calls to a slow check.

Parts 1 and 2: find_earliest_supported_version.
Part 3: find_earliest_with_few_calls.
Variant 1: find_earliest_with_gaps.
Variant 2: find_all_supported.
Variant 3: release_key.
Variant 4: with_retries.
"""

from __future__ import annotations

import re
import time
from collections.abc import Callable, Sequence

Version = tuple[int, int, int]
Check = Callable[[str], bool]

_VERSION_RE = re.compile(r"([0-9]+)\.([0-9]+)\.([0-9]+)")  # \d would accept non-ASCII digits


def parse_version(version: str) -> Version:
    """Return (major, minor, patch) as integers, so "103.003.02" gives (103, 3, 2).

    Raise ValueError unless the text is three groups of ASCII digits joined by dots.
    """
    match = _VERSION_RE.fullmatch(version)
    if match is None:
        raise ValueError(f"malformed version {version!r}")
    major, minor, patch = match.groups()
    return int(major), int(minor), int(patch)


def _in_order(versions: Sequence[str]) -> list[tuple[Version, str]]:
    """Return (parsed value, text) pairs, oldest first. The first text wins for equal values."""
    texts: dict[Version, str] = {}
    for text in versions:
        texts.setdefault(parse_version(text), text)
    return sorted(texts.items())


# ------------------------------------------------------------ Parts 1 and 2


def find_earliest_supported_version(versions: Sequence[str], is_supported: Check) -> str | None:
    """Parts 1 and 2: return the earliest version for which is_supported is true, or None.

    The result is right for any pattern of support. Raise ValueError on a malformed version.
    """
    for _, text in _in_order(versions):
        if is_supported(text):
            return text  # everything older was checked already
    return None


# ------------------------------------------------------------ Part 3


def _first_true(count: int, test: Callable[[int], bool]) -> int:
    """Return the first index for which test is true, or count when there is none.

    The answers of test must be false up to some index and true from there on.
    """
    low, high = 0, count  # the answer lies in low .. high
    while low < high:
        middle = (low + high) // 2
        if test(middle):
            high = middle  # an earlier index may be true as well
        else:
            low = middle + 1
    return low


def _groups(versions: Sequence[str]) -> list[list[list[str]]]:
    """Return the texts grouped by major and then by minor, oldest first at every level."""
    majors: dict[int, dict[int, list[str]]] = {}
    for (major, minor, _), text in _in_order(versions):
        majors.setdefault(major, {}).setdefault(minor, []).append(text)
    return [list(minors.values()) for minors in majors.values()]


def _remember(is_supported: Check) -> Check:
    """Return a check with the same answers that calls is_supported once per version."""
    answers: dict[str, bool] = {}

    def check(text: str) -> bool:
        if text not in answers:
            answers[text] = bool(is_supported(text))
        return answers[text]

    return check


def find_earliest_with_few_calls(versions: Sequence[str], is_supported: Check) -> str | None:
    """Part 3: return the earliest supported version, or None, with few calls to is_supported.

    The pattern of support must follow the rules of Part 3 in question.md, and the result can
    be wrong when it does not. No version is checked twice. Raise ValueError on a malformed
    version.
    """
    majors = _groups(versions)
    # The latest version of a group answers for the whole group.
    major = _first_true(len(majors), lambda i: is_supported(majors[i][-1][-1]))
    if major == len(majors):
        return None
    minors = majors[major]
    # The last minor and the last patch need no call, because the level above called them.
    minor = _first_true(len(minors) - 1, lambda i: is_supported(minors[i][-1]))
    patches = minors[minor]
    return patches[_first_true(len(patches) - 1, lambda i: is_supported(patches[i]))]


# ------------------------------------------------------------ Variants


def find_earliest_with_gaps(versions: Sequence[str], is_supported: Check) -> str | None:
    """Variant 1: return the earliest supported version, or None, when support may have gaps.

    The only promise is that the latest version of each major and of each minor is supported
    when any version inside it is. No version is checked twice. Raise ValueError on a
    malformed version.
    """
    check = _remember(is_supported)
    for minors in _groups(versions):
        if check(minors[-1][-1]):
            patches = next(patches for patches in minors if check(patches[-1]))
            return next(text for text in patches if check(text))
    return None


def find_all_supported(versions: Sequence[str], is_supported: Check) -> list[str]:
    """Variant 2: return every supported version, oldest first.

    Raise ValueError on a malformed version.
    """
    return [text for _, text in _in_order(versions) if is_supported(text)]


_RELEASE_RE = re.compile(
    r"v?([0-9]+)\.([0-9]+)(?:\.([0-9]+))?"  # v2.1 or 2.1.0
    r"(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"  # -beta.2
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?"  # +build.7
)


def release_key(version: str) -> tuple:
    """Variant 3: return a sort key for text such as "v2.1-beta.2+build7".

    A pre-release sorts before its release. Build metadata after "+" does not change the key.
    Raise ValueError on malformed text.
    """
    match = _RELEASE_RE.fullmatch(version)
    if match is None:
        raise ValueError(f"malformed version {version!r}")
    major, minor, patch, suffix = match.groups()
    numbers = (int(major), int(minor), int(patch or 0))
    if suffix is None:
        return (*numbers, 1, ())
    # Numbers sort before words, and numbers compare by value.
    parts = tuple(
        (0, int(part), "") if re.fullmatch("[0-9]+", part) else (1, 0, part)
        for part in suffix.split(".")
    )
    return (*numbers, 0, parts)


def with_retries(
    is_supported: Check,
    attempts: int = 3,
    first_delay: float = 0.5,
    sleep: Callable[[float], None] = time.sleep,
) -> Check:
    """Variant 4: return a check that calls is_supported again after a TimeoutError.

    It makes at most attempts calls for one version. It waits first_delay seconds before the
    second call and doubles the wait each time. After the last failure it raises that
    TimeoutError. Other errors pass through at once. Raise ValueError when attempts is below
    1 or first_delay is negative.
    """
    if attempts < 1 or first_delay < 0:
        raise ValueError("attempts must be at least 1 and first_delay must not be negative")

    def check(text: str) -> bool:
        delay = first_delay
        for _ in range(attempts - 1):
            try:
                return is_supported(text)
            except TimeoutError:
                sleep(delay)
                delay *= 2
        return is_supported(text)

    return check
