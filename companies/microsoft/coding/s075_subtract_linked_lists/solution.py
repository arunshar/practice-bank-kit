"""s075: subtract two numbers stored as forward-order linked lists."""

from __future__ import annotations

from typing import List, Optional, Tuple


class ListNode:
    """One node of a singly linked list."""

    __slots__ = ("val", "next")

    def __init__(self, val: int = 0, next: Optional["ListNode"] = None) -> None:
        self.val = val
        self.next = next


# ---------------------------------------------------------------- helpers

def _check_digit(value: object) -> int:
    # type() is used because True and False are instances of int.
    if type(value) is not int or not 0 <= value <= 9:
        raise ValueError(f"a node must hold one digit from 0 to 9, got {value!r}")
    return value


def _read_list(head: Optional[ListNode]) -> List[int]:
    """Copy the digits, most significant first, so the list acts as a stack."""
    if head is None:
        raise ValueError("a number needs at least one digit")
    digits = []
    node = head
    while node is not None:
        digits.append(_check_digit(node.val))
        node = node.next
    return digits


def _read_string(text: str) -> List[int]:
    if not text:
        raise ValueError("a number needs at least one digit")
    digits = []
    for ch in text:
        if not "0" <= ch <= "9":  # str.isdigit would accept non-ASCII digits
            raise ValueError(f"invalid character {ch!r}")
        digits.append(ord(ch) - ord("0"))
    return digits


def _subtract_stacks(top: List[int], bottom: List[int]) -> List[int]:
    """Return top - bottom, ones digit first, without zeros at the high end.

    Both stacks are consumed. Zero is the empty list.
    """
    result = []
    borrow = 0
    while top or bottom:
        x = top.pop() if top else 0
        y = bottom.pop() if bottom else 0
        diff = x - y - borrow
        borrow = 1 if diff < 0 else 0
        result.append(diff + 10 * borrow)
    if borrow:
        raise ValueError("the first number is smaller than the second")
    while result and result[-1] == 0:
        result.pop()
    return result


def _build_list(low_first: List[int]) -> ListNode:
    """Build a forward-order list by putting each new node in front."""
    head = None
    for digit in low_first:
        head = ListNode(digit, head)
    return head if head is not None else ListNode(0)


# ----------------------------------------------------------- base problem

def subtract_lists(l1: Optional[ListNode], l2: Optional[ListNode]) -> ListNode:
    """Return a new list for l1 - l2, most significant digit first.

    The result has no extra leading zeros, and zero is a single 0 node.
    Raises ValueError for an empty list, a bad digit, or l1 < l2.
    """
    return _build_list(_subtract_stacks(_read_list(l1), _read_list(l2)))


def subtract_strings(a: str, b: str) -> str:
    """Return a - b as a decimal string without extra leading zeros.

    Raises ValueError for an empty string, a bad character, or a < b.
    """
    low_first = _subtract_stacks(_read_string(a), _read_string(b))
    return "".join(map(str, reversed(low_first))) or "0"


# --------------------------------------------------------------- variants

def add_lists(l1: Optional[ListNode], l2: Optional[ListNode]) -> ListNode:
    """Return a new list for l1 + l2, most significant digit first.

    The result has no extra leading zeros, and zero is a single 0 node.
    Raises ValueError for an empty list or a bad digit.
    """
    a, b = _read_list(l1), _read_list(l2)
    result = []
    carry = 0
    while a or b or carry:
        total = (a.pop() if a else 0) + (b.pop() if b else 0) + carry
        carry, digit = divmod(total, 10)
        result.append(digit)
    while result and result[-1] == 0:
        result.pop()
    return _build_list(result)


def _checked_length(head: Optional[ListNode]) -> int:
    if head is None:
        raise ValueError("a number needs at least one digit")
    length = 0
    while head is not None:
        _check_digit(head.val)
        length += 1
        head = head.next
    return length


def subtract_lists_low_memory(
    l1: Optional[ListNode], l2: Optional[ListNode]
) -> ListNode:
    """Return the same result as subtract_lists, under the rules of variant 2.

    Raises ValueError for an empty list, a bad digit, or l1 < l2.
    """
    left1, left2 = _checked_length(l1), _checked_length(l2)
    before_head = ListNode(0)  # its next field is the first answer node
    tail = before_head
    # Invariant: the answer so far has no leading zeros, and last_nonzero is
    # its last node with a nonzero digit (None while the answer is still zero).
    last_nonzero: Optional[ListNode] = None

    while left1 or left2:
        # Take a digit only from a list that reaches this column.
        column = max(left1, left2)
        x = y = 0
        if left1 == column:
            x, l1, left1 = l1.val, l1.next, left1 - 1
        if left2 == column:
            y, l2, left2 = l2.val, l2.next, left2 - 1

        diff = x - y
        if diff < 0:
            if last_nonzero is None:
                raise ValueError("the first number is smaller than the second")
            # Borrow from the nearest nonzero digit. The zeros after it become 9.
            last_nonzero.val -= 1
            node = last_nonzero.next
            while node is not None:
                node.val = 9
                node = node.next
            diff += 10
            # A borrow can turn the first digit into 0, so drop it if needed.
            # The digit after it is a 9 or the new digit, and both are nonzero.
            if before_head.next.val == 0:
                before_head.next = before_head.next.next
                if before_head.next is None:
                    tail = before_head

        if diff == 0 and before_head.next is None:
            continue  # this would be a leading zero
        tail.next = ListNode(diff)
        tail = tail.next
        if diff:
            last_nonzero = tail

    return before_head.next if before_head.next is not None else ListNode(0)


def subtract_lists_signed(
    l1: Optional[ListNode], l2: Optional[ListNode]
) -> Tuple[bool, ListNode]:
    """Return (is_negative, head), where head stores the absolute difference.

    is_negative is True only when l1 < l2, so it is False for a zero result.
    Raises ValueError for an empty list or a bad digit.
    """
    a, b = _read_list(l1), _read_list(l2)
    # Pad to one length. Then list comparison goes from the high digit down.
    width = max(len(a), len(b))
    a = [0] * (width - len(a)) + a
    b = [0] * (width - len(b)) + b
    is_negative = a < b
    if is_negative:
        a, b = b, a
    return is_negative, _build_list(_subtract_stacks(a, b))
