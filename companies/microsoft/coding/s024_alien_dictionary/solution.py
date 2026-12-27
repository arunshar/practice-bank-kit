"""s024: recover a character order from a word list that is already sorted.

A letter is one Python character (one code point), and no alphabet is hard-coded.
"""
from __future__ import annotations

from collections import deque
from collections.abc import Iterable
from heapq import heapify, heappop, heappush

# An edge u -> v means that letter u comes before letter v. Every function is iterative, so a
# long chain of letters cannot hit Python's recursion limit.
_Followers = dict[str, list[str]]
_Indegree = dict[str, int]


def _build_graph(
    words: Iterable[str],
) -> tuple[_Followers, _Indegree, tuple[str, str] | None]:
    """Return (followers, indegree, bad_pair) for the word list.

    bad_pair is the first neighboring pair in which a longer word stands before its own
    prefix, or None. Only the previous word is kept, so the words may come from a stream.
    """
    if isinstance(words, str):
        raise ValueError("words must be a collection of strings, not one string")
    followers: _Followers = {}
    indegree: _Indegree = {}
    seen_edges: set[tuple[str, str]] = set()
    bad_pair: tuple[str, str] | None = None
    previous: str | None = None

    for word in words:
        if not isinstance(word, str):
            raise ValueError(f"every word must be a string, got {word!r}")
        # Create the nodes before any edge, so a letter without constraints is never lost.
        for letter in word:
            if letter not in followers:
                followers[letter] = []
                indegree[letter] = 0
        if previous is not None:
            for before, after in zip(previous, word):
                if before != after:
                    # Only the first difference carries information. Count an edge once.
                    if (before, after) not in seen_edges:
                        seen_edges.add((before, after))
                        followers[before].append(after)
                        indegree[after] += 1
                    break
            else:  # No difference was found, so one word is a prefix of the other.
                if len(previous) > len(word) and bad_pair is None:
                    bad_pair = (previous, word)
        previous = word
    return followers, indegree, bad_pair


def _peel(followers: _Followers, indegree: _Indegree) -> tuple[list[str], bool]:
    """Run Kahn's algorithm and return (order, had_choice). It lowers indegree in place.

    had_choice is True when two or more letters were ready at the same moment.
    The order is shorter than the letter set exactly when the graph has a cycle.
    """
    ready = deque(letter for letter, count in indegree.items() if count == 0)
    order: list[str] = []
    had_choice = False
    while ready:
        had_choice = had_choice or len(ready) > 1
        letter = ready.popleft()
        order.append(letter)
        for follower in followers[letter]:
            indegree[follower] -= 1
            if indegree[follower] == 0:
                ready.append(follower)
    return order, had_choice


def alien_order(words: Iterable[str]) -> str:
    """Base problem: return one valid letter order, or "" when no order exists."""
    return find_order(words) or ""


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


def smallest_order(words: Iterable[str]) -> str:
    """Variant: return the valid order that is smallest by code point, or "" on failure."""
    followers, indegree, bad_pair = _build_graph(words)
    if bad_pair is not None:
        return ""
    ready = [letter for letter, count in indegree.items() if count == 0]
    heapify(ready)
    order: list[str] = []
    while ready:
        letter = heappop(ready)
        order.append(letter)
        for follower in followers[letter]:
            indegree[follower] -= 1
            if indegree[follower] == 0:
                heappush(ready, follower)
    return "".join(order) if len(order) == len(followers) else ""


def order_status(words: Iterable[str]) -> str:
    """Variant: return "none", "unique" or "many" for the number of valid orders."""
    followers, indegree, bad_pair = _build_graph(words)
    if bad_pair is not None:
        return "none"
    order, had_choice = _peel(followers, indegree)
    if len(order) < len(followers):
        return "none"
    return "many" if had_choice else "unique"


def find_conflict(words: Iterable[str]) -> tuple[str, list[str]] | None:
    """Variant: explain a failure, or return None when a valid order exists.

    ("prefix", [longer, shorter]) names the first neighboring pair in which the longer
    word stands directly before its own prefix.
    ("cycle", letters) lists letters where each one must come before the next one, and the
    last one must come before the first one. A prefix conflict is reported first.
    """
    followers, indegree, bad_pair = _build_graph(words)
    if bad_pair is not None:
        return "prefix", list(bad_pair)
    _peel(followers, indegree)
    stuck = {letter for letter, count in indegree.items() if count > 0}
    if not stuck:
        return None
    # A stuck letter was never taken out, so all of its followers are stuck as well.
    # Each stuck letter still has a stuck letter before it, so a backward walk must repeat.
    earlier = {
        follower: letter
        for letter in indegree
        if letter in stuck
        for follower in followers[letter]
    }
    letter = next(name for name in indegree if name in stuck)
    path: list[str] = []
    position: dict[str, int] = {}
    while letter not in position:
        position[letter] = len(path)
        path.append(letter)
        letter = earlier[letter]
    return "cycle", path[position[letter]:][::-1]


def is_sorted_under(words: Iterable[str], order: str) -> bool:
    """Variant: check whether the words are sorted under a known letter order.

    ValueError is raised when the order repeats a letter or lacks a letter that a word uses.
    """
    rank = {letter: index for index, letter in enumerate(order)}
    if len(rank) != len(order):
        raise ValueError("the order repeats a letter")
    followers, _, bad_pair = _build_graph(words)
    missing = [letter for letter in followers if letter not in rank]
    if missing:
        raise ValueError(f"the order lacks these letters: {missing!r}")
    return bad_pair is None and all(
        rank[letter] < rank[follower]
        for letter, later in followers.items()
        for follower in later
    )


def find_order(words: Iterable[str]) -> str | None:
    """Return one valid letter order, or None when no order exists.

    None keeps a failure apart from the empty order of an input that has no letters.
    """
    followers, indegree, bad_pair = _build_graph(words)
    if bad_pair is not None:
        return None
    order, _ = _peel(followers, indegree)
    return "".join(order) if len(order) == len(followers) else None
