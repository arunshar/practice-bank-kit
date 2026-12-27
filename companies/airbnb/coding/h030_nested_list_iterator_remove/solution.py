"""h030: iterators over nested lists of integers that can delete from the caller's data."""

from __future__ import annotations

from typing import Any, Iterator, List, Optional, Tuple


def _is_integer(value: Any) -> bool:
    """bool is a subclass of int, so it has to be ruled out by name."""
    return isinstance(value, int) and not isinstance(value, bool)


class NestedListIterator:
    """Visit the integers of a list of rows in order.

    Raise ValueError when data is not a list of lists of integers.
    """

    def __init__(self, data: List[List[int]]) -> None:
        if not isinstance(data, list):
            raise ValueError("data must be a list")
        for row in data:
            if not isinstance(row, list):
                raise ValueError("every row must be a list")
            if not all(_is_integer(value) for value in row):
                raise ValueError("every element must be an integer")
        self._data = data  # the caller's own object, never a copy
        # Cursor: the place where the search for the next integer starts.
        self._row = 0
        self._col = 0
        # Position of the last returned integer, or None when remove() is illegal.
        self._last: Optional[Tuple[int, int]] = None

    def hasNext(self) -> bool:
        """Return True when another integer is waiting, and False otherwise."""
        # Moving over finished rows is safe: it consumes nothing and leaves _last alone.
        while self._row < len(self._data):
            if self._col < len(self._data[self._row]):
                return True
            self._row += 1
            self._col = 0
        return False

    def next(self) -> int:
        """Return the next integer. Raise StopIteration when none is left."""
        if not self.hasNext():
            raise StopIteration("no integer is left")
        value = self._data[self._row][self._col]
        self._last = (self._row, self._col)
        self._col += 1
        return value

    def remove(self) -> None:
        """Delete the integer that next() returned last from the caller's data.

        Raise RuntimeError when there is no such integer or it is already removed.
        """
        if self._last is None:
            raise RuntimeError("remove() needs a new successful next() first")
        row, col = self._last
        del self._data[row][col]
        self._last = None
        # The rest of this row moved one place left, so the cursor follows it.
        # If hasNext() already moved the cursor to a later row, nothing changes there.
        if self._row == row:
            self._col -= 1

    def __iter__(self) -> Iterator[int]:
        """Support for loops."""
        return self

    def __next__(self) -> int:
        """Support for loops, which end on StopIteration."""
        return self.next()


class _Frame:
    """One open list and the index of the element to look at next."""

    __slots__ = ("items", "index")

    def __init__(self, items: List[Any]) -> None:
        self.items = items
        self.index = 0


def _check_deep(data: Any) -> None:
    """Raise ValueError for a wrong type or for a list that contains itself."""
    if not isinstance(data, list):
        raise ValueError("data must be a list")
    open_ids = {id(data)}  # lists on the current path
    done_ids = set()  # lists that are fully checked
    path = [_Frame(data)]
    while path:
        frame = path[-1]
        if frame.index == len(frame.items):
            path.pop()
            open_ids.remove(id(frame.items))
            done_ids.add(id(frame.items))
            continue
        item = frame.items[frame.index]
        frame.index += 1
        if isinstance(item, list):
            if id(item) in open_ids:
                raise ValueError("a list must not contain itself")
            if id(item) not in done_ids:
                open_ids.add(id(item))
                path.append(_Frame(item))
        elif not _is_integer(item):
            raise ValueError("every element must be an integer or a list")


class DeepNestedIterator:
    """Visit the integers of a list that is nested to any depth, in order.

    Raise ValueError when an element is neither an integer nor a list, or when a
    list contains itself.
    """

    def __init__(self, data: List[Any]) -> None:
        _check_deep(data)
        # The open lists from the outermost one to the current one.
        self._path = [_Frame(data)]
        self._last: Optional[Tuple[_Frame, int]] = None

    def hasNext(self) -> bool:
        """Return True when another integer is waiting, and False otherwise."""
        while self._path:
            frame = self._path[-1]
            if frame.index == len(frame.items):
                self._path.pop()
                continue
            item = frame.items[frame.index]
            if not isinstance(item, list):
                return True
            frame.index += 1  # the parent resumes after this child
            self._path.append(_Frame(item))
        return False

    def next(self) -> int:
        """Return the next integer. Raise StopIteration when none is left."""
        if not self.hasNext():
            raise StopIteration("no integer is left")
        frame = self._path[-1]
        value = frame.items[frame.index]
        self._last = (frame, frame.index)
        frame.index += 1
        return value

    def remove(self) -> None:
        """Delete the integer that next() returned last from the caller's data.

        Raise RuntimeError when there is no such integer or it is already removed.
        """
        if self._last is None:
            raise RuntimeError("remove() needs a new successful next() first")
        frame, index = self._last
        del frame.items[index]
        self._last = None
        # This frame's index is always past the deleted place, even when hasNext()
        # has opened a child since then. A closed frame is never read again.
        frame.index -= 1

    def __iter__(self) -> Iterator[int]:
        """Support for loops."""
        return self

    def __next__(self) -> int:
        """Support for loops, which end on StopIteration."""
        return self.next()
