"""x002: Remove repeated titles across home page shelves."""

from __future__ import annotations

from collections.abc import Callable, Hashable, Iterable, Mapping, Sequence
from threading import Lock
from typing import TypeVar

T = TypeVar("T", bound=Hashable)

MAX_TEXT_SHELVES = 2000


def _check_width(width: int) -> None:
    # bool is a subclass of int, so True would pass as a width of 1.
    if isinstance(width, bool) or not isinstance(width, int) or width < 1:
        raise ValueError(f"a width must be an integer of at least 1, got {width!r}")


def _check_position(position: int, shelf_count: int) -> None:
    # list.insert accepts negative and oversized positions without a word.
    if isinstance(position, bool) or not isinstance(position, int):
        raise ValueError(f"the position must be an integer, got {position!r}")
    if not 0 <= position <= shelf_count:
        raise ValueError(f"position {position} is outside 0..{shelf_count}")


# ---------------------------------------------------------------------------
# Part 1: a title appears once on the whole page
# ---------------------------------------------------------------------------


def dedupe_everywhere(shelves: Iterable[Iterable[T]]) -> list[list[T]]:
    """Return the shelves with every repeated title removed.

    Only the first copy on the page stays, reading shelf by shelf and left to
    right. The result has one list per input shelf, and the input is unchanged.
    """
    seen: set[T] = set()
    result: list[list[T]] = []
    for shelf in shelves:
        kept: list[T] = []
        for title in shelf:
            # A kept title enters `seen` at once, so this one check also
            # catches a repeat inside the same shelf.
            if title not in seen:
                seen.add(title)
                kept.append(title)
        result.append(kept)
    return result


def dedupe_text(text: str) -> str:
    """Solve part 1 on the text format and return exactly R lines.

    The lines are joined by newlines, with no extra newline after the last one.
    Raise ValueError when the text breaks the format in question.md.
    """
    # str.splitlines would also split on rare control characters, so use "\n".
    lines = [line.removesuffix("\r") for line in text.split("\n")]
    header = lines[0].strip(" ")
    # str.isdigit accepts non-ASCII digits, so compare with the ten digits.
    if not header or any(char not in "0123456789" for char in header):
        raise ValueError("line 1 must be a whole number")
    if len(header) > 9 or not 1 <= int(header) <= MAX_TEXT_SHELVES:
        raise ValueError(f"the shelf count must be in 1..{MAX_TEXT_SHELVES}")
    count = int(header)

    body = lines[1:]
    if any(line.strip(" ") for line in body[count:]):
        raise ValueError("there are more shelves than line 1 announces")
    body = body[:count]
    # Editors often trim blank lines at the end, so treat them as empty shelves.
    body += [""] * (count - len(body))

    shelves: list[list[str]] = []
    for line in body:
        if any(not " " <= char <= "~" for char in line):
            raise ValueError("names must be visible ASCII characters")
        shelves.append([name for name in line.split(" ") if name])
    return "\n".join(" ".join(shelf) for shelf in dedupe_everywhere(shelves))


# ---------------------------------------------------------------------------
# Part 2: only the visible part of each shelf is unique across the page
# ---------------------------------------------------------------------------


def _fill_shelf(shelf: Iterable[T], width: int, shown: set[T]) -> list[T]:
    """Build one output shelf and add its visible titles to `shown`."""
    kept: list[T] = []
    in_shelf: set[T] = set()
    for title in shelf:
        visible = len(kept) < width
        # While the visible part is open, `in_shelf` is a subset of `shown`,
        # so one lookup is enough in either phase.
        if title in (shown if visible else in_shelf):
            continue
        kept.append(title)
        in_shelf.add(title)
        if visible:
            shown.add(title)
    return kept


def dedupe(titles: Iterable[Iterable[T]], x: int) -> list[list[T]]:
    """Return the shelves after the visible-part rules of part 2.

    x is the number of titles that each shelf shows before any scrolling.
    Raise ValueError when x is not an integer of at least 1.
    """
    _check_width(x)
    shown: set[T] = set()
    return [_fill_shelf(shelf, x, shown) for shelf in titles]


# ---------------------------------------------------------------------------
# Follow-up: screens and shelves of different widths
# ---------------------------------------------------------------------------


def dedupe_by_shelf_width(
    titles: Sequence[Iterable[T]], widths: Sequence[int]
) -> list[list[T]]:
    """Apply part 2 when shelf i shows widths[i] titles.

    Raise ValueError when the two lengths differ or when a width is invalid.
    """
    if len(titles) != len(widths):
        raise ValueError("there must be exactly one width per shelf")
    for width in widths:
        _check_width(width)
    shown: set[T] = set()
    return [_fill_shelf(shelf, width, shown) for shelf, width in zip(titles, widths)]


