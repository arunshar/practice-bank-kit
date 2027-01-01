"""BitFont: render text with raw and run-length encoded bitmap fonts.

A font is a dict such as {"face": "Simple Font", "chars": {"H": ["10001", ...]}}.
Every public function validates its input and raises ValueError when the input is
malformed.
"""

from __future__ import annotations

from itertools import groupby
from typing import Any, Iterable, Mapping, Sequence

RAW_FACES = frozenset({"Simple Font"})
RLE_FACES = frozenset({"Compressed Font"})
MAX_RUN = 35

Font = Mapping[str, Any]
Glyph = list[str]


# ----- Validation -----


def _validate(grid: Sequence[str]) -> Glyph:
    """Return the grid as a list after checking its cells and its shape."""
    rows = list(grid)
    for row in rows:
        if len(row) != len(rows[0]):
            raise ValueError("grid rows must all have the same length")
        if set(row) - {"0", "1"}:
            raise ValueError("grid cells must be '0' or '1'")
    return rows


def _chars(font: Font) -> Mapping[str, Sequence[str]]:
    if "chars" not in font:
        raise ValueError("font has no 'chars'")
    return font["chars"]


def _glyph_width(glyph: Glyph) -> int:
    return len(glyph[0]) if glyph else 0


# ----- Rendering -----


def render_character(grid: Sequence[str]) -> list[str]:
    """Return the picture of a grid, '.' for an off pixel and '#' for an on pixel."""
    return ["".join("#" if cell == "1" else "." for cell in row) for row in _validate(grid)]


def _glyphs_for(text: str, font: Font, compressed: bool = False) -> dict[str, Glyph]:
    """Look up and validate the glyph of every distinct character in text."""
    chars = _chars(font)
    glyphs: dict[str, Glyph] = {}
    for ch in set(text):
        if ch not in chars:
            raise ValueError(f"no glyph for character {ch!r}")
        glyphs[ch] = decode_rle(chars[ch]) if compressed else _validate(chars[ch])
    return glyphs


def _normalize(glyphs: dict[str, Glyph], height: int) -> dict[str, Glyph]:
    """Pad every glyph at the bottom so that all of them have the same height."""
    result: dict[str, Glyph] = {}
    for ch, glyph in glyphs.items():
        if len(glyph) > height:
            raise ValueError(f"glyph {ch!r} is taller than the first glyph")
        blank = "0" * _glyph_width(glyph)
        result[ch] = glyph + [blank] * (height - len(glyph))
    return result


def _draw(line: str, glyphs: dict[str, Glyph], height: int, gap: int = 0) -> list[str]:
    """Draw one non-empty line with normalized glyphs."""
    if len(line) == 1:
        return render_character(glyphs[line])
    spacer = "0" * gap
    return render_character([spacer.join(glyphs[ch][r] for ch in line) for r in range(height)])


def render_word(text: str, font: Font) -> list[str]:
    """Return the picture of text with the glyphs flush side by side."""
    if not text:
        return []
    glyphs = _glyphs_for(text, font)
    height = len(glyphs[text[0]])
    return _draw(text, _normalize(glyphs, height), height)


# ----- Run-length encoded fonts -----


def char_to_length(c: str) -> int:
    """Return the run length for a code: '0'-'9' are 0-9 and 'a'-'z' are 10-35."""
    if len(c) == 1 and "0" <= c <= "9":
        return ord(c) - ord("0")
    if len(c) == 1 and "a" <= c <= "z":
        return ord(c) - ord("a") + 10
    raise ValueError(f"invalid run length {c!r}")


def decode_rle(encoded_rows: Iterable[str]) -> list[str]:
    """Return the rows of pixels for run-length encoded rows, each starting with off."""
    rows: list[str] = []
    for encoded in encoded_rows:
        pixel = "0"
        runs: list[str] = []
        for c in encoded:
            length = char_to_length(c)
            if length == 0:
                continue  # an empty run draws nothing
            runs.append(pixel * length)
            pixel = "1" if pixel == "0" else "0"
        rows.append("".join(runs))
    return _validate(rows)


def render_word_rle(text: str, font: Font) -> list[str]:
    """Return the picture of text for a run-length encoded font."""
    if not text:
        return []
    glyphs = _glyphs_for(text, font, compressed=True)
    height = len(glyphs[text[0]])
    return _draw(text, _normalize(glyphs, height), height)


def encode_rle(rows: Sequence[str]) -> list[str]:
    """Return the run-length encoded form of rows of pixels."""
    codes = "0123456789abcdefghijklmnopqrstuvwxyz"
    result: list[str] = []
    for row in _validate(rows):
        encoded = "0" if row[:1] == "1" else ""
        for _, run in groupby(row):
            full, rest = divmod(sum(1 for _ in run) - 1, MAX_RUN)
            # A long run is written as full runs with empty runs between them.
            encoded += (codes[MAX_RUN] + "0") * full + codes[rest + 1]
        result.append(encoded)
    return result


