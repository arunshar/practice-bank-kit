"""l026: Nested list sum weighted by inverse depth."""

from __future__ import annotations

from typing import List, Union

NestedList = List[Union[int, "NestedList"]]

_BLANKS = " \t\n\r"
_DIGITS = "0123456789"


def _check_outer(nested: object) -> None:
    """Reject an outermost value that is not a list."""
    if not isinstance(nested, list):
        raise ValueError(f"the input must be a list, got {type(nested).__name__}")


def _is_list(element: object) -> bool:
    """Return True for a list and False for an integer, and reject the rest."""
    if isinstance(element, list):
        return True
    # A bool is a subclass of int, so it needs its own check.
    if isinstance(element, bool) or not isinstance(element, int):
        # Name only the type, because printing a deep value could recurse.
        raise ValueError(f"unexpected element of type {type(element).__name__}")
    return False


def _totals(nested: NestedList) -> tuple[int, int, int]:
    """Return (plain sum, sum of value * depth, depth of the deepest integer)."""
    _check_outer(nested)
    plain = by_depth = max_depth = 0
    # One open iterator per list on the current path, so len(stack) is the
    # depth of the elements that the top iterator yields.
    stack = [iter(nested)]
    while stack:
        for element in stack[-1]:
            if _is_list(element):
                stack.append(iter(element))
                break  # go into the inner list, and resume this one later
            depth = len(stack)
            plain += element
            by_depth += element * depth
            max_depth = max(max_depth, depth)
        else:
            stack.pop()  # this list is finished
    return plain, by_depth, max_depth


def inverse_depth_sum(nested: NestedList) -> int:
    """Return the sum of each integer times (max_depth - its depth + 1).

    Integers in the outermost list have depth 1, and max_depth is the depth of
    the deepest integer. Return 0 when there are no integers. Raise ValueError
    if the input is not a list or an element is neither an int nor a list.
    """
    plain, by_depth, max_depth = _totals(nested)
    return (max_depth + 1) * plain - by_depth


def inverse_depth_sum_text(text: str) -> int:
    """Return inverse_depth_sum for a nested list written as JSON-style text.

    Raise ValueError if text is not a str or is not exactly one well-formed
    list of integers and lists.
    """
    if not isinstance(text, str):
        raise ValueError(f"the input must be a str, got {type(text).__name__}")
    plain = by_depth = max_depth = 0
    depth = 0  # number of open brackets
    need_value = True  # a value must come next (at the start or after a comma)
    just_opened = False  # the last token was "[", so "]" is allowed too
    finished = False  # the outermost list is closed
    i = 0
    while i < len(text):
        char = text[i]
        if char in _BLANKS:
            i += 1
            continue
        if finished:
            raise ValueError(f"extra text at position {i}")
        if char == "[" and need_value:
            depth += 1
            just_opened = True
            i += 1
        elif char == "]" and (just_opened or not need_value):
            depth -= 1
            need_value = just_opened = False
            finished = depth == 0
            i += 1
        elif char == "," and not need_value:
            need_value = True
            i += 1
        elif (char == "-" or char in _DIGITS) and need_value and depth > 0:
            first_digit = i + 1 if char == "-" else i
            end = first_digit
            while end < len(text) and text[end] in _DIGITS:
                end += 1
            if end == first_digit:
                raise ValueError(f"a digit must follow the sign at position {i}")
            if text[first_digit] == "0" and end - first_digit > 1:
                raise ValueError(f"leading zero at position {first_digit}")
            value = int(text[i:end])
            plain += value
            by_depth += value * depth
            max_depth = max(max_depth, depth)
            need_value = just_opened = False
            i = end
        else:
            raise ValueError(f"unexpected character at position {i}")
    if not finished:
        raise ValueError("the text ends before the outermost list is closed")
    return (max_depth + 1) * plain - by_depth


def inverse_depth_sum_any_element(nested: NestedList) -> int:
    """Return the sum of each integer times (max_depth - its depth + 1).

    Here max_depth is the depth of the deepest element of any kind, so an inner
    list counts at the depth where it sits, even when it is empty. Raise
    ValueError for the same inputs as inverse_depth_sum.
    """
    _check_outer(nested)
    answer = 0
    running = 0  # sum of all integers at this level and above
    level = nested
    while level:
        next_level: NestedList = []
        for element in level:
            if _is_list(element):
                next_level.extend(element)
            else:
                running += element
        # An integer at depth d is added once per level from d to the last one.
        answer += running
        level = next_level
    return answer


def depth_sum(nested: NestedList) -> int:
    """Return the sum of each integer times its depth.

    Integers in the outermost list have depth 1. Return 0 when there are no
    integers. Raise ValueError for the same inputs as inverse_depth_sum.
    """
    return _totals(nested)[1]
