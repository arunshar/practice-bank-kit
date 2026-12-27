"""b036: repeatedly replace digit groups with their sums.

While the string is longer than k, cut it into groups of k digits from the left,
replace each group with the decimal sum of its digits, and join the sums in order.
Every method here is iterative, so no input can reach Python's recursion limit.
"""

from typing import List, Optional

ASCII_DIGITS = frozenset("0123456789")


def _check_digits(digits: str) -> None:
    """Reject any character outside 0 to 9. str.isdigit would accept other scripts."""
    for ch in digits:
        if ch not in ASCII_DIGITS:
            raise ValueError(f"expected only the digits 0 to 9, got {ch!r}")


def _check_group_size(k: int, minimum: int) -> None:
    # True is an int in Python, so without its own check it would pass as k = 1.
    if not isinstance(k, int) or isinstance(k, bool) or k < minimum:
        raise ValueError(f"k must be an integer of at least {minimum}, got {k!r}")


def _one_round(digits: str, k: int) -> str:
    """Return the string after one full round. The input string is only read."""
    return "".join(
        str(sum(map(int, digits[start:start + k])))
        for start in range(0, len(digits), k)
    )


def digit_group_sum(digits: str, k: int) -> str:
    """Base problem. O(n) total time and O(n) extra space, for k >= 2."""
    _check_group_size(k, minimum=2)
    _check_digits(digits)
    while len(digits) > k:
        digits = _one_round(digits, k)
    return digits


def digit_group_rounds(digits: str, k: int) -> List[str]:
    """Variant 1: return every string in order, from the input to the answer.

    The number of rounds is the length of this list minus 1.
    """
    _check_group_size(k, minimum=2)
    _check_digits(digits)
    history = [digits]
    while len(history[-1]) > k:
        history.append(_one_round(history[-1], k))
    return history


def digit_group_sum_in_place(buffer: List[str], k: int) -> int:
    """Variant 2: overwrite the buffer and return the length of the answer.

    The answer is buffer[:length], and the cells after it hold leftover data.
    A group of g digits has a sum below 10**g, so its sum fits in g cells. The
    write position therefore never passes the first unread cell.
    """
    _check_group_size(k, minimum=2)
    for cell in buffer:
        if cell not in ASCII_DIGITS:
            raise ValueError(f"expected one digit per cell, got {cell!r}")
    length = len(buffer)
    while length > k:
        write = 0
        for start in range(0, length, k):
            total = 0
            for read in range(start, min(start + k, length)):
                total += int(buffer[read])
            # The whole group is summed before any of its cells is overwritten.
            for ch in str(total):
                buffer[write] = ch
                write += 1
        length = write
    return length


def digit_group_sum_any_k(digits: str, k: int) -> Optional[str]:
    """Variant 3: also accept k = 1, and return None when the process never ends."""
    _check_group_size(k, minimum=1)
    _check_digits(digits)
    if k == 1:
        # Each one-digit group is its own sum, so a round changes nothing.
        return digits if len(digits) <= 1 else None
    return digit_group_sum(digits, k)


class _Level:
    """The string of one round, seen as a stream of digits.

    `head` keeps the actual digits while there are at most k of them, because this
    string may be the answer. After that only the sum of the open group is needed.
    """

    __slots__ = ("k", "head", "total", "count")

    def __init__(self, k: int) -> None:
        self.k = k
        self.head: Optional[List[str]] = []
        self.total = 0
        self.count = 0

    def copy(self) -> "_Level":
        twin = _Level(self.k)
        twin.head = None if self.head is None else list(self.head)
        twin.total, twin.count = self.total, self.count
        return twin

    def add(self, ch: str) -> str:
        """Take one digit. Return the sum of the previous group if it just closed."""
        closed = ""
        if self.count == self.k:
            # A digit after a full group proves that this string is longer than k.
            closed = str(self.total)
            self.head = None
            self.total = self.count = 0
        self.total += int(ch)
        self.count += 1
        if self.head is not None:
            self.head.append(ch)
        return closed


class DigitGroupStream:
    """Variant 4: digits arrive one at a time, and the input is never stored.

    Level i holds the state of the string after i rounds. The memory is O(k + log n),
    and each push takes O(1) amortized time.
    """

    def __init__(self, k: int) -> None:
        _check_group_size(k, minimum=2)
        self._k = k
        self._levels: List[_Level] = []

    def push(self, digit: str) -> None:
        if digit not in ASCII_DIGITS:
            raise ValueError(f"expected one digit from 0 to 9, got {digit!r}")
        pending = [(0, digit)]  # an explicit stack replaces recursion
        while pending:
            depth, ch = pending.pop()
            if depth == len(self._levels):
                self._levels.append(_Level(self._k))
            closed = self._levels[depth].add(ch)
            # Reversed, so that the leftmost digit of the sum is handled first.
            pending.extend((depth + 1, out) for out in reversed(closed))

    def result(self) -> str:
        """Return the answer for the digits so far. More digits may follow later."""
        carry = ""  # digits that the level above releases when its input ends
        for level in self._levels:
            level = level.copy()
            released = [level.add(ch) for ch in carry]
            if level.head is not None:
                return "".join(level.head)
            released.append(str(level.total))  # the last group may be short
            carry = "".join(released)
        return digit_group_sum(carry, self._k)
