"""b081: Valid parentheses with a wildcard.

A star may stand for "(", for ")" or for nothing.

Base problem:   checkValidString
Follow-up 1:    allValidStrings, list_valid_strings_backtracking
Follow-up 2:    iter_valid_strings
Follow-up 4:    can_be_valid_two_stacks
Variants 1-4:   shortest_valid_string, count_assignments,
                can_be_valid_multi_type, can_be_valid_stream
"""

from typing import Dict, Iterable, Iterator, List, Optional, Set, Tuple

ROUND_ALPHABET = frozenset("()*")
CLOSER_OF = {"(": ")", "[": "]", "{": "}"}
MULTI_ALPHABET = frozenset("()[]{}*")

# Inclusive range of balances, or None when no balance works.
_Interval = Optional[Tuple[int, int]]


def _check_alphabet(text: str, allowed: frozenset) -> None:
    """Raise ValueError at the first character outside the allowed set."""
    for index, char in enumerate(text):
        if char not in allowed:
            raise ValueError(f"unexpected character {char!r} at index {index}")


# ---------------------------------------------------------------------------
# Base problem
# ---------------------------------------------------------------------------

def checkValidString(s: str) -> bool:
    """Return True when some choice for every star makes s valid."""
    # The balance is the number of "(" minus the number of ")" so far.
    # [low, high] is exactly the set of balances that some choice can reach
    # without ever going below zero. O(n) time, O(1) extra space.
    _check_alphabet(s, ROUND_ALPHABET)
    low = high = 0
    for char in s:
        if char == "(":
            low += 1
            high += 1
        elif char == ")":
            low -= 1
            high -= 1
        else:  # a star is ")" at the low end and "(" at the high end
            low -= 1
            high += 1
        if high < 0:
            return False  # even the most generous choice is below zero
        low = max(low, 0)  # drop the choices that went below zero
    return low == 0


def can_be_valid_two_stacks(text: str) -> bool:
    """Follow-up 4: return the same answer as checkValidString."""
    return _stars_in_use(text) is not None


def _stars_in_use(text: str) -> Optional[Dict[int, str]]:
    """Map the index of each star that is needed to its bracket.

    Return None when no choice works. A star outside the map means nothing.
    """
    _check_alphabet(text, ROUND_ALPHABET)
    open_indices: List[int] = []
    star_indices: List[int] = []
    choice: Dict[int, str] = {}
    for index, char in enumerate(text):
        if char == "(":
            open_indices.append(index)
        elif char == "*":
            star_indices.append(index)
        elif open_indices:
            open_indices.pop()  # a real "(" is preferred over a star
        elif star_indices:
            choice[star_indices.pop()] = "("
        else:
            return None
    # Each "(" that is left needs its own star somewhere to its right.
    while open_indices:
        if not star_indices or star_indices[-1] < open_indices[-1]:
            return None
        open_indices.pop()
        choice[star_indices.pop()] = ")"
    return choice


# ---------------------------------------------------------------------------
# Follow-up: list every valid concrete string
# ---------------------------------------------------------------------------

def _finishable(text: str) -> List[_Interval]:
    """For each i, give the balances from which text[i:] can end valid.

    Entry i is an inclusive range (low, high), or None when no balance works.
    """
    result: List[_Interval] = [None] * (len(text) + 1)
    result[len(text)] = (0, 0)
    for i in range(len(text) - 1, -1, -1):
        after = result[i + 1]
        if after is None:
            break  # every earlier entry stays None too
        low, high = after
        if text[i] == "(":
            result[i] = (max(low - 1, 0), high - 1) if high > 0 else None
        elif text[i] == ")":
            result[i] = (low + 1, high + 1)
        else:
            result[i] = (max(low - 1, 0), high + 1)
    return result


def _in_range(interval: _Interval, balance: int) -> bool:
    return interval is not None and interval[0] <= balance <= interval[1]


def list_valid_strings_backtracking(text: str) -> List[str]:
    """Follow-up 1: return the same list as allValidStrings, for short texts."""
    # This is the short version for a whiteboard. Every branch that it enters
    # ends in a valid string, but equal strings can be built many times and a
    # set removes them. The recursion depth is len(text), so inputs near
    # Python's default limit of 1000 need allValidStrings.
    _check_alphabet(text, ROUND_ALPHABET)
    finish = _finishable(text)
    found: Set[str] = set()
    path: List[str] = []

    def visit(index: int, balance: int) -> None:
        if not _in_range(finish[index], balance):
            return  # the rest of the text cannot repair this balance
        if index == len(text):
            found.add("".join(path))
            return
        char = text[index]
        if char == "*":
            visit(index + 1, balance)  # the star means nothing
        if char in "(*":
            path.append("(")
            visit(index + 1, balance + 1)
            path.pop()
        if char in ")*":
            path.append(")")
            visit(index + 1, balance - 1)
            path.pop()

    visit(0, 0)
    return sorted(found)


