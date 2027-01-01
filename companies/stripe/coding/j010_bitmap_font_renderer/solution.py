"""Bitmap font rendering: reference code for j010 and its variants."""

from __future__ import annotations

from itertools import groupby
from string import ascii_lowercase
from typing import Any, Callable, Iterable, Mapping, Sequence

RAW_FACES = frozenset({"Simple Font"})  # faces whose grids are plain 0/1 rows
RLE_FACES = frozenset({"Compressed Font"})  # faces whose grids are encoded rows

Grid = Sequence[str]
Font = Mapping[str, Any]  # {"face": str, "chars": {character: grid}}

_TO_PICTURE = str.maketrans("01", ".#")
_LENGTH_CODES = "0123456789" + ascii_lowercase
_LONGEST_RUN = len(_LENGTH_CODES) - 1


def _check_grid(grid: Grid) -> Grid:
    for row in grid:
        if len(row) != len(grid[0]):
            raise ValueError("the rows of a grid have different lengths")
        if not set(row) <= {"0", "1"}:
            raise ValueError(f"a cell is neither 0 nor 1: {row!r}")
    return grid


# ----- Part 1: one character -----


def render_character(grid: Grid) -> list[str]:
    """Part 1: Return the picture of a 0/1 grid, with "." for 0 and "#" for 1.

    Raise ValueError for another cell or for rows of different lengths.
    """
    return [row.translate(_TO_PICTURE) for row in _check_grid(grid)]


# ----- Part 2: one word -----


def _load_glyphs(
    text: str, font: Font, read: Callable[[Grid], Grid]
) -> dict[str, Grid]:
    """Return the 0/1 grid of every different character of text."""
    chars = font.get("chars")
    if chars is None:
        raise ValueError("the font has no chars")
    glyphs: dict[str, Grid] = {}
    for ch in dict.fromkeys(text):
        if ch not in chars:
            raise ValueError(f"the font has no grid for {ch!r}")
        glyphs[ch] = read(chars[ch])
    return glyphs


def _width(glyph: Grid) -> int:
    return len(glyph[0]) if glyph else 0


def _join(line: str, glyphs: Mapping[str, Grid], height: int, gap: int = 0) -> list[str]:
    """Return the 0/1 rows of one line, with every glyph padded to height."""
    padded: dict[str, list[str]] = {}
    for ch in dict.fromkeys(line):
        missing = height - len(glyphs[ch])
        if missing < 0:
            raise ValueError(f"the grid for {ch!r} is taller than the first one")
        padded[ch] = [*glyphs[ch], *["0" * _width(glyphs[ch])] * missing]
    spacer = "0" * gap if len(line) > 1 else ""  # a single glyph draws no gap
    return [spacer.join(padded[ch][r] for ch in line) for r in range(height)]


def render_word(text: str, font: Font) -> list[str]:
    """Part 2: Return the picture of text on one line, with no space between glyphs.

    Empty text gives an empty list. The first glyph sets the height, and a shorter
    glyph gets empty rows at the bottom. Raise ValueError for a character that has
    no grid, for a malformed grid, or for a glyph taller than the first one.
    """
    if not text:
        return []
    glyphs = _load_glyphs(text, font, _check_grid)
    return render_character(_join(text, glyphs, len(glyphs[text[0]])))


# ----- Part 3: compressed fonts -----


def char_to_length(c: str) -> int:
    """Part 3: Return the run length that c stands for: 0 to 9, then a=10 to z=35.

    Raise ValueError for anything else.
    """
    # str.isdigit would also accept digits outside ASCII.
    if len(c) != 1 or c not in _LENGTH_CODES:
        raise ValueError(f"not a run length: {c!r}")
    return _LENGTH_CODES.index(c)


def decode_rle(encoded_rows: Iterable[str]) -> list[str]:
    """Part 3: Return the 0/1 rows that the encoded rows stand for.

    Raise ValueError for a bad length or for decoded rows of different widths.
    """
    rows: list[str] = []
    for encoded in encoded_rows:
        # The runs take turns, so the position alone gives the pixel of a run.
        # A run of length 0 adds nothing and still uses up its turn.
        rows.append("".join("01"[i % 2] * char_to_length(c) for i, c in enumerate(encoded)))
    return list(_check_grid(rows))


def render_word_rle(text: str, font: Font) -> list[str]:
    """Part 3: Return the picture of text for a font whose grids are encoded rows.

    The rules and errors are those of render_word and decode_rle.
    """
    if not text:
        return []
    glyphs = _load_glyphs(text, font, decode_rle)
    return render_character(_join(text, glyphs, len(glyphs[text[0]])))


# ----- Variant 1: a phrase on several lines -----


def _break_line(
    text: str, glyphs: Mapping[str, Grid], max_width: int, gap: int = 0
) -> list[str]:
    """Split text into lines that each hold as many characters as fit."""
    lines: list[str] = []
    start = 0  # index of the first character on the open line
    used = 0  # width of the open line, with no gap after its last glyph
    for i, ch in enumerate(text):
        width = _width(glyphs[ch])
        if width > max_width:
            raise ValueError(f"the glyph for {ch!r} is wider than a line")
        if i == start:
            used = width
        elif used + gap + width <= max_width:
            used += gap + width
        else:
            lines.append(text[start:i])
            start, used = i, width
    if start < len(text):
        lines.append(text[start:])
    return lines


def _check_layout(max_width: int, gap: int = 0) -> None:
    if max_width < 1:
        raise ValueError("max_width must be at least 1")
    if gap < 0:
        raise ValueError("gap must not be negative")


def _draw_lines(
    lines: Iterable[str], glyphs: Mapping[str, Grid], height: int, gap: int = 0
) -> list[str]:
    return [row for line in lines for row in render_character(_join(line, glyphs, height, gap))]


