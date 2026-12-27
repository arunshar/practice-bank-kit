"""BitFont: render text with a bitmap font, wrap it, compress it and decode it.

A font maps each character to its glyph, a list of equal-length rows made of
'#' (ink) and '.' (blank). Every public function validates its input and raises
ValueError when the input is malformed.
"""

from __future__ import annotations

from itertools import groupby
from typing import Mapping, Sequence

INK = "#"
BLANK = "."
MAX_CELLS = 1_000_000  # largest bitmap that decompress will build

Font = Mapping[str, Sequence[str]]


# ----- Validation -----


def _check_rows(rows: Sequence[str]) -> int:
    """Validate a bitmap and return its width."""
    if not rows:
        return 0
    width = len(rows[0])
    for row in rows:
        if len(row) != width:
            raise ValueError("bitmap rows must all have the same length")
        if set(row) - {INK, BLANK}:
            raise ValueError("bitmap cells must be '#' or '.'")
    return width


def _check_font(font: Font) -> int:
    """Validate every glyph and return the shared glyph height."""
    if not font:
        raise ValueError("font is empty")
    height = len(next(iter(font.values())))
    if height == 0:
        raise ValueError("glyphs must have at least one row")
    for ch, glyph in font.items():
        if len(ch) != 1:
            raise ValueError(f"font key {ch!r} is not a single character")
        if len(glyph) != height:
            raise ValueError(f"glyph {ch!r} has a different height")
        if _check_rows(glyph) == 0:
            raise ValueError(f"glyph {ch!r} has no columns")
    return height


def _check_layout(max_width: int, gap: int, line_gap: int) -> None:
    if max_width < 1:
        raise ValueError("max_width must be at least 1")
    if gap < 0 or line_gap < 0:
        raise ValueError("gap and line_gap must not be negative")


def _glyph(font: Font, ch: str) -> Sequence[str]:
    try:
        return font[ch]
    except KeyError:
        raise ValueError(f"no glyph for character {ch!r}") from None


# ----- Rendering -----


def _draw(font: Font, line: str, height: int, gap: int) -> list[str]:
    """Draw one line of text with a validated font."""
    glyphs = [_glyph(font, ch) for ch in line]
    if len(glyphs) == 1:
        return list(glyphs[0])
    spacer = BLANK * gap if glyphs else ""
    return [spacer.join(glyph[r] for glyph in glyphs) for r in range(height)]


def render(font: Font, text: str, gap: int = 1) -> list[str]:
    """Return the bitmap of text on a single line, top row first."""
    height = _check_font(font)
    if gap < 0:
        raise ValueError("gap must not be negative")
    return _draw(font, text, height, gap)


def _text_width(font: Font, text: str, gap: int) -> int:
    """Return the width in columns of a non-empty text on one line."""
    return sum(len(_glyph(font, ch)[0]) for ch in text) + gap * (len(text) - 1)


def _break_chars(font: Font, text: str, max_width: int, gap: int) -> list[str]:
    """Greedily split text into the longest pieces that fit in max_width."""
    lines: list[str] = []
    current: list[str] = []
    used = 0
    for ch in text:
        width = len(_glyph(font, ch)[0])
        if width > max_width:
            raise ValueError(f"glyph {ch!r} is wider than max_width")
        needed = used + gap + width if current else width
        if needed <= max_width:
            current.append(ch)
            used = needed
        else:
            lines.append("".join(current))
            current = [ch]
            used = width
    if current:
        lines.append("".join(current))
    return lines


def _stack(
    font: Font, lines: Sequence[str], height: int, max_width: int, gap: int, line_gap: int
) -> list[str]:
    """Draw lines below each other, padded to max_width."""
    rows: list[str] = []
    for line in lines:
        if rows:
            rows.extend([BLANK * max_width] * line_gap)
        rows.extend(row.ljust(max_width, BLANK) for row in _draw(font, line, height, gap))
    return rows


def render_wrapped(
    font: Font, text: str, max_width: int, gap: int = 1, line_gap: int = 1
) -> list[str]:
    """Return the bitmap of text, wrapped between characters at max_width columns."""
    height = _check_font(font)
    _check_layout(max_width, gap, line_gap)
    lines = _break_chars(font, text, max_width, gap)
    return _stack(font, lines, height, max_width, gap, line_gap)


def render_word_wrapped(
    font: Font, text: str, max_width: int, gap: int = 1, line_gap: int = 1
) -> list[str]:
    """Return the bitmap of text, wrapped between words where possible.

    One space is drawn between two words on a line. A word that is wider than
    max_width starts on a new line and is split between characters.
    """
    height = _check_font(font)
    _check_layout(max_width, gap, line_gap)
    words = text.split()
    # A space is a glyph of its own, so it has a gap on both sides.
    separator = len(_glyph(font, " ")[0]) + 2 * gap if len(words) > 1 else 0
    lines: list[list[str]] = []
    used = 0
    for word in words:
        width = _text_width(font, word, gap)
        if lines and used + separator + width <= max_width:
            lines[-1].append(word)
            used += separator + width
        else:
            pieces = _break_chars(font, word, max_width, gap)
            lines.extend([piece] for piece in pieces)
            used = _text_width(font, pieces[-1], gap)
    return _stack(font, [" ".join(line) for line in lines], height, max_width, gap, line_gap)


