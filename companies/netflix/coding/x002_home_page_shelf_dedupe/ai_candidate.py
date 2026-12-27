"""Home page shelf deduplication.

Covers the page-wide rule, the viewport rule, per-device and per-shelf widths,
shelf insertion, and a session that loads shelves while the user scrolls.
"""

from __future__ import annotations

from collections.abc import Callable, Hashable, Iterable, Mapping, Sequence
from threading import Lock
from typing import TypeVar

T = TypeVar("T", bound=Hashable)

MAX_SHELVES = 2000
DIGITS = frozenset("0123456789")


def _require_positive_int(value: int, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError(f"{name} must be an integer of at least 1, got {value!r}")


def _require_position(position: int, count: int) -> None:
    if isinstance(position, bool) or not isinstance(position, int):
        raise ValueError(f"position must be an integer, got {position!r}")
    if position < 0 or position > count:
        raise ValueError(f"position must be in 0..{count}, got {position}")


def dedupe_everywhere(shelves: Iterable[Iterable[T]]) -> list[list[T]]:
    """Keep only the first copy of each title on the whole page."""
    seen: set[T] = set()
    result: list[list[T]] = []
    for shelf in shelves:
        kept: list[T] = []
        for title in shelf:
            if title not in seen:
                seen.add(title)
                kept.append(title)
        result.append(kept)
    return result


def dedupe_text(text: str) -> str:
    """Parse the text format, apply the page-wide rule and format the answer."""
    lines = [line.removesuffix("\r") for line in text.split("\n")]
    header = lines[0].strip(" ")
    if not header or not set(header) <= DIGITS:
        raise ValueError("the first line must be the number of shelves")
    if len(header) > 9 or not 1 <= int(header) <= MAX_SHELVES:
        raise ValueError(f"the number of shelves must be in 1..{MAX_SHELVES}")
    count = int(header)

    body, extra = lines[1 : count + 1], lines[count + 1 :]
    if any(line.strip(" ") for line in extra):
        raise ValueError("the text has more shelves than the first line says")
    body.extend([""] * (count - len(body)))

    shelves: list[list[str]] = []
    for line in body:
        if not all(" " <= char <= "~" for char in line):
            raise ValueError("shelf names must use visible ASCII characters")
        shelves.append([name for name in line.split(" ") if name])
    return "\n".join(" ".join(shelf) for shelf in dedupe_everywhere(shelves))


def _build_shelf(shelf: Iterable[T], width: int, on_screen: set[T]) -> list[T]:
    """Build one output shelf and record its visible titles in on_screen."""
    kept: list[T] = []
    off_screen: set[T] = set()
    for title in shelf:
        if len(kept) < width:
            if title in on_screen:
                continue
            on_screen.add(title)
        else:
            if title in off_screen:
                continue
            off_screen.add(title)
        kept.append(title)
    return kept


def dedupe(titles: Iterable[Iterable[T]], x: int) -> list[list[T]]:
    """Apply the viewport rule when every shelf shows x titles."""
    _require_positive_int(x, "x")
    on_screen: set[T] = set()
    return [_build_shelf(shelf, x, on_screen) for shelf in titles]


def dedupe_by_shelf_width(
    titles: Sequence[Iterable[T]], widths: Sequence[int]
) -> list[list[T]]:
    """Apply the viewport rule when shelf i shows widths[i] titles."""
    if len(titles) != len(widths):
        raise ValueError("titles and widths must have the same length")
    for width in widths:
        _require_positive_int(width, "width")
    on_screen: set[T] = set()
    return [
        _build_shelf(shelf, width, on_screen) for shelf, width in zip(titles, widths)
    ]


def dedupe_by_device(
    titles: Sequence[Sequence[T]], widths: Mapping[str, int]
) -> dict[str, list[list[T]]]:
    """Return the viewport answer for every device."""
    return {device: dedupe(titles, width) for device, width in widths.items()}


class _Shelf:
    """An output shelf, its index on the page and its titles in order."""

    __slots__ = ("index", "titles")

    def __init__(self, index: int) -> None:
        self.index = index
        self.titles: dict[Hashable, None] = {}


class UniquePage:
    """A page under the page-wide rule that accepts new shelves anywhere."""

    def __init__(self, shelves: Iterable[Iterable[Hashable]] = ()) -> None:
        self._shelves: list[_Shelf] = []
        self._owner: dict[Hashable, _Shelf] = {}
        for shelf in shelves:
            self.insert(len(self._shelves), shelf)

    def insert(self, position: int, shelf: Iterable[Hashable]) -> None:
        """Insert a shelf at this index and move titles to their earliest shelf."""
        _require_position(position, len(self._shelves))
        distinct = list(dict.fromkeys(shelf))
        for moved in self._shelves[position + 1 :]:
            moved.index += 1
        new_shelf = _Shelf(position)
        self._shelves.insert(position, new_shelf)
        for title in distinct:
            owner = self._owner.get(title)
            if owner is not None:
                if owner.index < position:
                    continue
                del owner.titles[title]
            new_shelf.titles[title] = None
            self._owner[title] = new_shelf

    def shelves(self) -> list[list[Hashable]]:
        """Return the current shelves as new lists."""
        return [list(shelf.titles) for shelf in self._shelves]


class ViewportPage:
    """A page under the viewport rule that accepts new shelves anywhere."""

    def __init__(self, shelves: Iterable[Iterable[Hashable]], x: int) -> None:
        _require_positive_int(x, "x")
        self._x = x
        self._source = [list(shelf) for shelf in shelves]
        self._result = dedupe(self._source, x)

    def insert(self, position: int, shelf: Iterable[Hashable]) -> None:
        """Insert a shelf at this index and rebuild the shelves from there down."""
        _require_position(position, len(self._source))
        source = [*self._source[:position], list(shelf), *self._source[position:]]
        above = self._result[:position]
        on_screen = {title for kept in above for title in kept[: self._x]}
        below = [_build_shelf(raw, self._x, on_screen) for raw in source[position:]]
        self._source = source
        self._result = above + below

    def shelves(self) -> list[list[Hashable]]:
        """Return the current shelves as new lists."""
        return [list(kept) for kept in self._result]


class ScrollSession:
    """One visit in which no title is served twice. Safe to call from threads."""

    def __init__(self, identity: Callable[[Hashable], Hashable] | None = None) -> None:
        self._identity = identity if identity is not None else (lambda item: item)
        self._served: set[Hashable] = set()
        self._answers: dict[Hashable, list] = {}
        self._lock = Lock()

    def load(self, page_key: Hashable, candidates: Iterable[T], size: int) -> list[T]:
        """Return up to size unserved candidates, or the stored answer on a retry."""
        _require_positive_int(size, "size")
        if page_key in self._answers:
            return list(self._answers[page_key])
        with self._lock:
            chosen: dict[Hashable, T] = {}
            for item in candidates:
                key = self._identity(item)
                if key in self._served or key in chosen:
                    continue
                chosen[key] = item
                if len(chosen) == size:
                    break
            self._served.update(chosen)
            self._answers[page_key] = list(chosen.values())
            return list(self._answers[page_key])
