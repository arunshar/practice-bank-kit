"""Iterators that can save their position and continue from it later."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Callable, Optional, Sequence


def _checked_index(value: Any, upper: int) -> int:
    """Return value when it is an integer in 0..upper, else raise ValueError."""
    # bool is a subclass of int, and a negative index would silently read from
    # the end of a list, so both are rejected here.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"index must be an integer, got {value!r}")
    if not 0 <= value <= upper:
        raise ValueError(f"index {value} is outside 0..{upper}")
    return value


class ResumableIterator(ABC):
    """The interface that every iterator in this module follows."""

    def __iter__(self) -> "ResumableIterator":
        """Return this iterator at its current position."""
        return self

    @abstractmethod
    def __next__(self) -> Any:
        """Return the next item, or raise StopIteration when none is left."""

    @abstractmethod
    def get_state(self) -> Any:
        """Return the current position as JSON values, without moving."""

    @abstractmethod
    def set_state(self, state: Any) -> None:
        """Move to a position that get_state returned.

        Raise ValueError, and keep the old position, when the state does not
        fit the data.
        """


class ListIterator(ResumableIterator):
    """Return the items of a list from left to right."""

    def __init__(self, items: Sequence[Any]) -> None:
        self._items = items
        self._index = 0  # index of the next item to return

    def __next__(self) -> Any:
        if self._index >= len(self._items):
            raise StopIteration
        item = self._items[self._index]
        self._index += 1
        return item

    def get_state(self) -> Any:
        return self._index

    def set_state(self, state: Any) -> None:
        # The value len(items) is legal, because it means "finished".
        self._index = _checked_index(state, len(self._items))


class _PartWalker:
    """Join several resumable iterators, and open each one when needed.

    The state is [part, inner]. The value inner is the state of the open part,
    or None when that part has not been opened yet.
    """

    def __init__(
        self, count: int, open_part: Callable[[int], ResumableIterator]
    ) -> None:
        self._count = count
        self._open_part = open_part
        self._part = 0
        self._inner: Optional[ResumableIterator] = None

    def advance(self) -> Any:
        # A loop is needed because several parts in a row can be empty.
        while self._part < self._count:
            if self._inner is None:
                self._inner = self._open_part(self._part)
            try:
                return next(self._inner)
            except StopIteration:
                self._part += 1
                self._inner = None
        raise StopIteration

    def get_state(self) -> list[Any]:
        inner = None if self._inner is None else self._inner.get_state()
        return [self._part, inner]

    def set_state(self, state: Any) -> None:
        if not isinstance(state, (list, tuple)) or len(state) != 2:
            raise ValueError(f"state must be a pair, got {state!r}")
        part = _checked_index(state[0], self._count)
        inner: Optional[ResumableIterator] = None
        if state[1] is not None:
            if part == self._count:
                raise ValueError("a finished state cannot hold an inner state")
            inner = self._open_part(part)
            inner.set_state(state[1])
        # Every check has passed, so the position changes only now.
        self._part = part
        self._inner = inner


class MatrixIterator(ResumableIterator):
    """Return the items of a list of rows, one row after another."""

    def __init__(self, matrix: Sequence[Sequence[Any]]) -> None:
        self._walker = _PartWalker(
            len(matrix), lambda row: ListIterator(matrix[row])
        )

    def __next__(self) -> Any:
        return self._walker.advance()

    def get_state(self) -> Any:
        return self._walker.get_state()

    def set_state(self, state: Any) -> None:
        self._walker.set_state(state)


class CubeIterator(ResumableIterator):
    """Return the items of a list of matrices, one matrix after another."""

    def __init__(self, cube: Sequence[Sequence[Sequence[Any]]]) -> None:
        self._walker = _PartWalker(
            len(cube), lambda layer: MatrixIterator(cube[layer])
        )

    def __next__(self) -> Any:
        return self._walker.advance()

    def get_state(self) -> Any:
        return self._walker.get_state()

    def set_state(self, state: Any) -> None:
        self._walker.set_state(state)


class PartsIterator(ResumableIterator):
    """Return the items of part 0, then of part 1, up to part num_parts - 1.

    open_part(i) returns a new ResumableIterator over part i. Raise ValueError
    when num_parts is not a non-negative integer.
    """

    def __init__(
        self, num_parts: int, open_part: Callable[[int], ResumableIterator]
    ) -> None:
        if isinstance(num_parts, bool) or not isinstance(num_parts, int):
            raise ValueError("num_parts must be an integer")
        if num_parts < 0:
            raise ValueError("num_parts must not be negative")
        self._walker = _PartWalker(num_parts, open_part)

    def __next__(self) -> Any:
        return self._walker.advance()

    def get_state(self) -> Any:
        return self._walker.get_state()

    def set_state(self, state: Any) -> None:
        self._walker.set_state(state)


class NestedIterator(ResumableIterator):
    """Return the values of a nested list from left to right.

    Only objects of type list count as nesting. Everything else is a value.
    """

    def __init__(self, data: list[Any]) -> None:
        # _path[d] is the current index in _lists[d], and _lists[0] is data.
        # An explicit stack avoids Python's recursion limit on deep input.
        self._lists: list[list[Any]] = [data]
        self._path: list[int] = [0]

    def __next__(self) -> Any:
        while True:
            current, index = self._lists[-1], self._path[-1]
            if index < len(current):
                item = current[index]
                if isinstance(item, list):
                    self._lists.append(item)
                    self._path.append(0)
                    continue
                self._path[-1] += 1
                return item
            if len(self._path) == 1:
                raise StopIteration  # the outer list itself is finished
            # Leave the finished inner list and step past it in its parent.
            self._lists.pop()
            self._path.pop()
            self._path[-1] += 1

    def get_state(self) -> Any:
        return list(self._path)  # a copy, so later moves cannot change it

    def set_state(self, state: Any) -> None:
        if not isinstance(state, (list, tuple)) or not state:
            raise ValueError(f"state must be a non-empty list, got {state!r}")
        lists = [self._lists[0]]
        for raw_index in state[:-1]:
            # Every index before the last one must point at an inner list.
            index = _checked_index(raw_index, len(lists[-1]) - 1)
            child = lists[-1][index]
            if not isinstance(child, list):
                raise ValueError("state enters a value that is not a list")
            lists.append(child)
        _checked_index(state[-1], len(lists[-1]))
        self._lists = lists
        self._path = list(state)
