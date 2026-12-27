"""Grep with context lines: base problem and variants."""

import re
import sys
from collections import deque
from typing import Callable, Deque, Iterable, Iterator, List, NamedTuple, Sequence, Tuple

BLOCK_SEPARATOR = "--"


class SelectedLine(NamedTuple):
    """One output line: its number from 1, its text, and whether it matches."""

    number: int
    text: str
    is_match: bool


def _check_counts(before: int, after: int) -> None:
    for name, value in (("before", before), ("after", after)):
        # bool is a subclass of int, so it needs its own test.
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise ValueError(f"{name} must be an integer of at least 0")


def _build_matcher(
    pattern: str, ignore_case: bool, use_regex: bool, invert: bool
) -> Callable[[str], bool]:
    """Prepare the pattern once and return a yes or no test for one line."""
    if use_regex:
        try:
            compiled = re.compile(pattern, re.IGNORECASE if ignore_case else 0)
        except (re.error, OverflowError, RecursionError) as error:
            # A huge repeat count or very deep nesting does not raise re.error.
            raise ValueError(f"invalid regular expression: {error}") from error

        def contains(line: str) -> bool:
            return compiled.search(line) is not None

    elif ignore_case:
        folded = pattern.casefold()

        def contains(line: str) -> bool:
            return folded in line.casefold()

    else:

        def contains(line: str) -> bool:
            return pattern in line

    # The two bools differ exactly when the line should be selected.
    return lambda line: contains(line) != invert


def grep_context(
    lines: Sequence[str], pattern: str, before: int = 0, after: int = 0
) -> List[str]:
    """Return the lines that contain pattern, plus their context, in order.

    The context is up to `before` lines above and `after` lines below each
    match. Each document line appears at most once. Raise ValueError when a
    count is negative or is not an int.
    """
    _check_counts(before, after)
    result: List[str] = []
    next_free = 0  # Every index below this one is already decided.
    for index, line in enumerate(lines):
        if pattern in line:
            start = max(next_free, index - before)
            end = min(len(lines), index + after + 1)
            result.extend(lines[start:end])
            next_free = end
    return result


def find_blocks(
    lines: Sequence[str], pattern: str, before: int = 0, after: int = 0
) -> List[Tuple[int, int]]:
    """Return the merged blocks as (first, last) pairs, in order.

    Line numbers start at 1 and both ends are included. Blocks that overlap
    or touch are one block. Raise ValueError for an invalid count.
    """
    _check_counts(before, after)
    blocks: List[Tuple[int, int]] = []
    for number, line in enumerate(lines, start=1):
        if pattern in line:
            first = max(1, number - before)
            last = min(len(lines), number + after)
            if blocks and first <= blocks[-1][1] + 1:
                blocks[-1] = (blocks[-1][0], last)  # last never decreases
            else:
                blocks.append((first, last))
    return blocks


def stream_context(
    lines: Iterable[str],
    pattern: str,
    before: int = 0,
    after: int = 0,
    *,
    ignore_case: bool = False,
    use_regex: bool = False,
    invert: bool = False,
) -> Iterator[SelectedLine]:
    """Yield a SelectedLine for each match and each context line, in order.

    `lines` may be any iterable, even one that never ends. A record is yielded
    before any line after the one that decides it is read. Lines that can no
    longer be yielded are not kept. `invert` selects the lines that do not
    match. Raise ValueError at the call for an invalid count or expression.
    """
    _check_counts(before, after)
    selects = _build_matcher(pattern, ignore_case, use_regex, invert)
    # The checks run here because a generator body starts only at next().
    return _stream(lines, selects, before, after)


def _stream(
    lines: Iterable[str], selects: Callable[[str], bool], before: int, after: int
) -> Iterator[SelectedLine]:
    # Lines that were not yielded and may become leading context.
    # deque rejects a maxlen above sys.maxsize, so cap it.
    waiting: Deque[SelectedLine] = deque(maxlen=min(before, sys.maxsize))
    after_left = 0  # Trailing context lines still owed to the last match.
    for number, text in enumerate(lines, start=1):
        if selects(text):
            while waiting:
                yield waiting.popleft()
            yield SelectedLine(number, text, True)
            after_left = after
        elif after_left > 0:
            yield SelectedLine(number, text, False)
            after_left -= 1
        else:
            waiting.append(SelectedLine(number, text, False))


def grep_report(
    lines: Iterable[str],
    pattern: str,
    before: int = 0,
    after: int = 0,
    *,
    ignore_case: bool = False,
    use_regex: bool = False,
    invert: bool = False,
) -> List[str]:
    """Return printable output lines in the style of `grep -n`.

    A selected line is "number:text" and a context line is "number-text".
    BLOCK_SEPARATOR stands between two blocks when document lines are missing
    between them, unless both counts are 0. Raise ValueError as
    stream_context does.
    """
    records = stream_context(
        lines,
        pattern,
        before,
        after,
        ignore_case=ignore_case,
        use_regex=use_regex,
        invert=invert,
    )
    wants_separator = before > 0 or after > 0
    report: List[str] = []
    previous = 0
    for number, text, is_match in records:
        if wants_separator and report and number > previous + 1:
            report.append(BLOCK_SEPARATOR)
        report.append(f"{number}{':' if is_match else '-'}{text}")
        previous = number
    return report


def context_per_match(
    lines: Sequence[str], pattern: str, before: int = 0, after: int = 0
) -> List[List[str]]:
    """Return one list of lines for each match, without merging.

    Each list holds the match and its own context in document order, so a
    document line can be in several lists. Raise ValueError for an invalid
    count.
    """
    _check_counts(before, after)
    return [
        list(lines[max(0, index - before) : index + after + 1])
        for index, line in enumerate(lines)
        if pattern in line
    ]
