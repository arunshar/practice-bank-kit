"""Lazy arrays whose transformations run only when a value is read."""

from __future__ import annotations

from typing import Any, Callable, Iterable, Iterator


def _is_plain_int(value: Any) -> bool:
    """True for an int that is not a bool."""
    return isinstance(value, int) and not isinstance(value, bool)


class LazyArray:
    """A finite array that records functions and applies them on demand.

    Once a recorded function has returned for a position, it does not run
    again for that position.
    """

    def __init__(self, source: Iterable[Any]) -> None:
        """Wrap a shallow copy of the items in source."""
        # The first array of a chain knows every value from the start.
        self._known: dict[int, Any] = dict(enumerate(source))
        self._length: int = len(self._known)
        self._parent: LazyArray | None = None
        self._fn: Callable[[Any], Any] | None = None

    def map(self, fn: Callable[[Any], Any]) -> LazyArray:
        """Return a new array of the same type holding fn(element) per element.

        This call does not run fn and does not change this array.
        Raise TypeError if fn is not callable.
        """
        if not callable(fn):
            raise TypeError("fn must be callable")
        child = type(self)(())
        child._length = self._length
        child._parent = self
        child._fn = fn
        return child

    def get(self, index: int) -> Any:
        """Return the element at index without evaluating other positions.

        Raise ValueError unless index is an int from 0 to len - 1.
        """
        if not _is_plain_int(index) or not 0 <= index < self._length:
            raise ValueError(f"index must be an int in [0, {self._length})")
        return self._value_at(index)

    def index_of(self, target: Any) -> int:
        """Return the smallest position whose element == target, or -1.

        Positions after the match are not evaluated.
        """
        for index in range(self._length):
            if self._value_at(index) == target:
                return index
        return -1

    def to_list(self) -> list[Any]:
        """Return all elements, in order, in a new list."""
        return list(self)

    def __len__(self) -> int:
        """Return the number of elements without evaluating any of them."""
        return self._length

    def __iter__(self) -> Iterator[Any]:
        """Yield the elements in order, evaluating each one when asked."""
        for index in range(self._length):
            yield self._value_at(index)

    def _value_at(self, index: int) -> Any:
        """Return the value at a valid index and remember it on the way."""
        # Walk back to the nearest array that already knows this position.
        # The loop ends because the first array knows every position. A loop
        # also avoids the recursion limit on long chains.
        waiting: list[LazyArray] = []
        node = self
        while index not in node._known:
            waiting.append(node)
            node = node._parent
        value = node._known[index]
        # Come forward again and apply one recorded function per array.
        while waiting:
            node = waiting.pop()
            value = node._fn(value)
            node._known[index] = value  # not reached when fn raises
        return value


class SearchableLazyArray(LazyArray):
    """A LazyArray for callers that search the same array many times.

    A search does not compare again the positions that earlier searches on
    this array covered, as long as the values and targets are hashable.
    """

    def __init__(self, source: Iterable[Any]) -> None:
        """Wrap a shallow copy of the items in source."""
        super().__init__(source)
        self._first_at: dict[Any, int] = {}  # value -> smallest position
        self._scanned = 0                    # positions below this are in it
        self._scan_only = False              # set by an unhashable value

    def index_of(self, target: Any) -> int:
        """Return the smallest position whose element == target, or -1.

        Positions after the match are not evaluated.
        """
        if self._scan_only or not self._can_look_up(target):
            return super().index_of(target)
        if target in self._first_at:
            return self._first_at[target]
        while self._scanned < self._length:
            index = self._scanned
            value = self._value_at(index)  # outside try: fn may raise TypeError
            try:
                self._first_at.setdefault(value, index)
            except TypeError:
                self._scan_only = True
                return super().index_of(target)
            self._scanned = index + 1
            if value == target:
                return index
        return -1

    @staticmethod
    def _can_look_up(target: Any) -> bool:
        """True when a dict lookup agrees with == for this target."""
        try:
            hash(target)
        except TypeError:
            return False
        # A dict matches the same NaN object by identity, but == does not.
        return bool(target == target)


class _SharedSource:
    """Pulls from one iterator and keeps the items for every stream on it."""

    def __init__(self, source: Iterable[Any]) -> None:
        self._iterator = iter(source)
        self._items: list[Any] = []

    def read(self, position: int) -> tuple[bool, Any]:
        """Return (True, item), or (False, None) past the end."""
        while len(self._items) <= position:
            try:
                self._items.append(next(self._iterator))
            except StopIteration:
                return False, None
        return True, self._items[position]


class LazyStream:
    """A sequence of unknown, possibly endless, length evaluated on demand."""

    def __init__(self, source: Iterable[Any]) -> None:
        """Wrap source without pulling any item from it."""
        self._source = _SharedSource(source)
        self._steps: tuple[tuple[bool, Callable[[Any], Any]], ...] = ()
        self._ready: list[Any] = []  # outputs produced so far
        self._position = 0           # next source item to process

    def map(self, fn: Callable[[Any], Any]) -> LazyStream:
        """Return a new stream holding fn(element) for each element.

        This call does not run fn. Raise TypeError if fn is not callable.
        """
        return self._with_step(False, fn)

    def filter(self, predicate: Callable[[Any], Any]) -> LazyStream:
        """Return a new stream of the elements for which predicate is true.

        This call does not run predicate. Raise TypeError if it is not
        callable.
        """
        return self._with_step(True, predicate)

    def get(self, index: int) -> Any:
        """Return the element at index, evaluating nothing after it.

        Raise ValueError if index is not an int, is negative or is past the
        end.
        """
        if not _is_plain_int(index) or index < 0:
            raise ValueError("index must be a non-negative int")
        while len(self._ready) <= index:
            if not self._produce_one():
                raise ValueError("index is past the end of the stream")
        return self._ready[index]

    def index_of(self, target: Any) -> int:
        """Return the smallest position whose element == target, or -1.

        Elements after the match are not evaluated. The call does not finish
        when an endless stream has no match.
        """
        for index, value in enumerate(self):
            if value == target:
                return index
        return -1

    def first(self, count: int) -> list[Any]:
        """Return the first count elements, or fewer if the stream ends.

        Nothing after them is evaluated. Raise ValueError if count is not an
        int or is negative.
        """
        if not _is_plain_int(count) or count < 0:
            raise ValueError("count must be a non-negative int")
        while len(self._ready) < count and self._produce_one():
            pass
        return self._ready[:count]

    def __iter__(self) -> Iterator[Any]:
        """Yield the elements in order, evaluating each one when asked."""
        index = 0
        while index < len(self._ready) or self._produce_one():
            yield self._ready[index]
            index += 1

    def _with_step(self, is_filter: bool, fn: Callable[[Any], Any]) -> LazyStream:
        """Return a stream on the same source with one more recorded step."""
        if not callable(fn):
            raise TypeError("the recorded step must be callable")
        child = type(self)(())
        child._source = self._source
        child._steps = self._steps + ((is_filter, fn),)
        return child

    def _produce_one(self) -> bool:
        """Append the next output to _ready, or return False at the end."""
        while True:
            found, value = self._source.read(self._position)
            if not found:
                return False
            keep = True
            for is_filter, fn in self._steps:
                result = fn(value)
                if not is_filter:
                    value = result
                elif not result:
                    keep = False
                    break
            # Move on only after every step succeeded, so a failed item is
            # tried again by the next read.
            self._position += 1
            if keep:
                self._ready.append(value)
                return True
