"""Queue built from stacks (p043), with three variants and a small runner."""

from __future__ import annotations

from collections import deque
from typing import Any, Callable, Sequence


class Stack:
    """A last-in, first-out store. Its four methods are the only ones allowed."""

    def __init__(self) -> None:
        self._items: list[Any] = []

    def push(self, value: Any) -> None:
        """Put value on top."""
        self._items.append(value)

    def pop(self) -> Any:
        """Remove the top value and return it. Raise IndexError when empty."""
        return self._items.pop()

    def peek(self) -> Any:
        """Return the top value without removing it. Raise IndexError when empty."""
        return self._items[-1]

    def is_empty(self) -> bool:
        """Return True when the stack holds nothing."""
        return not self._items


class FifoQueue:
    """A first-in, first-out store. QueueStack may use only these four methods."""

    def __init__(self) -> None:
        self._items: deque[Any] = deque()

    def enqueue(self, value: Any) -> None:
        """Add value at the back."""
        self._items.append(value)

    def dequeue(self) -> Any:
        """Remove the front value and return it. Raise IndexError when empty."""
        return self._items.popleft()

    def front(self) -> Any:
        """Return the front value without removing it. Raise IndexError when empty."""
        return self._items[0]

    def size(self) -> int:
        """Return the number of stored values."""
        return len(self._items)


class StackQueue:
    """A first-in, first-out queue that stores its values only in stacks."""

    def __init__(self, make_stack: Callable[[], Any] = Stack) -> None:
        """Create an empty queue. Call make_stack() for each stack, at most twice."""
        self._inbox = make_stack()  # newest value on top
        self._outbox = make_stack()  # oldest value on top

    def push(self, value: Any) -> None:
        """Add value at the back of the queue."""
        self._inbox.push(value)

    def pop(self) -> Any:
        """Remove the front value and return it. Raise IndexError when empty."""
        self._prepare_front()
        return self._outbox.pop()

    def peek(self) -> Any:
        """Return the front value and keep it. Raise IndexError when empty."""
        self._prepare_front()
        return self._outbox.peek()

    def empty(self) -> bool:
        """Return True when the queue holds nothing, and False otherwise."""
        return self._inbox.is_empty() and self._outbox.is_empty()

    def _prepare_front(self) -> None:
        """Make the oldest value the top of the outbox."""
        # Values already in the outbox are older than everything in the inbox,
        # so nothing may be moved on top of them.
        if not self._outbox.is_empty():
            return
        if self._inbox.is_empty():
            raise IndexError("the queue is empty")
        while not self._inbox.is_empty():
            self._outbox.push(self._inbox.pop())


class FrontReadyQueue:
    """The queue of Variant 1. It returns the same results as StackQueue."""

    def __init__(self, make_stack: Callable[[], Any] = Stack) -> None:
        """Create an empty queue. Call make_stack() for each stack, at most twice."""
        self._main = make_stack()  # between calls, the oldest value is on top
        self._helper = make_stack()  # between calls, this stack is empty

    def push(self, value: Any) -> None:
        """Add value at the back of the queue."""
        while not self._main.is_empty():
            self._helper.push(self._main.pop())
        self._main.push(value)  # the newest value goes to the bottom
        while not self._helper.is_empty():
            self._main.push(self._helper.pop())

    def pop(self) -> Any:
        """Remove the front value and return it. Raise IndexError when empty."""
        if self._main.is_empty():
            raise IndexError("the queue is empty")
        return self._main.pop()

    def peek(self) -> Any:
        """Return the front value and keep it. Raise IndexError when empty."""
        if self._main.is_empty():
            raise IndexError("the queue is empty")
        return self._main.peek()

    def empty(self) -> bool:
        """Return True when the queue holds nothing, and False otherwise."""
        return self._main.is_empty()


