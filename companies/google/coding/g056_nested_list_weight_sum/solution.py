"""g056: Nested List Weight Sum with a string-parsing follow-up.

A nested list is modeled as a Python list whose items are ints or further
nested lists. The outermost list holds depth-1 values.

Public API:
    depth_sum_dfs(nested)        recursive DFS, depth passed down
    depth_sum_iterative(nested)  DFS with an explicit stack (safe for deep nesting)
    depth_sum_bfs(nested)        level-by-level BFS
    depth_sum_from_string(text)  single-pass parser over the raw string
    inverse_depth_sum(nested)    related variant: weight = max_depth - depth + 1
    parse_nested(text)           helper that builds the nested list from a string
"""

from __future__ import annotations

from collections import deque
from typing import List, Union

Nested = List[Union[int, "Nested"]]


def depth_sum_dfs(nested: Nested) -> int:
    """Recursive DFS. Each int adds value * depth. O(n) time, O(d) stack."""

    def walk(items: Nested, depth: int) -> int:
        total = 0
        for item in items:
            if isinstance(item, list):
                total += walk(item, depth + 1)
            else:
                total += item * depth
        return total

    return walk(nested, 1)


def depth_sum_iterative(nested: Nested) -> int:
    """DFS with an explicit stack of (list, depth) pairs.

    This version never hits Python's recursion limit, so it handles
    nesting that is many thousands of levels deep.
    """
    total = 0
    stack: List[tuple] = [(nested, 1)]
    while stack:
        items, depth = stack.pop()
        for item in items:
            if isinstance(item, list):
                stack.append((item, depth + 1))
            else:
                total += item * depth
    return total


def depth_sum_bfs(nested: Nested) -> int:
    """BFS that processes one depth level per round.

    The queue holds the items of the current level. Space is the width of
    the widest level, and there is no recursion.
    """
    total = 0
    depth = 1
    level: deque = deque(nested)
    while level:
        next_level: deque = deque()
        for item in level:
            if isinstance(item, list):
                next_level.extend(item)
            else:
                total += item * depth
        level = next_level
        depth += 1
    return total


def depth_sum_from_string(text: str) -> int:
    """Compute the weighted sum straight from the raw string in one pass.

    State: current depth, the buffered number, its sign, a flag that says
    whether a number is buffered, and the previous token. A number is flushed
    at ',', at ']' (before the depth drops), and at the end of input.
    Whitespace is ignored between tokens. The previous token enforces the
    grammar: a value ('[' or a number) may follow only '[' or ',', a ','
    may follow only a value, and ']' may not follow ','. Raises ValueError
    on malformed input, including "[1,,2]", "[1,]" and "[[1][2]]".
    """
    total = 0
    depth = 0
    num = 0
    sign = 1
    has_num = False
    sign_pending = False  # saw '-' but no digit yet
    closed = False  # whitespace ended the buffered number
    prev = None  # None, "open", "num", "close" or "comma"

    def flush() -> None:
        nonlocal total, num, sign, has_num, closed
        if has_num:
            total += sign * num * depth
        num, sign, has_num, closed = 0, 1, False, False

    for ch in text:
        if ch.isspace():
            if sign_pending:
                raise ValueError("'-' without digits")
            if has_num:
                closed = True  # whitespace ends the number, so "1 2" fails
            continue
        if ch.isdigit():
            if closed:
                raise ValueError("two numbers without a comma")
            if not has_num and not sign_pending and prev not in ("open", "comma"):
                raise ValueError("a number must follow '[' or ','")
            num = num * 10 + (ord(ch) - ord("0"))
            has_num = True
            sign_pending = False
            prev = "num"
            continue
        if sign_pending:
            raise ValueError("'-' without digits")
        if ch == "-":
            if has_num or prev not in ("open", "comma"):
                raise ValueError("misplaced '-'")
            sign = -1
            sign_pending = True
        elif ch == "[":
            if prev is not None and prev not in ("open", "comma"):
                raise ValueError("'[' must start the input or follow '[' or ','")
            depth += 1
            prev = "open"
        elif ch == "]":
            if prev not in ("open", "num", "close"):
                raise ValueError("']' after ',' or before any '['")
            flush()  # flush BEFORE lowering the depth
            depth -= 1
            if depth < 0:
                raise ValueError("unbalanced ']'")
            prev = "close"
        elif ch == ",":
            if prev not in ("num", "close") or depth < 1:
                raise ValueError("',' must follow a value inside a list")
            flush()
            prev = "comma"
        else:
            raise ValueError(f"unexpected character {ch!r}")

    if sign_pending:
        raise ValueError("'-' without digits")
    if prev is None:
        raise ValueError("input must be a bracketed list")
    if depth != 0 or has_num:
        # has_num here means a bare number such as "5": depth never rose.
        raise ValueError("unbalanced '[' or a number outside any list")
    return total


def parse_nested(text: str) -> Nested:
    """Build the nested list from a string with an explicit stack.

    Uses the same flush rules as depth_sum_from_string. Validation is lighter,
    so call depth_sum_from_string first if the input may be malformed.
    """
    stack: List[Nested] = []
    root: Nested | None = None
    num, sign, has_num = 0, 1, False

    def flush() -> None:
        nonlocal num, sign, has_num
        if has_num:
            stack[-1].append(sign * num)
        num, sign, has_num = 0, 1, False

    for ch in text:
        if ch.isspace():
            continue
        if ch == "[":
            new: Nested = []
            if stack:
                stack[-1].append(new)
            else:
                root = new
            stack.append(new)
        elif ch == "]":
            flush()
            stack.pop()
        elif ch == ",":
            flush()
        elif ch == "-":
            sign = -1
        elif ch.isdigit():
            num = num * 10 + (ord(ch) - ord("0"))
            has_num = True
        else:
            raise ValueError(f"unexpected character {ch!r}")
    if root is None or stack:
        raise ValueError("malformed nested list")
    return root


def inverse_depth_sum(nested: Nested) -> int:
    """Related variant (LC 364): weight = max_depth - depth + 1.

    max_depth is the deepest level that holds an integer, so trailing empty
    lists do not change the answer. One BFS pass records each level's sum and
    whether the level held any int. Then a running prefix sum is added once
    per level up to max_depth, so an int at level k counts
    (max_depth - k + 1) times.
    """
    level_sums: List[int] = []
    level_has_int: List[bool] = []
    level = list(nested)
    while level:
        next_level: Nested = []
        s, has = 0, False
        for item in level:
            if isinstance(item, list):
                next_level.extend(item)
            else:
                s += item
                has = True
        level_sums.append(s)
        level_has_int.append(has)
        level = next_level
    max_depth = 0
    for i, has in enumerate(level_has_int):
        if has:
            max_depth = i + 1
    weighted = 0
    unweighted = 0
    for i in range(max_depth):
        unweighted += level_sums[i]
        weighted += unweighted
    return weighted
