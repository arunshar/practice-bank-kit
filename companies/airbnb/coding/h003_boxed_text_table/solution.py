"""h003: wrap articles to a width and print them as a bordered table.

Base problem: wrap_article, format_articles, render_table.
First step without the lone-word rule: wrap_words.
Variants: wrap_overflow, box_sentence, render_mixed_box, render_tiled_box,
render_grid, render_columns, justify.
"""
from __future__ import annotations

from collections.abc import Sequence

LINE_START_PUNCTUATION = ".,;:!?"
"""Characters that may not begin a wrapped line."""

ARTICLE_SEPARATOR = "----"
"""The line printed between two consecutive articles in the plain version."""

# A table cell keeps one space between each border and the text.
_MARGIN = 1


# ---------------------------------------------------------------- validation

def _check_int(name: str, value: int, least: int) -> None:
    # bool is a subclass of int, so True would otherwise pass as 1.
    if isinstance(value, bool) or not isinstance(value, int) or value < least:
        raise ValueError(f"{name} must be an integer of at least {least}, got {value!r}")


def _check_list(name: str, value: Sequence) -> None:
    # A plain string is a sequence of characters, which is almost surely a caller mistake.
    if isinstance(value, str):
        raise ValueError(f"{name} must be a list, not one string")


def _tokens(article: str) -> list[str]:
    if not isinstance(article, str):
        raise ValueError(f"each text must be a string, got {article!r}")
    return article.split()


# ---------------------------------------------------------------- wrapping

def _units(article: str, width: int, punctuation: str) -> list[str]:
    """Join each word with the punctuation tokens after it. No line may break inside a unit."""
    groups: list[list[str]] = []
    for token in _tokens(article):
        if groups and token[0] in punctuation:
            groups[-1].append(token)
        else:
            groups.append([token])
    units = [" ".join(group) for group in groups]
    for unit in units:
        if len(unit) > width:
            raise ValueError(f"{unit!r} needs {len(unit)} characters, but a line holds {width}")
    return units


def wrap_words(article: str, width: int,
               punctuation: str = LINE_START_PUNCTUATION) -> list[str]:
    """Return the lines when each line, from the top, takes as many words as the rules allow.

    The lone-word preference is ignored here.
    """
    _check_int("width", width, 1)
    lines: list[str] = []
    line: list[str] = []
    used = 0  # length of " ".join(line)
    for unit in _units(article, width, punctuation):
        if line and used + 1 + len(unit) > width:
            lines.append(" ".join(line))
            line, used = [], 0
        used += len(unit) + (1 if line else 0)
        line.append(unit)
    if line:  # the last line is flushed after the loop
        lines.append(" ".join(line))
    return lines


def wrap_article(article: str, width: int,
                 punctuation: str = LINE_START_PUNCTUATION) -> list[str]:
    """Return the wrapped lines of one article under all of the base rules."""
    _check_int("width", width, 1)
    units = _units(article, width, punctuation)
    n = len(units)
    # best[i] = (lone-word lines, lines) for the best wrap of units[i:].
    best = [(0, 0)] * (n + 1)
    next_start = [n] * (n + 1)
    for i in range(n - 1, -1, -1):
        used = -1  # length of units[i:j] joined by spaces; the first unit has no space
        choice: tuple[int, int] | None = None
        for j in range(i + 1, n + 1):
            used += 1 + len(units[j - 1])
            if used > width:
                break
            lone, count = best[j]
            cost = (lone + (j == i + 1), count + 1)
            # "<=" keeps the longest first line among equal costs.
            if choice is None or cost <= choice:
                choice, next_start[i] = cost, j
        assert choice is not None  # one unit fits, because _units checked it
        best[i] = choice

    lines: list[str] = []
    start = 0
    while start < n:
        lines.append(" ".join(units[start:next_start[start]]))
        start = next_start[start]
    return lines


def wrap_overflow(article: str, width: int,
                  punctuation: str = LINE_START_PUNCTUATION) -> list[str]:
    """Return the lines when punctuation stays on the current line even past the width."""
    _check_int("width", width, 1)
    lines: list[str] = []
    line: list[str] = []
    used = 0
    for token in _tokens(article):
        if line and token[0] in punctuation:
            used += 1 + len(token)  # no width test: this token may stick out
            line.append(token)
            continue
        if len(token) > width:
            raise ValueError(f"{token!r} is longer than the width {width}")
        if line and used + 1 + len(token) > width:
            lines.append(" ".join(line))
            line, used = [], 0
        used += len(token) + (1 if line else 0)
        line.append(token)
    if line:
        lines.append(" ".join(line))
    return lines


# ---------------------------------------------------------------- base output

def format_articles(articles: Sequence[str], width: int) -> list[str]:
    """Return the plain output: every article's lines, with a separator between articles."""
    _check_int("width", width, 1)
    _check_list("articles", articles)
    output: list[str] = []
    for index, article in enumerate(articles):
        if index:
            output.append(ARTICLE_SEPARATOR)
        output.extend(wrap_article(article, width))
    return output


def _wrap_cell(text: str, width: int) -> list[str]:
    _check_int("width", width, 2 * _MARGIN + 1)
    return wrap_article(text, width - 2 * _MARGIN)


