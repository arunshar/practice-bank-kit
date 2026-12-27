"""Newspaper page layout and text justification to a fixed line width.

Provides a bordered page with one alignment per paragraph, full justification, a
version that cuts long words into pieces, a streaming version, and a version that
chooses the line breaks with the smallest total penalty.
"""
from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence

ALIGNMENTS = ("left", "right", "center", "justify")


def _validate_width(width: int) -> None:
    if isinstance(width, bool) or not isinstance(width, int) or width < 1:
        raise ValueError(f"width must be a positive integer, got {width!r}")


def _validate_collection(words: Iterable[str]) -> None:
    if isinstance(words, str):
        raise ValueError("expected a collection of words, got a single string")


def _validate_word(word: str) -> None:
    if not isinstance(word, str) or word.split() != [word]:
        raise ValueError(f"invalid word {word!r}")


def _validate_words(words: Sequence[str], width: int) -> None:
    _validate_collection(words)
    for word in words:
        _validate_word(word)
        if len(word) > width:
            raise ValueError(f"word {word!r} does not fit in width {width}")


def _left_line(line: Sequence[str], width: int) -> str:
    """Join the words with single spaces and pad on the right."""
    return " ".join(line).ljust(width)


def _full_line(line: Sequence[str], width: int) -> str:
    """Stretch the gaps so that the line fills the width on both sides."""
    if len(line) == 1:
        return line[0].ljust(width)
    gaps = len(line) - 1
    spaces = width - sum(len(word) for word in line)
    base, extra = divmod(spaces, gaps)
    parts: list[str] = []
    for i, word in enumerate(line[:-1]):
        parts.append(word)
        parts.append(" " * (base + (1 if i < extra else 0)))
    parts.append(line[-1])
    return "".join(parts)


def _pack_lines(words: Sequence[str], width: int) -> list[list[str]]:
    """Group the words greedily, with as many words on each line as fit."""
    lines: list[list[str]] = []
    current: list[str] = []
    used = 0  # length of the current line with single spaces
    for word in words:
        needed = len(word) if not current else used + 1 + len(word)
        if needed <= width:
            current.append(word)
            used = needed
        else:
            lines.append(current)
            current = [word]
            used = len(word)
    if current:
        lines.append(current)
    return lines


def _render(lines: Sequence[Sequence[str]], width: int) -> list[str]:
    """Justify every line except the last, which is left-justified."""
    last = len(lines) - 1
    return [_left_line(line, width) if i == last else _full_line(line, width)
            for i, line in enumerate(lines)]


def justify(words: Sequence[str], width: int) -> list[str]:
    """Return the fully justified lines, each exactly `width` characters long."""
    _validate_width(width)
    _validate_words(words, width)
    return _render(_pack_lines(words, width), width)


def justify_breaking(words: Sequence[str], width: int) -> list[str]:
    """Justify the text after cutting long words into pieces of `width` characters."""
    _validate_width(width)
    _validate_collection(words)
    pieces: list[str] = []
    for word in words:
        _validate_word(word)
        for start in range(0, len(word), width):
            pieces.append(word[start:start + width])
    return justify(pieces, width)


def _align(text: str, alignment: str, width: int) -> str:
    if alignment == "left":
        return text.ljust(width)
    if alignment == "right":
        return text.rjust(width)
    return text.center(width)


def layout_page(paragraphs: Sequence[Sequence[str]], alignments: Sequence[str],
                width: int) -> list[str]:
    """Lay out each paragraph with its own alignment inside a border of asterisks."""
    _validate_width(width)
    if len(paragraphs) != len(alignments):
        raise ValueError("paragraphs and alignments must have the same length")

    border = "*" * (width + 2)
    rows = [border]
    for words, alignment in zip(paragraphs, alignments):
        if alignment not in ALIGNMENTS:
            raise ValueError(f"unknown alignment {alignment!r}")
        if alignment == "justify":
            body = justify(words, width)
        else:
            _validate_words(words, width)
            body = [_align(" ".join(line), alignment, width)
                    for line in _pack_lines(words, width)]
        rows.extend(f"*{text}*" for text in body)
    rows.append(border)
    return rows


def justify_stream(words: Iterable[str], width: int) -> Iterator[str]:
    """Return an iterator over the justified lines, holding one line in memory."""
    _validate_width(width)
    _validate_collection(words)

    def generate() -> Iterator[str]:
        current: list[str] = []
        used = 0
        for word in words:
            if len(word) > width:
                raise ValueError(f"word {word!r} does not fit in width {width}")
            if current and used + 1 + len(word) > width:
                yield _full_line(current, width)
                current = []
            used = used + 1 + len(word) if current else len(word)
            current.append(word)
        if current:
            yield _left_line(current, width)

    return generate()


def balanced_lines(words: Sequence[str], width: int) -> list[str]:
    """Return the lines whose breaks minimize the sum of squared spare spaces.

    The last line is free. Dynamic programming over suffixes, O(n * width) time.
    """
    _validate_width(width)
    _validate_words(words, width)

    n = len(words)
    best: list[float] = [float("inf")] * n + [0]
    split = [n] * (n + 1)
    for i in range(n - 1, -1, -1):
        used = -1
        for j in range(i + 1, n + 1):
            used += 1 + len(words[j - 1])
            if used > width:
                break
            cost = 0 if j == n else (width - used) ** 2 + best[j]
            if cost < best[i]:
                best[i] = cost
                split[i] = j

    lines: list[Sequence[str]] = []
    start = 0
    while start < n:
        lines.append(words[start:split[start]])
        start = split[start]
    return _render(lines, width)


if __name__ == "__main__":
    for row in justify(["maps", "help", "us", "find", "the", "way", "home"], 15):
        print(f"|{row}|")
