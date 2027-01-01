"""Iterators that can save their position and continue from it later."""

from __future__ import annotations

import asyncio
import os
from abc import ABC, abstractmethod
from typing import Any, BinaryIO, Callable, Optional, Sequence, Union

State = dict[str, Any]


def _checked_index(value: Any, upper: int) -> int:
    """Return value when it is an integer in 0..upper, else raise ValueError."""
    # bool is a subclass of int, and a negative index would silently read from
    # the end of a list, so both are rejected here.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"index must be an integer, got {value!r}")
    if not 0 <= value <= upper:
        raise ValueError(f"index {value} is outside 0..{upper}")
    return value


def _checked_state(state: Any, names: Sequence[str]) -> State:
    """Return state when it is a dictionary with exactly these keys."""
    if not isinstance(state, dict) or set(state) != set(names):
        raise ValueError(f"state must be a dictionary with the keys {list(names)}")
    return state


# ---------------------------------------------------------------- part 1

class ResumableIterator(ABC):
    """The interface that every synchronous iterator in this module follows."""

    def __iter__(self) -> "ResumableIterator":
        """Return this iterator at its current position."""
        return self

    @abstractmethod
    def __next__(self) -> Any:
        """Return the next item, or raise StopIteration when none is left."""

    @abstractmethod
    def get_state(self) -> State:
        """Return the current position as a dictionary of JSON values, without moving."""

    @abstractmethod
    def set_state(self, state: State) -> None:
        """Move to a position that get_state returned.

        Raise ValueError, and keep the old position, when the state does not
        fit the data.
        """


# ---------------------------------------------------------------- part 2

class ResumableListIterator(ResumableIterator):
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

    def get_state(self) -> State:
        return {"index": self._index, "total_items": len(self._items)}

    def set_state(self, state: State) -> None:
        state = _checked_state(state, ("index", "total_items"))
        total = state["total_items"]
        if _checked_index(total, len(self._items)) != len(self._items):
            raise ValueError("the state was saved for a list of another size")
        # The value len(items) is legal, because it means "finished".
        self._index = _checked_index(state["index"], len(self._items))


# ---------------------------------------------------------------- parts 3 and 4

class _Levels:
    """A position in lists that are nested to a fixed depth, one index per level."""

    def __init__(self, items: Sequence[Any], names: tuple[str, ...]) -> None:
        self._items = items
        self._names = names  # the state key of each level, from the outside in
        self._at = [0] * len(names)

    def advance(self) -> Any:
        # A loop is needed because several lists in a row can be empty.
        while True:
            part: Any = self._items
            for level, index in enumerate(self._at):
                if index >= len(part):
                    break  # this list is finished or empty
                part = part[index]
            else:
                self._at[-1] += 1
                return part  # every index was valid, so this is an item
            if level == 0:
                raise StopIteration
            # Step past the finished list in its parent, and restart below it.
            self._at[level - 1] += 1
            self._at[level:] = [0] * (len(self._at) - level)

    def get_state(self) -> State:
        return dict(zip(self._names, self._at))

    def set_state(self, state: State) -> None:
        state = _checked_state(state, self._names)
        at: list[int] = []
        part: Any = self._items
        for name in self._names:
            # Below a finished list there is nothing, so only 0 is legal there.
            at.append(_checked_index(state[name], len(part)))
            is_open = at[-1] < len(part) and len(at) < len(self._names)
            part = part[at[-1]] if is_open else ()
        # Every check has passed, so the position changes only now.
        self._at = at


class Resumable2DIterator(ResumableIterator):
    """Return the items of a list of rows, one row after another."""

    def __init__(self, items: Sequence[Sequence[Any]]) -> None:
        self._levels = _Levels(items, ("outer_index", "inner_index"))

    def __next__(self) -> Any:
        return self._levels.advance()

    def get_state(self) -> State:
        return self._levels.get_state()

    def set_state(self, state: State) -> None:
        self._levels.set_state(state)


class Resumable3DIterator(ResumableIterator):
    """Return the items of a list of matrices, one matrix after another."""

    def __init__(self, items: Sequence[Sequence[Sequence[Any]]]) -> None:
        self._levels = _Levels(items, ("outer_index", "middle_index", "inner_index"))

    def __next__(self) -> Any:
        return self._levels.advance()

    def get_state(self) -> State:
        return self._levels.get_state()

    def set_state(self, state: State) -> None:
        self._levels.set_state(state)


# ---------------------------------------------------------------- file variant

FilePath = Union[str, "os.PathLike[str]"]


def _checked_offset(path: FilePath, value: Any) -> int:
    """Return value when a line of the file can start there, else raise ValueError."""
    with open(path, "rb") as file:
        size = file.seek(0, os.SEEK_END)
        offset = _checked_index(value, size)
        if 0 < offset < size:
            file.seek(offset - 1)
            if file.read(1) != b"\n":
                raise ValueError(f"offset {offset} is in the middle of a line")
    return offset


def _to_text(line: bytes) -> str:
    return (line[:-1] if line.endswith(b"\n") else line).decode("utf-8")