def _draw(rows: Sequence[Sequence[tuple[list[str], int]]]) -> list[str]:
    """Draw rows of (lines, cell width). All rows must have the same total width."""
    if not rows:
        return []

    def border_positions(row: Sequence[tuple[list[str], int]]) -> set[int]:
        marks, at = {0}, 0
        for _, width in row:
            at += width + 1
            marks.add(at)
        return marks

    marks = [border_positions(row) for row in rows]
    size = max(marks[0]) + 1

    def rule(corners: set[int]) -> str:
        return "".join("+" if i in corners else "-" for i in range(size))

    output = [rule(marks[0])]
    for r, row in enumerate(rows):
        height = max(1, max(len(lines) for lines, _ in row))
        for k in range(height):
            cells = []
            for lines, width in row:
                text = lines[k] if k < len(lines) else ""
                cells.append((" " * _MARGIN + text).ljust(width))
            output.append("|" + "|".join(cells) + "|")
        # A rule carries a "+" wherever a border above it or below it touches it.
        output.append(rule(marks[r] | (marks[r + 1] if r + 1 < len(rows) else set())))
    return output


def render_table(articles: Sequence[str], width: int) -> list[str]:
    """Return the table rows, with `width` characters between the two outer borders."""
    _check_int("width", width, 2 * _MARGIN + 1)
    _check_list("articles", articles)
    return _draw([[(_wrap_cell(article, width), width)] for article in articles])


# ---------------------------------------------------------------- variants

def box_sentence(sentence: str, width: int) -> list[str]:
    """Return three rows: the sentence on one line inside a box."""
    _check_int("width", width, 2 * _MARGIN + 1)
    text = " ".join(_tokens(sentence))
    if len(text) > width - 2 * _MARGIN:
        raise ValueError("the sentence does not fit on one line of the box")
    return _draw([[([text], width)]])


def render_mixed_box(sentences: Sequence[str], widths: Sequence[int]) -> list[str]:
    """Return one box of stacked blocks, where block i wraps to widths[i]."""
    _check_list("sentences", sentences)
    if len(sentences) != len(widths):
        raise ValueError("each sentence needs exactly one width")
    blocks = [_wrap_cell(text, width) for text, width in zip(sentences, widths)]
    outer = max(widths, default=0)
    return _draw([[(lines, outer)] for lines in blocks])


def render_tiled_box(rows: Sequence[Sequence[tuple[str, int]]]) -> list[str]:
    """Return one box whose rows hold side-by-side (sentence, width) cells."""
    _check_list("rows", rows)
    drawn = []
    for row in rows:
        if not row:
            raise ValueError("each row needs at least one cell")
        drawn.append([(_wrap_cell(text, width), width) for text, width in row])
    totals = {sum(width for _, width in row) + len(row) - 1 for row in drawn}
    if len(totals) > 1:
        raise ValueError(f"the rows have different total widths: {sorted(totals)}")
    return _draw(drawn)


def render_grid(rows: Sequence[Sequence[str]], widths: Sequence[int]) -> list[str]:
    """Return a table of records, where column c has widths[c] characters between borders."""
    _check_list("rows", rows)
    for row in rows:
        _check_list("each row", row)
        if len(row) != len(widths):
            raise ValueError("each row needs exactly one text per column")
    return render_tiled_box([list(zip(row, widths)) for row in rows])


def render_columns(article: str, n_columns: int, width: int) -> list[str]:
    """Return one box with the article flowing down n_columns columns, left to right."""
    _check_int("n_columns", n_columns, 1)
    lines = _wrap_cell(article, width)
    each, extra = divmod(len(lines), n_columns)
    row, start = [], 0
    for c in range(n_columns):
        end = start + each + (c < extra)  # the first `extra` columns take one more line
        row.append((lines[start:end], width))
        start = end
    return _draw([row])


def justify(words: Sequence[str], width: int) -> list[str]:
    """Return lines of exactly `width` characters that are flush on both sides.

    The last line and any line with one word are left-justified.
    """
    _check_int("width", width, 1)
    _check_list("words", words)
    for word in words:
        if _tokens(word) != [word]:
            raise ValueError(f"a word must be non-empty and hold no whitespace, got {word!r}")
        if len(word) > width:
            raise ValueError(f"{word!r} is longer than the width {width}")

    lines: list[str] = []
    start = 0
    while start < len(words):
        end, letters = start, 0
        # With words[start:end] on the line, one more word needs end - start gaps.
        while end < len(words) and letters + len(words[end]) + (end - start) <= width:
            letters += len(words[end])
            end += 1
        line, gaps = words[start:end], end - start - 1
        if end == len(words) or gaps == 0:
            lines.append(" ".join(line).ljust(width))
        else:
            each, extra = divmod(width - letters, gaps)
            # The first `extra` gaps get one more space than the others.
            lines.append("".join(word + " " * (each + (k < extra))
                                 for k, word in enumerate(line[:-1])) + line[-1])
        start = end
    return lines


if __name__ == "__main__":
    print("\n".join(render_table(["Hello world", "How are you today", "Bye"], 55)))