# ----- Decoding -----


def decode(font: Font, rows: Sequence[str], gap: int = 1) -> str:
    """Return the text drawn in rows, for a font whose glyphs share one width."""
    height = _check_font(font)
    if gap < 0:
        raise ValueError("gap must not be negative")
    glyph_widths = {len(glyph[0]) for glyph in font.values()}
    if len(glyph_widths) > 1:
        raise ValueError("decode needs a font with a single glyph width")
    glyph_width = glyph_widths.pop()
    if len(rows) != height:
        raise ValueError("bitmap height does not match the font")
    total = _check_rows(rows)
    if total == 0:
        return ""

    step = glyph_width + gap
    if (total + gap) % step != 0:
        raise ValueError("bitmap width does not match a whole number of glyphs")

    # Reverse lookup: glyph shape -> character.
    char_for = {tuple(glyph): ch for ch, glyph in font.items()}
    text: list[str] = []
    for left in range(0, total, step):
        right = left + glyph_width
        shape = tuple(row[left:right] for row in rows)
        if shape not in char_for:
            raise ValueError(f"unknown glyph at column {left}")
        if any(INK in row[right:right + gap] for row in rows):
            raise ValueError(f"unexpected ink in the gap at column {right}")
        text.append(char_for[shape])
    return "".join(text)


def decode_mixed(font: Font, rows: Sequence[str], gap: int = 1) -> str:
    """Return the only text drawn in rows, for glyphs of any widths.

    Raise ValueError when no text, or more than one text, has this drawing.
    """
    height = _check_font(font)
    if gap < 0:
        raise ValueError("gap must not be negative")
    if len(rows) != height:
        raise ValueError("bitmap height does not match the font")
    total = _check_rows(rows)

    columns = ["".join(column) for column in zip(*rows)]
    glyphs = [(ch, ["".join(column) for column in zip(*glyph)]) for ch, glyph in font.items()]
    blank = BLANK * height

    # ways[p] counts the texts that explain columns p onward, capped at 2.
    ways = [0] * total + [1]
    step: list[tuple[str, int]] = [("", total)] * total
    for p in range(total - 1, -1, -1):
        for ch, shape in glyphs:
            stop = p + len(shape)
            if columns[p:stop] != shape:
                continue
            after = min(stop + gap, total)
            if ways[after] == 0 or any(column != blank for column in columns[stop:after]):
                continue
            ways[p] = min(2, ways[p] + ways[after])
            step[p] = (ch, after)

    if ways[0] == 0:
        raise ValueError("no text matches the bitmap")
    if ways[0] > 1:
        raise ValueError("more than one text matches the bitmap")
    text: list[str] = []
    p = 0
    while p < total:
        ch, p = step[p]
        text.append(ch)
    return "".join(text)


# ----- Run-length compression -----


def compress(rows: Sequence[str]) -> str:
    """Return the run-length form of a bitmap, with '/' after every row."""
    _check_rows(rows)
    return "".join(
        "".join(f"{sum(1 for _ in run)}{cell}" for cell, run in groupby(row)) + "/"
        for row in rows
    )


def decompress(data: str) -> list[str]:
    """Return the bitmap whose run-length form is data."""
    rows: list[str] = []
    runs: list[str] = []
    count: int | None = None
    cells = 0
    for ch in data:
        if ch in "0123456789":
            count = (count or 0) * 10 + int(ch)
            if cells + count > MAX_CELLS:
                raise ValueError("bitmap is too large")
        elif ch in (INK, BLANK):
            if not count:
                raise ValueError("every cell needs a positive count")
            runs.append(ch * count)
            cells += count
            count = None
        elif ch == "/":
            if count is not None:
                raise ValueError("a count is missing its cell")
            rows.append("".join(runs))
            runs = []
        else:
            raise ValueError(f"unexpected character {ch!r}")
    if runs or count is not None:
        raise ValueError("the last row is not terminated by '/'")
    _check_rows(rows)
    return rows


# ----- Messages -----


def encode_message(font: Font, text: str, gap: int = 1, replacement: str | None = None) -> str:
    """Return the compressed drawing of text.

    When replacement is given, it stands in for every character without a glyph.
    """
    if replacement is not None:
        _glyph(font, replacement)
        text = "".join(ch if ch in font else replacement for ch in text)
    return compress(render(font, text, gap))


def decode_message(font: Font, data: str, gap: int = 1) -> str:
    """Return the text whose compressed drawing is data."""
    return decode(font, decompress(data), gap)