def iter_valid_strings(text: str) -> Iterator[str]:
    """Follow-up 2: yield each distinct valid string once, in sorted order.

    The alphabet is checked when this function is called, before iteration.
    """
    _check_alphabet(text, ROUND_ALPHABET)
    return _generate_valid_strings(text)


def _generate_valid_strings(text: str) -> Iterator[str]:
    # The search builds the output one bracket at a time. For each output prefix
    # it keeps every input position that could have produced that prefix, so two
    # star choices with the same output share one branch. A position is kept
    # only when the rest of the text can still finish from it, so every branch
    # leads to an output. The search uses its own stack and has no depth limit.
    size = len(text)
    finish = _finishable(text)

    def expand(starts: Iterable[int], balance: int) -> List[int]:
        """Keep the live positions, and also skip over stars left empty.

        The starts are in increasing order, and so is the result.
        """
        reached: List[int] = []
        for position in starts:
            while ((not reached or position > reached[-1])
                   and _in_range(finish[position], balance)):
                reached.append(position)
                if position == size or text[position] != "*":
                    break
                position += 1
        return reached

    path: List[str] = []
    # Each entry holds the output length before its bracket, the bracket,
    # the balance after it and the live input positions after it.
    stack: List[Tuple[int, str, int, List[int]]] = []
    root = expand([0], 0)
    if root:
        stack.append((0, "", 0, root))
    while stack:
        depth, bracket, balance, positions = stack.pop()
        del path[depth:]
        if bracket:
            path.append(bracket)
        # The only live balance at the end of the text is zero.
        if positions[-1] == size:
            yield "".join(path)
        # Push ")" first, so that "(" is explored first and order is sorted.
        for symbol, change in ((")", -1), ("(", 1)):
            starts = [p + 1 for p in positions
                      if p < size and text[p] in (symbol, "*")]
            following = expand(starts, balance + change)
            if following:
                stack.append((len(path), symbol, balance + change, following))


def allValidStrings(s: str) -> List[str]:
    """Follow-up 1: return every distinct valid string that s can produce, in sorted order."""
    return list(iter_valid_strings(s))


# ---------------------------------------------------------------------------
# Variants
# ---------------------------------------------------------------------------

def shortest_valid_string(text: str) -> Optional[str]:
    """Variant 1: return one valid string of the smallest length, or None."""
    choice = _stars_in_use(text)
    if choice is None:
        return None
    return "".join(choice.get(index, "") if char == "*" else char
                   for index, char in enumerate(text))


def count_assignments(text: str) -> int:
    """Variant 2: return the number of choices for the stars that make text valid.

    Two different choices count twice even when they give equal strings.
    """
    # This needs O(n^2) big-integer additions and O(n) counters.
    _check_alphabet(text, ROUND_ALPHABET)
    ways = [1]  # ways[b] is the number of choices with balance b
    for char in text:
        following = [0] * (len(ways) + 1)
        for balance, count in enumerate(ways):
            if char in "(*":
                following[balance + 1] += count
            if char in ")*" and balance > 0:
                following[balance - 1] += count
            if char == "*":
                following[balance] += count
        ways = following
    return ways[0]


def can_be_valid_multi_type(text: str) -> bool:
    """Variant 3: return the answer for (), [] and {} together with stars.

    A star may be any one of the six brackets, or nothing.
    """
    # This is a dynamic program over substrings: O(n^3) time and O(n^2) space.
    _check_alphabet(text, MULTI_ALPHABET)
    size = len(text)
    # valid[i][j] answers the question for text[i:j].
    valid = [[False] * (size + 1) for _ in range(size + 1)]
    for i in range(size, -1, -1):
        valid[i][i] = True
        for j in range(i + 1, size + 1):
            if text[i] == "*" and valid[i + 1][j]:
                valid[i][j] = True  # the first star means nothing
                continue
            # Otherwise text[i] opens a pair that closes at some index k.
            valid[i][j] = any(
                _can_pair(text[i], text[k]) and valid[i + 1][k] and valid[k + 1][j]
                for k in range(i + 1, j)
            )
    return valid[0][size]


def _can_pair(left: str, right: str) -> bool:
    """Tell whether left can open a pair that right closes.

    Two stars are left out, because both of them can mean nothing instead.
    """
    if left == "*":
        return right in CLOSER_OF.values()
    return left in CLOSER_OF and right in (CLOSER_OF[left], "*")


def can_be_valid_stream(chunks: Iterable[str]) -> bool:
    """Variant 4: return the base answer for text that arrives in chunks.

    Reading stops as soon as the answer is known to be False, so a bad
    character after that point is not reported.
    """
    low = high = 0
    for chunk in chunks:
        for char in chunk:
            if char not in ROUND_ALPHABET:
                raise ValueError(f"unexpected character {char!r}")
            low += 1 if char == "(" else -1
            high += -1 if char == ")" else 1
            if high < 0:
                return False
            low = max(low, 0)
    return low == 0