def render_phrase(text: str, font: Font, max_width: int = 72, gap: int = 0) -> list[str]:
    """Variants 1 and 2: Return the picture of text on lines of at most max_width columns.

    A character moves to the next line only when it does not fit on the current
    one. Neighbors on one line have gap empty columns between them. Raise ValueError
    where render_word does, for a glyph wider than max_width, for max_width below 1
    or for a negative gap.
    """
    _check_layout(max_width, gap)
    if not text:
        return []
    glyphs = _load_glyphs(text, font, _check_grid)
    lines = _break_line(text, glyphs, max_width, gap)
    return _draw_lines(lines, glyphs, len(glyphs[text[0]]), gap)


# ----- Follow-up 1: one entry point -----


def render_text(text: str, font: Font) -> list[str]:
    """Follow-up 1: Return the picture of text for a raw or a compressed font.

    An "encoding" key decides when the font has one, with the value "raw" or "rle".
    Otherwise the face decides. Raise ValueError for an unknown encoding or face.
    """
    if "encoding" in font:
        kind = font["encoding"]
    elif font.get("face") in RAW_FACES:
        kind = "raw"
    elif font.get("face") in RLE_FACES:
        kind = "rle"
    else:
        raise ValueError(f"unknown font face: {font.get('face')!r}")
    if kind == "raw":
        return render_word(text, font)
    if kind == "rle":
        return render_word_rle(text, font)
    raise ValueError(f"unknown font encoding: {kind!r}")


# ----- Variant 3: write a compressed font -----


def encode_rle(rows: Grid) -> list[str]:
    """Variant 3: Return encoded rows that decode_rle turns back into rows.

    Raise ValueError for a cell other than 0 and 1 or for rows of different lengths.
    """
    encoded: list[str] = []
    for row in _check_grid(rows):
        codes: list[str] = []
        if row.startswith("1"):
            codes.append("0")  # the first run is always off
        for _, run in groupby(row):
            length = len(list(run))
            while length > _LONGEST_RUN:
                # A run of 0 cells of the other kind returns the turn to this kind.
                codes.append(_LENGTH_CODES[_LONGEST_RUN] + "0")
                length -= _LONGEST_RUN
            codes.append(_LENGTH_CODES[length])
        encoded.append("".join(codes))
    return encoded


def compress_font(font: Font) -> dict[str, Any]:
    """Variant 3: Return the same font with encoded grids and the encoding "rle"."""
    if "chars" not in font:
        raise ValueError("the font has no chars")
    chars = {ch: encode_rle(grid) for ch, grid in font["chars"].items()}
    return {**font, "encoding": "rle", "chars": chars}


# ----- Variant 4: break between words -----


def render_phrase_by_words(text: str, font: Font, max_width: int = 72) -> list[str]:
    """Variant 4: Return the picture of text, with line breaks between words.

    Words are separated by one or more spaces, and one space is drawn between two
    words on a line. A word wider than max_width starts on a new line and is split
    between characters, and the next word may follow its last piece. Errors are as
    in render_phrase, but the space needs a grid only when text has two words.
    """
    _check_layout(max_width)
    words = [word for word in text.split(" ") if word]
    if not words:
        return []
    joined = " ".join(words)
    glyphs = _load_glyphs(joined, font, _check_grid)
    space = _width(glyphs[" "]) if len(words) > 1 else 0
    lines: list[list[str]] = []  # the words, or pieces of words, on each line
    used = 0  # width of the last line
    for word in words:
        width = sum(_width(glyphs[ch]) for ch in word)
        if lines and used + space + width <= max_width:
            lines[-1].append(word)
            used += space + width
        else:
            pieces = _break_line(word, glyphs, max_width)
            lines.extend([piece] for piece in pieces)
            used = sum(_width(glyphs[ch]) for ch in pieces[-1])
    return _draw_lines(map(" ".join, lines), glyphs, len(glyphs[joined[0]]))


# ----- Variant 5: picture back to text -----


def read_word(rows: Sequence[str], font: Font) -> str:
    """Variant 5: Return the only text whose render_word picture is rows.

    Raise ValueError if no text or more than one text has this picture, if the font
    is malformed, if its grids have different heights, or if a grid has no cells.
    """
    if not rows:
        return ""
    chars = font.get("chars") or {}
    shapes: list[tuple[str, list[str]]] = []  # each glyph as a list of its columns
    for ch, grid in chars.items():
        picture = render_character(grid)
        if len(picture) != len(rows) or not picture[0]:
            raise ValueError(f"the grid for {ch!r} has no columns or another height")
        shapes.append((ch, ["".join(column) for column in zip(*picture)]))
    if any(len(row) != len(rows[0]) for row in rows):
        raise ValueError("the rows of the picture have different lengths")
    columns = ["".join(column) for column in zip(*rows)]

    # ways[p] is the number of texts that explain the columns from p to the end.
    # It is capped at 2, because only 0, 1 and many matter.
    total = len(columns)
    ways = [0] * total + [1]
    choice = [("", total)] * total  # a character that starts at p, and where it ends
    for p in range(total - 1, -1, -1):
        for ch, shape in shapes:
            stop = p + len(shape)
            if stop <= total and ways[stop] and columns[p:stop] == shape:
                ways[p] = min(2, ways[p] + ways[stop])
                choice[p] = (ch, stop)
    if total == 0 or ways[0] != 1:
        raise ValueError("several texts match" if ways[0] > 1 else "no text matches")
    # A single reading means that every stored choice on this path is the only one.
    out: list[str] = []
    p = 0
    while p < total:
        ch, p = choice[p]
        out.append(ch)
    return "".join(out)
