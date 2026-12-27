"""Wrap articles to a fixed width and print them as plain text or a bordered table.

Wrapping and drawing are kept apart. The wrap functions turn a text into lines, and
_draw_box turns blocks of lines into a box. Every table variant reuses these two parts.
"""
from __future__ import annotations

from collections.abc import Iterable, Sequence

LINE_START_PUNCTUATION = ".,;:!?"
ARTICLE_SEPARATOR = "----"

_PADDING = 1
_MIN_CELL = 2 * _PADDING + 1

Cell = tuple[list[str], int]


def _require_int(name: str, value: int, minimum: int) -> None:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{name} must be an integer, got {value!r}")
    if value < minimum:
        raise ValueError(f"{name} must be at least {minimum}, got {value}")


def _require_sequence(name: str, value: Sequence) -> None:
    if isinstance(value, str):
        raise ValueError(f"{name} must be a list, not a single string")


def _split(text: str) -> list[str]:
    if not isinstance(text, str):
        raise ValueError(f"expected a string, got {text!r}")
    return text.split()


def _is_mark(token: str, punctuation: str) -> bool:
    """Return True when the token is punctuation that may not begin a line."""
    return token in punctuation


def _build_chunks(article: str, width: int, punctuation: str) -> list[str]:
    """Attach punctuation to the word before it, so a line can break between any two chunks."""
    chunks: list[str] = []
    for token in _split(article):
        if chunks and _is_mark(token, punctuation):
            chunks[-1] += " " + token
        else:
            chunks.append(token)
    for chunk in chunks:
        if len(chunk) > width:
            raise ValueError(f"{chunk!r} does not fit in a line of {width} characters")
    return chunks


def wrap_words(article: str, width: int,
               punctuation: str = LINE_START_PUNCTUATION) -> list[str]:
    """Fill each line from the top with as many words as the hard rules allow."""
    _require_int("width", width, 1)
    lines: list[str] = []
    current: list[str] = []
    length = 0
    for chunk in _build_chunks(article, width, punctuation):
        needed = len(chunk) + (1 if current else 0)
        if length + needed > width:
            lines.append(" ".join(current))
            current, length = [chunk], len(chunk)
        else:
            current.append(chunk)
            length += needed
    if current:
        lines.append(" ".join(current))
    return lines


def wrap_article(article: str, width: int,
                 punctuation: str = LINE_START_PUNCTUATION) -> list[str]:
    """Wrap one article with the fewest one-word lines, then the fewest lines.

    Dynamic programming over suffixes: cost[i] is the best (one-word lines, lines)
    pair for chunks[i:], and cut[i] is where the first line of that wrap ends.
    """
    _require_int("width", width, 1)
    chunks = _build_chunks(article, width, punctuation)
    n = len(chunks)
    cost: list[tuple[float, float]] = [(float("inf"), float("inf"))] * n + [(0, 0)]
    cut = [n] * n

    for i in range(n - 1, -1, -1):
        length = -1
        for end in range(i + 1, n + 1):
            length += 1 + len(chunks[end - 1])
            if length > width:
                break
            singles, count = cost[end]
            if end - i == 1:
                singles += 1
            candidate = (singles, count + 1)
            if candidate < cost[i]:
                cost[i] = candidate
                cut[i] = end

    lines: list[str] = []
    i = 0
    while i < n:
        lines.append(" ".join(chunks[i:cut[i]]))
        i = cut[i]
    return lines


def wrap_overflow(article: str, width: int,
                  punctuation: str = LINE_START_PUNCTUATION) -> list[str]:
    """Wrap greedily, but let punctuation stay on its line even past the width."""
    _require_int("width", width, 1)
    lines: list[str] = []
    for token in _split(article):
        if lines and _is_mark(token, punctuation):
            lines[-1] += " " + token
            continue
        if len(token) > width:
            raise ValueError(f"{token!r} does not fit in a line of {width} characters")
        if lines and len(lines[-1]) + 1 + len(token) <= width:
            lines[-1] += " " + token
        else:
            lines.append(token)
    return lines


def format_articles(articles: Sequence[str], width: int) -> list[str]:
    """Return the plain form, with a separator line between consecutive articles."""
    _require_int("width", width, 1)
    _require_sequence("articles", articles)
    output: list[str] = []
    for position, article in enumerate(articles):
        if position > 0:
            output.append(ARTICLE_SEPARATOR)
        output.extend(wrap_article(article, width))
    return output


def _cell(text: str, width: int) -> Cell:
    """Wrap a text to the space inside a cell of the given width."""
    _require_int("width", width, _MIN_CELL)
    return wrap_article(text, width - 2 * _PADDING), width


