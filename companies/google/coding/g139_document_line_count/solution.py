"""g139: count the lines of a wrapped document, with rendering and other variants."""

from __future__ import annotations

from collections.abc import Sequence


def _check(text: object, width: object) -> None:
    if not isinstance(text, str):
        raise ValueError("text must be a string")
    # bool is a subclass of int, so True would otherwise pass as a width of 1.
    if isinstance(width, bool) or not isinstance(width, int) or width < 1:
        raise ValueError(f"width must be an integer of at least 1, got {width!r}")


class LineCounter:
    """Counts the lines of a document that arrives in pieces."""

    def __init__(self, width: int, break_long_words: bool = False) -> None:
        """Start with an empty document.

        With break_long_words, a word longer than the width is cut. Raise
        ValueError for a width that is not an integer of at least 1.
        """
        _check("", width)
        self._width = width
        self._break_long_words = break_long_words
        self._lines = 1  # lines so far, with the current one
        self._used = 0  # characters on the current line, without trailing space
        self._word = 0  # characters of the word that is still being read

    def feed(self, text: str) -> None:
        """Add text at the end of the document. A piece may end inside a word.

        Raise ValueError when text is not a string. Without break_long_words,
        also raise it for a word that is longer than the width. The counter must
        not be used after an error.
        """
        _check(text, self._width)
        for char in text:
            if not char.isspace():
                self._word += 1
                if self._word > self._width and not self._break_long_words:
                    raise ValueError(f"a word is longer than the width {self._width}")
                continue
            self._lines, self._used = self._after_word()
            self._word = 0
            if char == "\n":
                self._lines += 1
                self._used = 0

    def total(self) -> int:
        """Return the number of lines of the text so far."""
        return self._after_word()[0]

    def _after_word(self) -> tuple[int, int]:
        """Return the line count and the used width once the open word is placed."""
        if self._word == 0:
            return self._lines, self._used
        if self._used and self._used + 1 + self._word <= self._width:
            return self._lines, self._used + 1 + self._word
        # The word starts a line of its own. That is the current line if it is empty.
        lines = self._lines + (1 if self._used else 0)
        # A long word fills some lines completely and leaves 1 to width characters.
        full, rest = divmod(self._word - 1, self._width)
        return lines + full, rest + 1


def count_lines(text: str, width: int, break_long_words: bool = False) -> int:
    """Return the number of lines that the text needs at this width.

    A newline character starts a new line, and other whitespace only separates
    words. With break_long_words, a word longer than the width starts on a new
    line and is cut. Otherwise such a word raises ValueError. Also raise it when
    text is not a string or width is not an integer of at least 1.
    """
    _check(text, width)
    counter = LineCounter(width, break_long_words)
    counter.feed(text)
    return counter.total()


def render_lines(text: str, width: int, break_long_words: bool = False) -> list[str]:
    """Return the lines themselves, without trailing spaces.

    The rules and the errors are those of count_lines. An empty line is "".
    """
    _check(text, width)
    lines: list[str] = []
    for paragraph in text.split("\n"):
        line: list[str] = []
        used = 0
        for word in paragraph.split():
            if len(word) > width and not break_long_words:
                raise ValueError(f"the word {word!r} is longer than the width {width}")
            for start in range(0, len(word), width):
                piece = word[start:start + width]
                if line and used + 1 + len(piece) > width:
                    lines.append(" ".join(line))
                    line, used = [], 0
                used += len(piece) + (1 if line else 0)
                line.append(piece)
        lines.append(" ".join(line))  # an empty paragraph gives an empty line
    return lines


def least_ragged_lines(text: str, width: int) -> list[str]:
    """Return lines whose unused space is spread as evenly as possible.

    The penalty is the sum of the squares of the unused characters over all
    lines, except the last line of each paragraph. Newline characters separate
    paragraphs. Among layouts with the same penalty, each line from the top takes
    as many words as possible. The errors are those of count_lines.
    """
    _check(text, width)
    lines: list[str] = []
    for paragraph in text.split("\n"):
        words = paragraph.split()
        for word in words:
            if len(word) > width:
                raise ValueError(f"the word {word!r} is longer than the width {width}")
        start = 0
        ends = _best_ends(words, width)
        while start < len(words):
            lines.append(" ".join(words[start:ends[start]]))
            start = ends[start]
        if not words:
            lines.append("")
    return lines


def _best_ends(words: Sequence[str], width: int) -> list[int]:
    """Return, for each word, where a line that starts there should end."""
    n = len(words)
    best = [0] * (n + 1)  # best[i] is the smallest penalty for words[i:]
    ends = [n] * n
    for i in range(n - 1, -1, -1):
        used = -1  # the first word needs no space before it
        least: int | None = None
        for j in range(i + 1, n + 1):
            used += 1 + len(words[j - 1])
            if used > width:
                break
            penalty = 0 if j == n else (width - used) ** 2 + best[j]
            if least is None or penalty <= least:  # a tie goes to the longer line
                least, ends[i] = penalty, j
        assert least is not None  # one word fits, because the caller checked it
        best[i] = least
    return ends
