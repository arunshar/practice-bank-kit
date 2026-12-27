"""Bitmap font rendering: reference code for j010 and its variants."""

from __future__ import annotations

from typing import Iterator, Mapping, Sequence

INK = "#"  # a filled cell
BLANK = "."  # an empty cell
MAX_CELLS = 1_000_000  # largest bitmap, in cells, that decompress may return

Font = Mapping[str, Sequence[str]]  # character -> glyph rows, top row first


# ----- Shared checks -----


def _bitmap_width(rows: Sequence[str]) -> int:
    """Check the cells and the shape of rows, and return their common width."""
    width = len(rows[0]) if rows else 0
    for row in rows:
        if len(row) != width:
            raise ValueError("the rows have different lengths")
        if any(cell != INK and cell != BLANK for cell in row):
            raise ValueError("a cell is neither ink nor blank")
    return width


def _font_height(font: Font) -> int:
    """Check every glyph, and return the height that they share."""
    if not font:
        raise ValueError("the font has no glyphs")
    height = len(next(iter(font.values())))
    for ch, glyph in font.items():
        if len(ch) != 1:
            raise ValueError(f"{ch!r} is not a single character")
        if len(glyph) != height or height == 0:
            raise ValueError("glyphs need one shared height of at least 1")
        if _bitmap_width(glyph) == 0:
            raise ValueError(f"the glyph for {ch!r} has no columns")
    return height


def _check_gap(name: str, value: int) -> None:
    if value < 0:
        raise ValueError(f"{name} must not be negative")


def _glyph(font: Font, ch: str) -> Sequence[str]:
    if ch not in font:
        raise ValueError(f"the font has no glyph for {ch!r}")
    return font[ch]


# ----- Part 1: one line -----


def _draw_line(font: Font, line: str, height: int, gap: int) -> list[str]:
    """Draw one line with a font that is already checked."""
    glyphs = [_glyph(font, ch) for ch in line]
    # A row of output takes the same row from every glyph, left to right.
    spacer = BLANK * gap if len(line) > 1 else ""  # a single glyph draws no gap
    return [spacer.join(glyph[r] for glyph in glyphs) for r in range(height)]


def render(font: Font, text: str, gap: int = 1) -> list[str]:
    """Part 1: Return the bitmap rows that show text on one line, top row first.

    Neighboring glyphs have gap blank columns between them. Empty text gives one
    empty string per glyph row. Raise ValueError if the font is malformed, if gap
    is negative, or if a character of text has no glyph.
    """
    height = _font_height(font)
    _check_gap("gap", gap)
    return _draw_line(font, text, height, gap)


# ----- Part 2: wrapped lines -----


def _break_line(font: Font, text: str, max_width: int, gap: int) -> list[str]:
    """Split text into lines that each hold as many characters as fit."""
    lines: list[str] = []
    start = 0  # index of the first character on the open line
    used = 0  # pixel width of the open line, with no gap after its last glyph
    for i, ch in enumerate(text):
        width = len(_glyph(font, ch)[0])
        if width > max_width:
            raise ValueError(f"the glyph for {ch!r} is wider than a line")
        if i == start:
            used = width  # the first glyph of the text needs no gap
        elif used + gap + width <= max_width:
            used += gap + width
        else:
            lines.append(text[start:i])
            start, used = i, width
    if start < len(text):
        lines.append(text[start:])
    return lines


def _stack_lines(
    font: Font, lines: Sequence[str], height: int, max_width: int, gap: int, line_gap: int
) -> list[str]:
    """Draw the lines one under another, padded on the right to max_width."""
    rows: list[str] = []
    for number, line in enumerate(lines):
        if number > 0:
            rows.extend([BLANK * max_width] * line_gap)
        rows.extend(row.ljust(max_width, BLANK) for row in _draw_line(font, line, height, gap))
    return rows


def _check_layout(max_width: int, gap: int, line_gap: int) -> None:
    if max_width < 1:
        raise ValueError("max_width must be at least 1")
    _check_gap("gap", gap)
    _check_gap("line_gap", line_gap)