class QueueStack:
    """The stack of Variant 2. It stores its values only in one queue."""

    def __init__(self, make_queue: Callable[[], Any] = FifoQueue) -> None:
        """Create an empty stack. Call make_queue() exactly once."""
        self._queue = make_queue()  # between calls, the newest value is in front

    def push(self, value: Any) -> None:
        """Add value on top of the stack."""
        older = self._queue.size()
        self._queue.enqueue(value)
        for _ in range(older):  # send every older value behind the new one
            self._queue.enqueue(self._queue.dequeue())

    def pop(self) -> Any:
        """Remove the newest value and return it. Raise IndexError when empty."""
        if self._queue.size() == 0:
            raise IndexError("the stack is empty")
        return self._queue.dequeue()

    def peek(self) -> Any:
        """Return the newest value and keep it. Raise IndexError when empty."""
        if self._queue.size() == 0:
            raise IndexError("the stack is empty")
        return self._queue.front()

    def empty(self) -> bool:
        """Return True when the stack holds nothing, and False otherwise."""
        return self._queue.size() == 0


class MaxQueue:
    """The queue of Variant 3. It can also report its largest value."""

    def __init__(self, make_stack: Callable[[], Any] = Stack) -> None:
        """Create an empty queue. Call make_stack() for each stack, at most twice."""
        # Each entry is (value, largest value from the bottom up to this entry).
        self._inbox = make_stack()
        self._outbox = make_stack()

    def push(self, value: Any) -> None:
        """Add value at the back of the queue."""
        self._push_with_max(self._inbox, value)

    def pop(self) -> Any:
        """Remove the front value and return it. Raise IndexError when empty."""
        self._prepare_front()
        return self._outbox.pop()[0]

    def peek(self) -> Any:
        """Return the front value and keep it. Raise IndexError when empty."""
        self._prepare_front()
        return self._outbox.peek()[0]

    def max(self) -> Any:
        """Return the largest value and keep it. Raise IndexError when empty."""
        if self._outbox.is_empty() and self._inbox.is_empty():
            raise IndexError("the queue is empty")
        if self._outbox.is_empty():
            return self._inbox.peek()[1]
        if self._inbox.is_empty():
            return self._outbox.peek()[1]
        left, right = self._outbox.peek()[1], self._inbox.peek()[1]
        return right if right > left else left

    def empty(self) -> bool:
        """Return True when the queue holds nothing, and False otherwise."""
        return self._inbox.is_empty() and self._outbox.is_empty()

    @staticmethod
    def _push_with_max(stack: Any, value: Any) -> None:
        largest = value
        if not stack.is_empty():
            below = stack.peek()[1]
            if below > value:
                largest = below
        stack.push((value, largest))

    def _prepare_front(self) -> None:
        if not self._outbox.is_empty():
            return
        if self._inbox.is_empty():
            raise IndexError("the queue is empty")
        while not self._inbox.is_empty():
            # The maximum is recomputed, because the order from the bottom changes.
            self._push_with_max(self._outbox, self._inbox.pop()[0])


# Operation name -> number of arguments after the name.
_ARGUMENT_COUNTS = {"push": 1, "pop": 0, "peek": 0, "empty": 0, "max": 0}


def run_operations(
    operations: Sequence[Sequence[Any]],
    make_queue: Callable[[], Any] = StackQueue,
) -> list[Any]:
    """Run the calls in order on one new object and return one result per call.

    Each operation is [name] or ["push", value]. A push gives None. Raise
    ValueError for an empty operation, an unknown or unsupported name, or a
    wrong number of arguments.
    """
    target = make_queue()
    results: list[Any] = []
    for operation in operations:
        if not isinstance(operation, (list, tuple)) or not operation:
            raise ValueError("each operation must be a non-empty list or tuple")
        name, *arguments = operation
        if not isinstance(name, str) or name not in _ARGUMENT_COUNTS:
            raise ValueError(f"unknown operation: {name!r}")
        method = getattr(target, name, None)
        if method is None:
            raise ValueError(f"operation not supported here: {name!r}")
        if len(arguments) != _ARGUMENT_COUNTS[name]:
            raise ValueError(f"wrong number of arguments for {name!r}")
        results.append(method(*arguments))
    return results
