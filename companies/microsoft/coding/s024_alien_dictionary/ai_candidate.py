"""s024: recover the letter order of an unknown alphabet from a sorted word list.

Neighboring words are turned into a directed graph of letters, where an edge u -> v means
that u comes before v. A topological sort of that graph gives the alphabet. The variants
share the same graph builder, and every function runs without recursion.
"""
from __future__ import annotations

import heapq
from collections import deque
from collections.abc import Iterable

_Followers = dict[str, list[str]]
_Indegree = dict[str, int]


def _build_graph(
    words: Iterable[str],
) -> tuple[_Followers, _Indegree, tuple[str, str] | None]:
    """Return (followers, indegree, bad_pair) for the word list.

    bad_pair is the first neighboring pair in which a longer word stands before its own
    prefix, or None when there is no such pair.
    """
    if isinstance(words, str):
        raise ValueError("words must be a collection of strings, not a single string")

    followers: _Followers = {}
    indegree: _Indegree = {}
    edges: set[tuple[str, str]] = set()
    bad_pair: tuple[str, str] | None = None
    previous: str | None = None

    for word in words:
        if not isinstance(word, str):
            raise ValueError(f"expected a string, got {word!r}")
        for letter in word:
            followers.setdefault(letter, [])
            indegree.setdefault(letter, 0)

        if previous is not None:
            edge = next(((a, b) for a, b in zip(previous, word) if a != b), None)
            if edge is None:
                if bad_pair is None and len(previous) > len(word):
                    bad_pair = (previous, word)
            elif edge not in edges:
                edges.add(edge)
                before, after = edge
                followers[before].append(after)
                indegree[after] += 1
        previous = word

    return followers, indegree, bad_pair


def _topological_sort(followers: _Followers, indegree: _Indegree) -> tuple[list[str], bool]:
    """Run Kahn's algorithm and return (order, had_choice). indegree is updated in place.

    had_choice tells whether several letters were available at the same step. When the
    graph has a cycle, the order is shorter than the number of letters.
    """
    ready = deque(letter for letter, count in indegree.items() if count == 0)
    order: list[str] = []
    had_choice = False
    while ready:
        letter = ready.popleft()
        if len(ready) > 1:
            had_choice = True
        order.append(letter)
        for follower in followers[letter]:
            indegree[follower] -= 1
            if indegree[follower] == 0:
                ready.append(follower)
    return order, had_choice


def find_order(words: Iterable[str]) -> str | None:
    """Return one valid letter order, or None when no order exists."""
    followers, indegree, bad_pair = _build_graph(words)
    if bad_pair is not None:
        return None
    order, _ = _topological_sort(followers, indegree)
    if len(order) < len(followers):
        return None
    return "".join(order)


def alien_order(words: Iterable[str]) -> str:
    """Return one valid letter order, or "" when no order exists."""
    order = find_order(words)
    return "" if order is None else order


def smallest_order(words: Iterable[str]) -> str:
    """Return the valid order that is smallest by code point, or "" when none exists."""
    followers, indegree, bad_pair = _build_graph(words)
    if bad_pair is not None:
        return ""
    ready = sorted(letter for letter, count in indegree.items() if count == 0)
    order: list[str] = []
    while ready:
        letter = heapq.heappop(ready)
        order.append(letter)
        for follower in followers[letter]:
            indegree[follower] -= 1
            if indegree[follower] == 0:
                ready.append(follower)
    return "".join(order) if len(order) == len(followers) else ""


def order_status(words: Iterable[str]) -> str:
    """Return "none", "unique" or "many" for the number of valid orders."""
    followers, indegree, bad_pair = _build_graph(words)
    if bad_pair is not None:
        return "none"
    order, had_choice = _topological_sort(followers, indegree)
    if len(order) < len(followers):
        return "none"
    return "many" if had_choice else "unique"


def find_conflict(words: Iterable[str]) -> tuple[str, list[str]] | None:
    """Explain why no order exists, or return None when one does.

    ("prefix", [longer, shorter]) names the first word that stands directly before its own
    prefix. ("cycle", letters) lists letters in which each one must come before the next
    one, and the last one must come before the first. A prefix conflict is reported first.
    """
    followers, indegree, bad_pair = _build_graph(words)
    if bad_pair is not None:
        return "prefix", list(bad_pair)

    _topological_sort(followers, indegree)
    remaining = [letter for letter, count in indegree.items() if count > 0]
    if not remaining:
        return None

    predecessor: dict[str, str] = {}
    for letter in remaining:
        for follower in followers[letter]:
            predecessor[follower] = letter

    path: list[str] = []
    position: dict[str, int] = {}
    current = remaining[0]
    while current not in position:
        position[current] = len(path)
        path.append(current)
        current = predecessor[current]
    cycle = path[position[current]:]
    cycle.reverse()
    return "cycle", cycle


def is_sorted_under(words: Iterable[str], order: str) -> bool:
    """Return whether the words are sorted under a known letter order.

    ValueError is raised when the order repeats a letter or lacks a letter that a word uses.
    """
    rank = {letter: index for index, letter in enumerate(order)}
    if len(rank) != len(order):
        raise ValueError("the order repeats a letter")

    followers, _, bad_pair = _build_graph(words)
    if bad_pair is not None:
        return False

    missing = [letter for letter in followers if letter not in rank]
    if missing:
        raise ValueError(f"the order lacks these letters: {missing!r}")

    return all(
        rank[before] < rank[after]
        for before, later in followers.items()
        for after in later
    )


def is_valid_answer(words: Iterable[str], order: str) -> bool:
    """Variant: return whether order is a right answer for a list that can be sorted.

    True means that order holds every letter of the words exactly once and that the words
    are sorted under it. ValueError is raised when order is not a string.
    """
    if isinstance(words, str):
        raise ValueError("words must be a collection of strings, not one string")
    if not isinstance(order, str):
        raise ValueError("order must be a string")
    # This check shares no code with the solver, so it cannot repeat the solver's mistakes.
    rank = {letter: index for index, letter in enumerate(order)}
    valid = len(rank) == len(order)
    used: set[str] = set()
    previous: list[int] = []  # The empty word is a correct neighbor for any first word.
    for word in words:
        if not isinstance(word, str):
            raise ValueError(f"every word must be a string, got {word!r}")
        used.update(word)
        # Python compares lists position by position, and a shorter prefix comes first.
        current = [rank.get(letter, -1) for letter in word]
        valid = valid and previous <= current
        previous = current
    return valid and used == set(rank)