def compress_font(font: Font) -> dict[str, Any]:
    """Return a copy of a raw font with run-length encoded glyphs."""
    chars = {ch: encode_rle(grid) for ch, grid in _chars(font).items()}
    return {**font, "encoding": "rle", "chars": chars}


def render_text(text: str, font: Font) -> list[str]:
    """Render text with the renderer that fits the font's encoding or face."""
    if "encoding" in font:
        compressed = {"raw": False, "rle": True}.get(font["encoding"])
    else:
        face = font.get("face")
        compressed = False if face in RAW_FACES else True if face in RLE_FACES else None
    if compressed is None:
        raise ValueError("unsupported font")
    return render_word_rle(text, font) if compressed else render_word(text, font)


# ----- Phrases -----


def _break_chars(text: str, glyphs: dict[str, Glyph], max_width: int, gap: int = 0) -> list[str]:
    """Greedily split text into the longest pieces that fit in max_width."""
    lines: list[str] = []
    current = ""
    used = 0
    for ch in text:
        width = _glyph_width(glyphs[ch])
        if width > max_width:
            raise ValueError(f"glyph {ch!r} is wider than max_width")
        if current and used + gap + width >= max_width:
            lines.append(current)
            current, used = "", 0
        used += width if not current else gap + width
        current += ch
    if current:
        lines.append(current)
    return lines


def render_phrase(text: str, font: Font, max_width: int = 72, gap: int = 0) -> list[str]:
    """Return the picture of text, wrapped between characters at max_width columns."""
    if max_width < 1:
        raise ValueError("max_width must be at least 1")
    if gap < 0:
        raise ValueError("gap must not be negative")
    if not text:
        return []
    glyphs = _glyphs_for(text, font)
    height = len(glyphs[text[0]])
    glyphs = _normalize(glyphs, height)
    picture: list[str] = []
    for line in _break_chars(text, glyphs, max_width, gap):
        picture.extend(_draw(line, glyphs, height, gap))
    return picture


def render_phrase_by_words(text: str, font: Font, max_width: int = 72) -> list[str]:
    """Return the picture of text, wrapped between words where possible.

    One space is drawn between two words on a line. A word that is wider than
    max_width starts on a new line and is split between characters.
    """
    if max_width < 1:
        raise ValueError("max_width must be at least 1")
    words = text.split()
    if not words:
        return []
    glyphs = _glyphs_for(" ".join(words), font)
    height = len(glyphs[words[0][0]])
    glyphs = _normalize(glyphs, height)
    space = _glyph_width(glyphs[" "]) if len(words) > 1 else 0

    def measure(piece: str) -> int:
        return sum(_glyph_width(glyphs[ch]) for ch in piece)

    lines: list[str] = []
    used = 0
    for word in words:
        width = measure(word)
        if lines and used + space + width <= max_width:
            lines[-1] += " " + word
            used += space + width
        else:
            pieces = [word] if width <= max_width else _break_chars(word, glyphs, max_width)
            lines.extend(pieces)
            used = measure(pieces[-1])
    return [row for line in lines for row in _draw(line, glyphs, height)]


# ----- Reading a picture -----


def read_word(rows: Sequence[str], font: Font) -> str:
    """Return the only text whose render_word picture is rows.

    Raise ValueError when no text, or more than one text, has this picture.
    """
    if not rows:
        return ""
    total = len(rows[0])
    if total == 0 or any(len(row) != total for row in rows):
        raise ValueError("picture rows must share one length of at least 1")
    glyphs: list[tuple[str, list[str]]] = []
    for ch, grid in _chars(font).items():
        picture = render_character(grid)
        if len(picture) != len(rows) or not picture[0]:
            raise ValueError(f"glyph {ch!r} does not match the height of the picture")
        glyphs.append((ch, picture))

    # ways[p] counts the texts that explain columns p onward, capped at 2.
    ways = [0] * total + [1]
    step: list[tuple[str, int]] = [("", total)] * total
    for p in range(total - 1, -1, -1):
        for ch, picture in glyphs:
            stop = p + len(picture[0])
            if stop > total or ways[stop] == 0:
                continue
            if all(row.startswith(shape, p) for row, shape in zip(rows, picture)):
                ways[p] = min(2, ways[p] + ways[stop])
                step[p] = (ch, stop)
    if ways[0] != 1:
        raise ValueError("no single text matches the picture")
    text: list[str] = []
    p = 0
    while p < total:
        ch, p = step[p]
        text.append(ch)
    return "".join(text)