def render_wrapped(
    font: Font, text: str, max_width: int, gap: int = 1, line_gap: int = 1
) -> list[str]:
    """Part 2: Return the bitmap rows of text on lines of at most max_width columns.

    A character moves to the next line only when it does not fit on the current
    one. Every row is padded with blanks to max_width, and line_gap blank rows
    separate two lines. Empty text gives an empty list. Raise ValueError if the
    font is malformed, if max_width is below 1, if a gap is negative, if a
    character has no glyph, or if one of its glyphs is wider than max_width.
    """
    height = _font_height(font)
    _check_layout(max_width, gap, line_gap)
    lines = _break_line(font, text, max_width, gap)
    return _stack_lines(font, lines, height, max_width, gap, line_gap)


# ----- Variant 1: bitmap back to text, one glyph width -----


def decode(font: Font, rows: Sequence[str], gap: int = 1) -> str:
    """Variant 1: Return the text whose one-line bitmap is rows, for a font of one width.

    Raise ValueError if the font is malformed or has several glyph widths, if gap
    is negative, or if rows is not the drawing of exactly one text.
    """
    height = _font_height(font)
    _check_gap("gap", gap)
    widths = {len(glyph[0]) for glyph in font.values()}
    if len(widths) != 1:
        raise ValueError("the glyphs have different widths")
    glyph_width = widths.pop()
    if len(rows) != height:
        raise ValueError("the bitmap and the font have different heights")
    total = _bitmap_width(rows)

    # Turn the font around, so that a shape leads to its characters.
    by_shape: dict[tuple[str, ...], list[str]] = {}
    for ch, glyph in font.items():
        by_shape.setdefault(tuple(glyph), []).append(ch)

    step = glyph_width + gap
    # n glyphs take n * step - gap columns, so total + gap is a multiple of step.
    if total and (total + gap) % step:
        raise ValueError("the bitmap ends inside a glyph or a gap")
    out: list[str] = []
    for left in range(0, total, step):
        right = left + glyph_width
        if any(INK in row[right:right + gap] for row in rows):
            raise ValueError(f"there is ink in the gap at column {right}")
        matches = by_shape.get(tuple(row[left:right] for row in rows), [])
        if len(matches) != 1:
            problem = "several glyphs match" if matches else "no glyph matches"
            raise ValueError(f"{problem} at column {left}")
        out.append(matches[0])
    return "".join(out)


# ----- Variant 2: a shorter form of a bitmap -----


def _runs(row: str) -> Iterator[str]:
    """Yield each run of equal cells as its length and its cell."""
    start = 0
    for i in range(1, len(row) + 1):
        if i == len(row) or row[i] != row[start]:
            yield f"{i - start}{row[start]}"
            start = i


def compress(rows: Sequence[str]) -> str:
    """Variant 2: Return the compressed form of a bitmap, as question.md defines it.

    An empty list gives an empty string. Raise ValueError if the rows have
    different lengths or hold a cell that is neither INK nor BLANK.
    """
    _bitmap_width(rows)
    return "".join("".join(_runs(row)) + "/" for row in rows)


def decompress(data: str) -> list[str]:
    """Variant 2: Return the bitmap rows whose compressed form is data.

    Raise ValueError if data is malformed, if its rows have different lengths, or
    if the bitmap would have more than MAX_CELLS cells.
    """
    rows: list[str] = []
    parts: list[str] = []  # finished runs of the open row
    count: int | None = None  # None means that no digit of this run has arrived
    cells = 0
    row_open = False
    for i, ch in enumerate(data):
        # str.isdigit would also accept digits outside ASCII.
        if "0" <= ch <= "9":
            count = (count or 0) * 10 + int(ch)
            # Stopping here also keeps count small when it has many digits.
            if cells + count > MAX_CELLS:
                raise ValueError("the bitmap is too large")
            row_open = True
        elif ch == INK or ch == BLANK:
            if not count:
                raise ValueError(f"expected a positive count before index {i}")
            parts.append(ch * count)
            cells += count
            count = None
        elif ch == "/":
            if count is not None:
                raise ValueError(f"the count before index {i} has no cell")
            rows.append("".join(parts))
            parts = []
            row_open = False
        else:
            raise ValueError(f"unexpected character {ch!r} at index {i}")
    if row_open:
        raise ValueError("the last row has no end mark")
    _bitmap_width(rows)
    return rows