def dedupe_by_device(
    titles: Sequence[Sequence[T]], widths: Mapping[str, int]
) -> dict[str, list[list[T]]]:
    """Return the part 2 answer for each device name in widths."""
    return {device: dedupe(titles, width) for device, width in widths.items()}


# ---------------------------------------------------------------------------
# Follow-up: insert a shelf at any position
# ---------------------------------------------------------------------------


class _Row:
    """One output shelf of UniquePage and its current place on the page."""

    __slots__ = ("place", "kept")

    def __init__(self, place: int) -> None:
        self.place = place
        # A dict keeps insertion order and deletes a key in O(1) expected time.
        self.kept: dict = {}


class UniquePage:
    """A page that follows part 1 and accepts new shelves at any position."""

    def __init__(self, shelves: Iterable[Iterable[Hashable]] = ()) -> None:
        """Start with these shelves, from top to bottom."""
        self._rows: list[_Row] = []
        self._owner: dict[Hashable, _Row] = {}
        for shelf in shelves:
            self.insert(len(self._rows), shelf)

    def insert(self, position: int, shelf: Iterable[Hashable]) -> None:
        """Insert a shelf so that it gets index position on the page.

        Position 0 is the top, and the current shelf count is the bottom.
        Raise ValueError for any other position, and leave the page unchanged.
        """
        _check_position(position, len(self._rows))
        titles = list(dict.fromkeys(shelf))
        row = _Row(position)
        for later in self._rows[position:]:
            later.place += 1
        self._rows.insert(position, row)
        for title in titles:
            owner = self._owner.get(title)
            if owner is not None:
                if owner.place < position:
                    continue  # An earlier shelf already has this title.
                del owner.kept[title]
            row.kept[title] = None
            self._owner[title] = row

    def shelves(self) -> list[list[Hashable]]:
        """Return the current answer of part 1 as new lists."""
        return [list(row.kept) for row in self._rows]


class ViewportPage:
    """A page that follows part 2 and accepts new shelves at any position."""

    def __init__(self, shelves: Iterable[Iterable[Hashable]], x: int) -> None:
        """Start with these shelves, where each one shows x titles."""
        _check_width(x)
        self._x = x
        self._raw = [list(shelf) for shelf in shelves]
        self._answer = dedupe(self._raw, x)

    def insert(self, position: int, shelf: Iterable[Hashable]) -> None:
        """Insert a shelf so that it gets index position on the page.

        Position 0 is the top, and the current shelf count is the bottom.
        Raise ValueError for any other position, and leave the page unchanged.
        """
        _check_position(position, len(self._raw))
        new_raw = self._raw[:position] + [list(shelf)] + self._raw[position:]
        # Shelves above the new one cannot change. Those below may all change.
        prefix = self._answer[:position]
        shown = {title for kept in prefix for title in kept[: self._x]}
        suffix = [_fill_shelf(raw, self._x, shown) for raw in new_raw[position:]]
        # Commit at the end, so a title that cannot be hashed leaves no trace.
        self._raw, self._answer = new_raw, prefix + suffix

    def shelves(self) -> list[list[Hashable]]:
        """Return the current answer of part 2 as new lists."""
        return [list(kept) for kept in self._answer]


# ---------------------------------------------------------------------------
# Variant: shelves that load while the user scrolls
# ---------------------------------------------------------------------------


class ScrollSession:
    """One user's visit, in which no title may be served twice."""

    def __init__(self, identity: Callable[[Hashable], Hashable] | None = None) -> None:
        """identity(item) names what counts as the same title.

        Without it, two items are the same title when they are equal.
        """
        self._identity = identity if identity is not None else (lambda item: item)
        self._served: set[Hashable] = set()
        self._answers: dict[Hashable, list] = {}
        self._lock = Lock()

    def load(self, page_key: Hashable, candidates: Iterable[T], size: int) -> list[T]:
        """Return up to size candidates that this session has not served yet.

        The candidates keep their order. A repeated page_key returns the first
        answer for that key again and serves nothing new. Calls may come from
        several threads. Raise ValueError when size is not an integer of at
        least 1.
        """
        _check_width(size)
        with self._lock:
            if page_key not in self._answers:
                chosen: dict[Hashable, T] = {}
                for item in candidates:
                    name = self._identity(item)
                    if name not in self._served and name not in chosen:
                        chosen[name] = item
                        if len(chosen) == size:
                            break
                # Commit at the end, so a failing source leaves no trace.
                self._served.update(chosen)
                self._answers[page_key] = list(chosen.values())
            return list(self._answers[page_key])
