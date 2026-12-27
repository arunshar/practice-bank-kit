"""q023: Flatten a nested array.

A nested list is a Python list whose items are integers or further nested lists.
"""

from __future__ import annotations

from typing import Any, Iterator, List, Optional


def _is_integer(value: Any) -> bool:
    """True for a real integer. bool is a subclass of int, so rule it out."""
    return isinstance(value, int) and not isinstance(value, bool)


def _walk(nested: Any, depth: Optional[int]) -> Iterator[Any]:
    """Yield items from left to right, opening at most `depth` inner levels.

    None means no limit. The stack holds one half-read list per open level, so
    its length is the current nesting level and Python's call stack stays flat.
    """
    if not isinstance(nested, list):
        raise ValueError("the input must be a list")
    stack = [(nested, iter(nested))]
    open_ids = {id(nested)}  # lists that are open now, to notice a loop
    while stack:
        items, rest = stack[-1]
        for item in rest:
            if isinstance(item, list):
                if depth is not None and len(stack) > depth:
                    yield item  # the limit is reached, so this list stays whole
                    continue
                if id(item) in open_ids:
                    raise ValueError("a list contains itself")
                stack.append((item, iter(item)))
                open_ids.add(id(item))
                break  # read the inner list first, then resume `rest`
            if not _is_integer(item):
                raise ValueError(f"unsupported item type: {type(item).__name__}")
            yield item
        else:  # no break, so this list is fully read
            stack.pop()
            open_ids.remove(id(items))


def flatten(nested: List[Any]) -> List[int]:
    """Return a new list with every integer of nested, from left to right.

    The input does not change. Raise ValueError when nested is not a list, when
    an item is neither an integer nor a list, or when a list contains itself.
    """
    return list(_walk(nested, None))


class NestedIterator:
    """Give the integers of a nested list one at a time, from left to right.

    Raise ValueError in the constructor when nested is not a list. The methods
    raise ValueError when they reach a bad item, and again on later calls.
    """

    def __init__(self, nested: List[Any]) -> None:
        if not isinstance(nested, list):
            raise ValueError("the input must be a list")
        # One [list, next index] pair per open level, innermost last.
        self._stack: List[List[Any]] = [[nested, 0]]
        self._open_ids = {id(nested)}

    def hasNext(self) -> bool:
        """Return True when another integer is waiting. Use up no integer."""
        # Move forward until the top pair points at an integer.
        while self._stack:
            items, index = self._stack[-1]
            if index == len(items):
                self._stack.pop()
                self._open_ids.remove(id(items))
                continue
            item = items[index]
            if _is_integer(item):
                return True
            # Raise before moving the index, so a later call raises again.
            if not isinstance(item, list):
                raise ValueError(f"unsupported item type: {type(item).__name__}")
            if id(item) in self._open_ids:
                raise ValueError("a list contains itself")
            self._stack[-1][1] += 1  # after the inner list, resume past it
            self._stack.append([item, 0])
            self._open_ids.add(id(item))
        return False

    def next(self) -> int:
        """Return the next integer. Raise StopIteration when none is left."""
        if not self.hasNext():
            raise StopIteration
        top = self._stack[-1]
        value = top[0][top[1]]
        top[1] += 1
        return value


def iter_flatten(nested: List[Any]) -> Iterator[int]:
    """Return an iterator over the integers of nested, from left to right.

    Raise ValueError at once when nested is not a list. Integers that come
    before a bad item are still returned, and ValueError is raised when the
    iterator reaches the bad item.
    """
    # A generator runs no code before the first next(), so check here.
    if not isinstance(nested, list):
        raise ValueError("the input must be a list")
    return _walk(nested, None)


def flatten_to_depth(nested: List[Any], depth: int) -> List[Any]:
    """Return a new list with at most depth levels of inner brackets removed.

    Lists below that level stay as the caller's own objects. Raise ValueError
    when depth is not an integer of zero or more, or when an item that is read
    is not allowed.
    """
    if not _is_integer(depth) or depth < 0:
        raise ValueError("depth must be an integer of zero or more")
    return list(_walk(nested, depth))


def flatten_in_place(nested: List[Any]) -> None:
    """Replace the content of the outer list with its flat form.

    Return None. Raise ValueError for the same inputs as flatten, and leave the
    list unchanged in that case.
    """
    # The right side is complete before the assignment starts.
    nested[:] = flatten(nested)
