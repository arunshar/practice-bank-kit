"""Reverse every alphanumeric run in a string, plus four variants."""

from typing import Callable, Iterable, Iterator, List


def _is_run_char(char: str) -> bool:
    # str.isalnum would also accept accented letters and non-ASCII digits.
    return "a" <= char <= "z" or "A" <= char <= "Z" or "0" <= char <= "9"


def _require_text(text: str) -> None:
    if not isinstance(text, str):
        raise ValueError("text must be a str")


def _reverse_runs(chars: List[str], belongs: Callable[[str], bool]) -> None:
    """Reverse each run of `chars` in place."""
    n = len(chars)
    start = 0
    while start < n:
        if not belongs(chars[start]):
            start += 1
            continue
        # chars[start:end] is the run. `end` stops on the first outsider.
        end = start + 1
        while end < n and belongs(chars[end]):
            end += 1
        left, right = start, end - 1
        while left < right:
            chars[left], chars[right] = chars[right], chars[left]
            left += 1
            right -= 1
        start = end


def reverse_alphanumeric_runs(text: str) -> str:
    """Return `text` with every maximal run of A-Z, a-z and 0-9 reversed.

    Every other character keeps its index. Raise ValueError when `text` is
    not a str.
    """
    _require_text(text)
    chars = list(text)
    _reverse_runs(chars, _is_run_char)
    return "".join(chars)


def reverse_alphanumeric_runs_in_place(chars: List[str]) -> None:
    """Change `chars` so that every maximal alphanumeric run is reversed.

    `chars` is a list of single characters. Return None. Raise ValueError, and
    leave the list unchanged, when `chars` is not a list or when an item is not
    a str of length 1.
    """
    if not isinstance(chars, list):
        raise ValueError("chars must be a list")
    for char in chars:
        if not isinstance(char, str) or len(char) != 1:
            raise ValueError("each item must be a single character")
    _reverse_runs(chars, _is_run_char)


def iter_reverse_alphanumeric_runs(chunks: Iterable[str]) -> Iterator[str]:
    """Yield non-empty pieces that join to the answer for the joined chunks.

    A run may continue from one chunk to the next. After each chunk, every
    character that later input cannot change has been yielded. Raise ValueError
    on reaching a chunk that is not a str.
    """
    run: List[str] = []  # the open run, which the next chunk may extend
    for chunk in chunks:
        if not isinstance(chunk, str):
            raise ValueError("each chunk must be a str")
        ready: List[str] = []
        for char in chunk:
            if _is_run_char(char):
                run.append(char)
            else:
                ready.extend(reversed(run))
                run.clear()
                ready.append(char)
        if ready:
            yield "".join(ready)
    if run:
        yield "".join(reversed(run))


def reverse_runs_where(text: str, belongs: Callable[[str], bool]) -> str:
    """Return `text` with every maximal run of accepted characters reversed.

    `belongs(char)` says whether one character is a run character. Every other
    character keeps its index. Raise ValueError when `text` is not a str or
    `belongs` is not callable.
    """
    _require_text(text)
    if not callable(belongs):
        raise ValueError("belongs must be callable")
    chars = list(text)
    _reverse_runs(chars, belongs)
    return "".join(chars)


def reverse_across_fixed(text: str) -> str:
    """Return `text` with all its alphanumeric characters in opposite order.

    They are treated as one sequence over the whole string. Every other
    character keeps its index. Raise ValueError when `text` is not a str.
    """
    _require_text(text)
    chars = list(text)
    left, right = 0, len(chars) - 1
    while left < right:
        if not _is_run_char(chars[left]):
            left += 1
        elif not _is_run_char(chars[right]):
            right -= 1
        else:
            chars[left], chars[right] = chars[right], chars[left]
            left += 1
            right -= 1
    return "".join(chars)
