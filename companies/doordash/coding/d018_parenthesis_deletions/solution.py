"""d018: fewest deletions that leave a valid parentheses string."""

from typing import Dict, Iterable, List


def min_deletions(text: str) -> int:
    """Return the smallest number of characters to delete so that text is valid.

    text may hold only "(" and ")". Raise ValueError for any other character.
    """
    waiting_opens = 0  # opens seen so far that no close has used yet
    deletions = 0
    for position, char in enumerate(text):
        if char == "(":
            waiting_opens += 1
        elif char == ")":
            if waiting_opens > 0:
                waiting_opens -= 1
            else:
                deletions += 1  # nothing earlier can pair with this close
        else:
            raise ValueError(f"unexpected character {char!r} at position {position}")
    return deletions + waiting_opens


def positions_to_delete(text: str) -> List[int]:
    """Return a smallest set of positions to delete so that text is valid.

    Positions count from 0 and come back in increasing order. When several
    smallest sets exist, the deleted "(" are as early as possible and the
    deleted ")" are as late as possible. Raise ValueError for any character
    other than "(" and ")".
    """
    stray_closes: List[int] = []
    waiting_opens: List[int] = []  # a stack, so its positions are increasing
    for position, char in enumerate(text):
        if char == "(":
            waiting_opens.append(position)
        elif char == ")":
            if waiting_opens:
                waiting_opens.pop()
            else:
                stray_closes.append(position)
        else:
            raise ValueError(f"unexpected character {char!r} at position {position}")
    # A stray close is found only when no open is waiting. Every open still
    # waiting at the end therefore comes later, and no sort is needed.
    return stray_closes + waiting_opens


def remove_positions(text: str, positions: Iterable[int]) -> str:
    """Return text without the characters at the given positions.

    Positions may come in any order. Raise ValueError for a position that is
    negative, past the end, or repeated.
    """
    doomed = set()
    for position in positions:
        if not 0 <= position < len(text):
            raise ValueError(f"position {position} is outside the string")
        if position in doomed:
            raise ValueError(f"position {position} is repeated")
        doomed.add(position)
    return "".join(char for i, char in enumerate(text) if i not in doomed)


def min_deletions_mixed(text: str) -> int:
    """Return the smallest number of deletions for text made of "()[]{}".

    A pair must use the same kind of bracket, and pairs may not cross.
    Raise ValueError for any other character.
    """
    closer_of: Dict[str, str] = {"(": ")", "[": "]", "{": "}"}
    allowed = set(closer_of) | set(closer_of.values())
    for position, char in enumerate(text):
        if char not in allowed:
            raise ValueError(f"unexpected character {char!r} at position {position}")

    n = len(text)
    # best[i][j] is the answer for the slice text[i:j]. Empty slices cost 0.
    best = [[0] * (n + 1) for _ in range(n + 1)]
    for start in range(n - 1, -1, -1):
        wanted = closer_of.get(text[start])  # None when text[start] is a closer
        for end in range(start + 1, n + 1):
            # Choice 1: delete text[start].
            cost = 1 + best[start + 1][end]
            # Choice 2: keep it and pair it with a closer at position mate.
            if wanted is not None:
                for mate in range(start + 1, end):
                    if text[mate] == wanted:
                        cost = min(cost, best[start + 1][mate] + best[mate + 1][end])
            best[start][end] = cost
    return best[0][n]