def _borders(row: Iterable[Cell]) -> set[int]:
    """Return the column index of every vertical border in a row."""
    positions = {0}
    at = 0
    for _, width in row:
        at += width + 1
        positions.add(at)
    return positions


def _draw_box(rows: Sequence[Sequence[Cell]]) -> list[str]:
    """Draw rows of cells that all have the same total width."""
    if not rows:
        return []
    borders = [_borders(row) for row in rows]
    total = max(borders[0]) + 1

    def rule(joints: set[int]) -> str:
        return "".join("+" if x in joints else "-" for x in range(total))

    output = [rule(borders[0])]
    for r, row in enumerate(rows):
        height = max(1, *(len(lines) for lines, _ in row))
        for k in range(height):
            parts = [
                (" " * _PADDING + (lines[k] if k < len(lines) else "")).ljust(width)
                for lines, width in row
            ]
            output.append("|" + "|".join(parts) + "|")
        below = borders[r + 1] if r + 1 < len(rows) else set()
        output.append(rule(borders[r] | below))
    return output


def render_table(articles: Sequence[str], width: int) -> list[str]:
    """Return a one-column table with `width` characters between the outer borders."""
    _require_int("width", width, _MIN_CELL)
    _require_sequence("articles", articles)
    return _draw_box([[_cell(article, width)] for article in articles])


def box_sentence(sentence: str, width: int) -> list[str]:
    """Return a three-row box that holds the sentence on a single line."""
    _require_int("width", width, _MIN_CELL)
    text = " ".join(_split(sentence))
    if len(text) > width - 2 * _PADDING:
        raise ValueError(f"the sentence needs {len(text)} characters and does not fit")
    return _draw_box([[([text], width)]])


def render_mixed_box(sentences: Sequence[str], widths: Sequence[int]) -> list[str]:
    """Stack sentences in one box, each wrapped to its own width."""
    _require_sequence("sentences", sentences)
    if len(sentences) != len(widths):
        raise ValueError("sentences and widths must have the same length")
    cells = [_cell(sentence, width) for sentence, width in zip(sentences, widths)]
    outer = max(widths, default=0)
    return _draw_box([[(lines, outer)] for lines, _ in cells])


def render_tiled_box(rows: Sequence[Sequence[tuple[str, int]]]) -> list[str]:
    """Draw one box whose rows hold (sentence, width) cells side by side."""
    _require_sequence("rows", rows)
    if any(not row for row in rows):
        raise ValueError("each row needs at least one cell")
    cells = [[_cell(text, width) for text, width in row] for row in rows]
    if len({max(_borders(row)) for row in cells}) > 1:
        raise ValueError("all rows must have the same total width")
    return _draw_box(cells)


def render_grid(rows: Sequence[Sequence[str]], widths: Sequence[int]) -> list[str]:
    """Draw a table of records with one fixed width per column."""
    _require_sequence("rows", rows)
    for row in rows:
        _require_sequence("each row", row)
        if len(row) != len(widths):
            raise ValueError("each row needs one text per column")
    return render_tiled_box([list(zip(row, widths)) for row in rows])


def render_columns(article: str, n_columns: int, width: int) -> list[str]:
    """Balance one article across n_columns columns that read from left to right."""
    _require_int("n_columns", n_columns, 1)
    lines, _ = _cell(article, width)
    height = -(-len(lines) // n_columns)
    return _draw_box([[(lines[c * height:(c + 1) * height], width) for c in range(n_columns)]])


def justify(words: Sequence[str], width: int) -> list[str]:
    """Return lines of exactly `width` characters, with spare spaces shared from the left."""
    _require_int("width", width, 1)
    _require_sequence("words", words)
    for word in words:
        if _split(word) != [word]:
            raise ValueError(f"{word!r} is not a single word")
        if len(word) > width:
            raise ValueError(f"{word!r} does not fit in a line of {width} characters")

    rows: list[list[str]] = []
    length = 0
    for word in words:
        if rows and length + 1 + len(word) <= width:
            rows[-1].append(word)
            length += 1 + len(word)
        else:
            rows.append([word])
            length = len(word)

    lines: list[str] = []
    for index, row in enumerate(rows):
        gaps = len(row) - 1
        if index == len(rows) - 1 or gaps == 0:
            lines.append(" ".join(row).ljust(width))
            continue
        spaces, extra = divmod(width - sum(map(len, row)), gaps)
        line = row[0]
        for g, word in enumerate(row[1:]):
            line += " " * (spaces + (1 if g < extra else 0)) + word
        lines.append(line)
    return lines


if __name__ == "__main__":
    print("\n".join(render_table(["Hello world", "How are you today", "Bye"], 55)))