# ----- Variant 3: text to compressed bitmap and back -----


def encode_message(font: Font, text: str, gap: int = 1, replacement: str | None = None) -> str:
    """Variant 3: Return the compressed form of the one-line drawing of text.

    When replacement is given, it is drawn for every character that has no glyph.
    Raise ValueError where render does, and also if replacement has no glyph.
    """
    if replacement is not None:
        _glyph(font, replacement)
        text = "".join(ch if ch in font else replacement for ch in text)
    return compress(render(font, text, gap))


def decode_message(font: Font, data: str, gap: int = 1) -> str:
    """Variant 3: Return the text whose compressed one-line drawing is data.

    Raise ValueError where decompress or decode does.
    """
    return decode(font, decompress(data), gap)


# ----- Variant 4: wrap between words -----


def _line_width(font: Font, line: str, gap: int) -> int:
    return sum(len(_glyph(font, ch)[0]) for ch in line) + gap * (len(line) - 1)


def render_word_wrapped(
    font: Font, text: str, max_width: int, gap: int = 1, line_gap: int = 1
) -> list[str]:
    """Variant 4: Return the bitmap rows of text, with line breaks between words.

    Words are separated by one or more spaces, and one space is drawn between two
    words on a line. A word that is wider than max_width starts on a new line and
    is split as in render_wrapped, and the next word may follow its last piece.
    Padding, line_gap and errors are as in render_wrapped. A missing glyph for the
    space is an error only when text has at least two words.
    """
    height = _font_height(font)
    _check_layout(max_width, gap, line_gap)
    words = [word for word in text.split(" ") if word]
    space = len(_glyph(font, " ")[0]) if len(words) > 1 else 0
    lines: list[list[str]] = []  # the words, or pieces of words, on each line
    used = 0  # pixel width of the last line
    for word in words:
        width = _line_width(font, word, gap)
        if lines and used + gap + space + gap + width <= max_width:
            lines[-1].append(word)
            used += gap + space + gap + width
        else:
            pieces = _break_line(font, word, max_width, gap)
            lines.extend([piece] for piece in pieces)
            used = _line_width(font, pieces[-1], gap)
    joined = [" ".join(line) for line in lines]
    return _stack_lines(font, joined, height, max_width, gap, line_gap)


# ----- Variant 5: bitmap back to text, mixed glyph widths -----


def decode_mixed(font: Font, rows: Sequence[str], gap: int = 1) -> str:
    """Variant 5: Return the text whose one-line bitmap is rows, for glyphs of any widths.

    Raise ValueError if the font is malformed, if gap is negative, if no text has
    this drawing, or if more than one text has it.
    """
    height = _font_height(font)
    _check_gap("gap", gap)
    if len(rows) != height:
        raise ValueError("the bitmap and the font have different heights")
    total = _bitmap_width(rows)
    if total == 0:
        return ""
    columns = ["".join(column) for column in zip(*rows)]
    glyphs = [(ch, ["".join(column) for column in zip(*glyph)]) for ch, glyph in font.items()]
    blank = BLANK * height

    # ways[p] is the number of texts that explain columns p to the end when a
    # glyph starts at p. It is capped at 2, because only 0, 1 and many matter.
    # A glyph that ends at the right edge has no gap after it and leads to index end.
    end = total + 1
    ways = [0] * (end + 1)
    ways[end] = 1
    choice = [""] * total  # a character that starts some reading at p
    jump = [0] * total  # where the next glyph starts after that character
    for p in range(total - 1, -1, -1):
        for ch, shape in glyphs:
            stop = p + len(shape)
            after = end if stop == total else stop + gap
            if stop != total and after >= total:  # no room for the gap and a next glyph
                continue
            if ways[after] == 0 or columns[p:stop] != shape:
                continue
            if any(column != blank for column in columns[stop:after]):
                continue
            ways[p] = min(2, ways[p] + ways[after])
            choice[p], jump[p] = ch, after
    if ways[0] != 1:
        raise ValueError("several texts match" if ways[0] else "no text matches")
    # A single reading means that every stored choice on this path is the only one.
    out: list[str] = []
    p = 0
    while p != end:
        out.append(choice[p])
        p = jump[p]
    return "".join(out)
