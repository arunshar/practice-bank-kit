"""v003: Host log key-value parser. Standard library only.

parse_line reads one line in a single left-to-right pass. parse_line_alternative
does the same job with regular expressions. parse_lines and parse_log are
generators, so only the current line and its dict are alive inside them.
"""
from __future__ import annotations

import os
import re
from typing import Iterable, Iterator

# [0-9] instead of \d, because \d also accepts non-ASCII digits.
_DATE = r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
_TIME = r"[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?(?:Z|[+-][0-9]{2}:?[0-9]{2})?"
# Either "dateTtime" or "date time" with exactly one space, then a separator or the end.
_TIMESTAMP = re.compile(rf"{_DATE}[T ]{_TIME}(?=[ \t]|\Z)")

_SEPARATORS = " \t"

# One pair, together with the separators in front of it. The quoted branch needs its
# closing quote, and (?!") stops an open quote from being read as an unquoted value.
_PAIR = re.compile(
    r'[ \t]+([\w.-]+)='
    r'(?:"([^"\\]*(?:\\.[^"\\]*)*)"(?=[ \t]|\Z)|(?!")([^ \t]*))',
    re.DOTALL,
)
_TAIL = re.compile(r"[ \t]*\Z")
_ESCAPE = re.compile(r'\\(["\\])')


def _strip_newline(line: str) -> str:
    """Remove one trailing LF or CRLF (a final lone CR is removed too)."""
    if line.endswith("\n"):
        line = line[:-1]
    if line.endswith("\r"):
        line = line[:-1]
    return line


def _read_quoted(line: str, i: int) -> tuple[str, int]:
    """Read the quoted value that opens at line[i]. Return it and the next index."""
    n = len(line)
    i += 1
    parts: list[str] = []
    while i < n:
        ch = line[i]
        if ch == '"':
            i += 1
            if i < n and line[i] not in _SEPARATORS:
                raise ValueError(f"text follows the closing quote at column {i}")
            return "".join(parts), i
        # Only \" and \\ are escapes. Any other backslash is ordinary text.
        if ch == "\\" and i + 1 < n and line[i + 1] in '"\\':
            i += 1
            ch = line[i]
        parts.append(ch)
        i += 1
    raise ValueError("unterminated quoted value")


def parse_line(line: str) -> dict[str, str] | None:
    """Return the record for one log line, or None for a blank line."""
    line = _strip_newline(line)
    if not line.strip():
        return None
    stamp = _TIMESTAMP.match(line)
    if stamp is None:
        raise ValueError("the line does not start with a timestamp")
    record = {"timestamp": stamp.group()}
    i, n = stamp.end(), len(line)
    while True:
        while i < n and line[i] in _SEPARATORS:
            i += 1
        if i == n:
            return record
        start = i
        # str.isalnum() plus "_" is exactly what \w matches in a str pattern.
        while i < n and (line[i].isalnum() or line[i] in "_.-"):
            i += 1
        if i == start or i == n or line[i] != "=":
            raise ValueError(f"expected key= at column {start}")
        key = line[start:i]
        i += 1
        if i < n and line[i] == '"':
            value, i = _read_quoted(line, i)
        else:
            start = i
            while i < n and line[i] not in _SEPARATORS:
                i += 1
            value = line[start:i]
        record[key] = value  # a repeated key keeps the last value


def parse_line_alternative(line: str) -> dict[str, str] | None:
    """Alternative: Return the same result as parse_line for the same input."""
    line = _strip_newline(line)
    if not line.strip():
        return None
    stamp = _TIMESTAMP.match(line)
    if stamp is None:
        raise ValueError("the line does not start with a timestamp")
    record = {"timestamp": stamp.group()}
    pos = stamp.end()
    while not _TAIL.match(line, pos):
        pair = _PAIR.match(line, pos)
        if pair is None:
            raise ValueError(f"malformed pair after column {pos}")
        key, quoted, plain = pair.groups()
        record[key] = plain if quoted is None else _ESCAPE.sub(r"\1", quoted)
        pos = pair.end()
    return record


def parse_lines(lines: Iterable[str], on_error: str = "raise") -> Iterator[dict[str, str]]:
    """Return an iterator with one record for each non-blank line, in input order.

    on_error is "raise" (ValueError that names the line number) or "skip".
    """
    if on_error not in ("raise", "skip"):
        raise ValueError('on_error must be "raise" or "skip"')
    for number, line in enumerate(lines, start=1):
        try:
            record = parse_line(line)
        except ValueError as exc:
            if on_error == "skip":
                continue
            raise ValueError(f"line {number}: {exc}") from exc
        if record is not None:
            yield record


def parse_log(path: str | os.PathLike[str], on_error: str = "raise") -> Iterator[dict[str, str]]:
    """Return an iterator over the records of the log file at path."""
    # newline="\n" keeps a stray CR inside a value from splitting the line.
    # utf-8-sig drops a byte order mark, and "replace" survives a bad byte.
    with open(path, encoding="utf-8-sig", errors="replace", newline="\n") as handle:
        yield from parse_lines(handle, on_error)
