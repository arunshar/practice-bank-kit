"""u055: text justification to a fixed line width.

Base problem: justify, and format_text for the input format of the source.
Variants: justify_breaking, layout_page, justify_stream, balanced_lines.
Every function is iterative, so long inputs do not reach Python's recursion limit.
"""
from __future__ import annotations

from collections.abc import Iterable, Iterator, Sequence

ALIGNMENTS = ("left", "right", "center", "justify")


# ---------------------------------------------------------------- validation

def _check_width(width: int) -> None:
    # bool is a subclass of int, so True would otherwise pass as a width of 1.
    if isinstance(width, bool) or not isinstance(width, int) or width < 1:
        raise ValueError(f"width must be an integer of at least 1, got {width!r}")


def _check_words(words: Iterable[str]) -> None:
    # A plain string is an iterable of characters, which is almost surely a caller mistake.
    if isinstance(words, str):
        raise ValueError("words must be a collection of words, not one string")


def _check_word(word: str, width: int | None) -> None:
    """Reject a word that would break the layout. A width of None skips the length test."""
    if not isinstance(word, str) or not word:
        raise ValueError(f"each word must be a non-empty string, got {word!r}")
    if any(ch.isspace() for ch in word):
        raise ValueError(f"a word may not contain whitespace, got {word!r}")
    if width is not None and len(word) > width:
        raise ValueError(f"word {word!r} is longer than the width {width}")


# ---------------------------------------------------------------- shared steps

def _spread_line(line: Sequence[str], letters: int, width: int) -> str:
    """Pad one line to the width. `letters` is the total length of its words."""
    gaps = len(line) - 1
    if gaps == 0:
        return line[0].ljust(width)
    # Each gap gets `each` spaces, and the first `extra` gaps get one more.
    each, extra = divmod(width - letters, gaps)
    wide, narrow = " " * (each + 1), " " * each
    head = wide.join(line[: extra + 1])
    tail = narrow.join(line[extra + 1:])
    # When every gap is narrow (extra == 0), head is just the first word.
    return head + narrow + tail


def _pack(words: Sequence[str], width: int) -> Iterator[tuple[int, int, int]]:
    """Yield (start, end, letters) for each greedy line, with `end` exclusive."""
    start = 0
    while start < len(words):
        end = start
        letters = 0
        # With words[start:end] on the line, one more word needs end - start gaps.
        while end < len(words) and letters + len(words[end]) + (end - start) <= width:
            letters += len(words[end])
            end += 1
        yield start, end, letters
        start = end


# ---------------------------------------------------------------- base problem

def justify(words: Sequence[str], width: int) -> list[str]:
    """Base problem: Return the justified lines, each exactly `width` characters long."""
    _check_width(width)
    _check_words(words)
    for word in words:
        _check_word(word, width)

    lines: list[str] = []
    for start, end, letters in _pack(words, width):
        if end == len(words):  # the last line is left-justified
            lines.append(" ".join(words[start:end]).ljust(width))
        else:
            lines.append(_spread_line(words[start:end], letters, width))
    return lines


def format_text(text: str) -> str:
    """Source input format: Return the justified lines of `text`, joined by newlines.

    The first line of `text` is the width, and the rest holds the words.
    """
    first, _, rest = text.partition("\n")
    digits = first.strip()
    # int() would also accept "+16", "1_6" and digits of other scripts.
    if not digits or any(ch not in "0123456789" for ch in digits):
        raise ValueError(f"the first line must be the width in digits, got {first!r}")
    return "\n".join(justify(rest.split(), int(digits)))


# ---------------------------------------------------------------- variants

def justify_breaking(words: Sequence[str], width: int) -> list[str]:
    """Variant 1: Return the justified lines when a word may be longer than the width."""
    _check_width(width)
    _check_words(words)
    pieces: list[str] = []
    for word in words:
        _check_word(word, None)
        # The range never yields an empty piece, even when len(word) is a multiple of width.
        pieces.extend(word[i:i + width] for i in range(0, len(word), width))
    return justify(pieces, width)


def _center(text: str, width: int) -> str:
    # str.center puts an odd spare space on a side that depends on the parity, so do it by hand.
    left = (width - len(text)) // 2
    return (" " * left + text).ljust(width)


def layout_page(paragraphs: Sequence[Sequence[str]], alignments: Sequence[str],
                width: int) -> list[str]:
    """Variant 2: Return the page rows, including the border of asterisks."""
    _check_width(width)
    if len(paragraphs) != len(alignments):
        raise ValueError("each paragraph needs exactly one alignment")

    border = "*" * (width + 2)
    rows = [border]
    for words, alignment in zip(paragraphs, alignments):
        if alignment not in ALIGNMENTS:
            raise ValueError(f"unknown alignment {alignment!r}")
        _check_words(words)
        for word in words:
            _check_word(word, width)
        if alignment == "justify":
            body = justify(words, width)
        else:
            texts = [" ".join(words[start:end]) for start, end, _ in _pack(words, width)]
            if alignment == "left":
                body = [text.ljust(width) for text in texts]
            elif alignment == "right":
                body = [text.rjust(width) for text in texts]
            else:
                body = [_center(text, width) for text in texts]
        rows.extend(f"*{line}*" for line in body)
    rows.append(border)
    return rows


def justify_stream(words: Iterable[str], width: int) -> Iterator[str]:
    """Variant 3: Return an iterator over the justified lines."""
    # The checks run here, at the call. A generator body would delay them to the first next().
    _check_width(width)
    _check_words(words)
    return _stream_lines(words, width)


def _stream_lines(words: Iterable[str], width: int) -> Iterator[str]:
    line: list[str] = []
    letters = 0
    for word in words:
        _check_word(word, width)
        if line and letters + len(word) + len(line) > width:
            # Another word exists, so the held line is not the last one.
            yield _spread_line(line, letters, width)
            line, letters = [], 0
        line.append(word)
        letters += len(word)
    if line:
        yield " ".join(line).ljust(width)


def balanced_lines(words: Sequence[str], width: int) -> list[str]:
    """Variant 4: Return the lines whose breaks have the smallest total penalty."""
    _check_width(width)
    _check_words(words)
    for word in words:
        _check_word(word, width)

    n = len(words)
    # best[i] is the smallest penalty for words[i:], and next_start[i] ends its first line.
    best = [0] * (n + 1)
    next_start = [n] * (n + 1)
    for i in range(n - 1, -1, -1):
        used = -1  # natural length of words[i:j], where the first word needs no space
        least: int | None = None
        for j in range(i + 1, n + 1):
            used += 1 + len(words[j - 1])
            if used > width:
                break
            penalty = 0 if j == n else (width - used) ** 2 + best[j]
            # "<=" keeps the longest first line among equal penalties.
            if least is None or penalty <= least:
                least, next_start[i] = penalty, j
        assert least is not None  # one word always fits, because it passed _check_word
        best[i] = least

    lines: list[str] = []
    start = 0
    while start < n:
        end = next_start[start]
        line = words[start:end]
        if end == n:
            lines.append(" ".join(line).ljust(width))
        else:
            lines.append(_spread_line(line, sum(map(len, line)), width))
        start = end
    return lines


if __name__ == "__main__":
    for row in format_text("16\nThis is an example of text justification.").split("\n"):
        print(f"|{row}|")