class ResumableFileIterator(ResumableIterator):
    """Return the lines of a UTF-8 text file, without the newline at their end.

    The file is opened when the first line is read. close() releases it, and
    the next call opens it again at the same position.
    """

    def __init__(self, path: FilePath) -> None:
        self._path = path
        self._offset = 0  # byte position of the next line
        self._file: Optional[BinaryIO] = None

    def __next__(self) -> str:
        if self._file is None:
            self._file = open(self._path, "rb")
            self._file.seek(self._offset)
        line = self._file.readline()
        if not line:
            raise StopIteration
        try:
            text = _to_text(line)
        except UnicodeDecodeError:
            self.close()  # the handle has moved, but the saved position has not
            raise
        self._offset += len(line)
        return text

    def get_state(self) -> State:
        return {"offset": self._offset}

    def set_state(self, state: State) -> None:
        offset = _checked_offset(self._path, _checked_state(state, ("offset",))["offset"])
        self.close()
        self._offset = offset

    def close(self) -> None:
        """Release the file and keep the position."""
        if self._file is not None:
            self._file.close()
            self._file = None


# ---------------------------------------------------------------- async variant

class AsyncResumableIterator(ABC):
    """The interface for sources that must be awaited."""

    def __aiter__(self) -> "AsyncResumableIterator":
        """Return this iterator at its current position."""
        return self

    @abstractmethod
    async def __anext__(self) -> Any:
        """Return the next item, or raise StopAsyncIteration when none is left."""

    @abstractmethod
    def get_state(self) -> State:
        """Return the current position as a dictionary of JSON values, without moving."""

    @abstractmethod
    async def set_state(self, state: State) -> None:
        """Move to a position that get_state returned.

        Raise ValueError, and keep the old position, when the state does not
        fit the data.
        """


def _read_line_at(path: FilePath, offset: int) -> bytes:
    with open(path, "rb") as file:
        file.seek(offset)
        return file.readline()


class AsyncResumableFileIterator(AsyncResumableIterator):
    """Return the lines of a UTF-8 text file, for one task at a time."""

    def __init__(self, path: FilePath) -> None:
        self._path = path
        self._offset = 0

    async def __anext__(self) -> str:
        line = await asyncio.to_thread(_read_line_at, self._path, self._offset)
        if not line:
            raise StopAsyncIteration
        text = _to_text(line)
        # The position changes only here, so a cancelled call loses no line.
        self._offset += len(line)
        return text

    def get_state(self) -> State:
        return {"offset": self._offset}

    async def set_state(self, state: State) -> None:
        value = _checked_state(state, ("offset",))["offset"]
        self._offset = await asyncio.to_thread(_checked_offset, self._path, value)


# ---------------------------------------------------------------- practice variants

class PartsIterator(ResumableIterator):
    """Return the items of part 0, then of part 1, up to part num_parts - 1.

    open_part(i) returns a new ResumableIterator over part i. Raise ValueError
    when num_parts is not a non-negative integer.
    """

    # The state is {"part": i, "inner": s}. The value s is the state of the open
    # part, or None when that part has not been opened yet.

    def __init__(
        self, num_parts: int, open_part: Callable[[int], ResumableIterator]
    ) -> None:
        if isinstance(num_parts, bool) or not isinstance(num_parts, int):
            raise ValueError("num_parts must be an integer")
        if num_parts < 0:
            raise ValueError("num_parts must not be negative")
        self._count = num_parts
        self._open_part = open_part
        self._part = 0
        self._inner: Optional[ResumableIterator] = None

    def __next__(self) -> Any:
        while self._part < self._count:
            if self._inner is None:
                self._inner = self._open_part(self._part)
            try:
                return next(self._inner)
            except StopIteration:
                self._part += 1
                self._inner = None
        raise StopIteration

    def get_state(self) -> State:
        inner = None if self._inner is None else self._inner.get_state()
        return {"part": self._part, "inner": inner}

    def set_state(self, state: State) -> None:
        state = _checked_state(state, ("part", "inner"))
        part = _checked_index(state["part"], self._count)
        inner: Optional[ResumableIterator] = None
        if state["inner"] is not None:
            if part == self._count:
                raise ValueError("a finished state cannot hold an inner state")
            inner = self._open_part(part)
            inner.set_state(state["inner"])
        self._part = part
        self._inner = inner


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

    def get_state(self) -> State:
        return {"path": list(self._path)}  # a copy, so later moves cannot change it

    def set_state(self, state: State) -> None:
        path = _checked_state(state, ("path",))["path"]
        if not isinstance(path, (list, tuple)) or not path:
            raise ValueError(f"the path must be a non-empty list, got {path!r}")
        lists = [self._lists[0]]
        for raw_index in path[:-1]:
            # Every index before the last one must point at an inner list.
            index = _checked_index(raw_index, len(lists[-1]) - 1)
            child = lists[-1][index]
            if not isinstance(child, list):
                raise ValueError("the path enters a value that is not a list")
            lists.append(child)
        _checked_index(path[-1], len(lists[-1]))
        self._lists = lists
        self._path = list(path)
