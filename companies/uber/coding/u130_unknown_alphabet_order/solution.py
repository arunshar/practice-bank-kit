"""u130: the letter order of an unknown alphabet, from a sorted word list.

A graph edge u -> v means that letter u comes before letter v.
A letter is one Python character (one code point), and no alphabet is hard-coded.
Every function is iterative, so a long chain of letters cannot hit Python's recursion limit.
"""
from __future__ import annotations

from collections import deque
from collections.abc import Iterable, Iterator
from heapq import heapify, heappop, heappush

_Followers = dict[str, list[str]]
_Indegree = dict[str, int]


def _checked(words: Iterable[str]) -> Iterator[str]:
    """Yield the words one by one. Raise ValueError for an input that is not a word list."""
    if isinstance(words, str):
        raise ValueError("words must be a collection of strings, not one string")
    for word in words:
        if not isinstance(word, str):
            raise ValueError(f"every word must be a string, got {word!r}")
        yield word


def _build_graph(
    words: Iterable[str],
) -> tuple[_Followers, _Indegree, tuple[str, str] | None]:
    """Return (followers, indegree, bad_pair) for the word list.

    bad_pair is the first neighboring pair in which a longer word stands before its own
    prefix, or None. Only the previous word is kept, so the words may come from a stream.
    """
    followers: _Followers = {}
    indegree: _Indegree = {}
    seen_edges: set[tuple[str, str]] = set()
    bad_pair: tuple[str, str] | None = None
    previous: str | None = None

    for word in _checked(words):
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


def find_order(words: Iterable[str]) -> str | None:
    """Return one valid letter order, or None when no order exists.

    None keeps a failure apart from the empty order of an input that has no letters.
    """
    followers, indegree, bad_pair = _build_graph(words)
    if bad_pair is not None:
        return None
    order, _ = _peel(followers, indegree)
    return "".join(order) if len(order) == len(followers) else None


def alien_order(words: Iterable[str]) -> str:
    """Base problem: return one valid letter order, or "" when no order exists."""
    return find_order(words) or ""


def alien_order_alternative(words: Iterable[str]) -> str:
    """Variant: return one valid letter order, or "" when no order exists.

    The result may differ from alien_order when several orders are valid.
    """
    followers, _, bad_pair = _build_graph(words)
    if bad_pair is not None:
        return ""
    active: set[str] = set()  # Letters on the current path.
    done: set[str] = set()
    finished: list[str] = []
    for root in followers:
        if root in done:
            continue
        active.add(root)
        stack = [(root, iter(followers[root]))]
        while stack:
            letter, remaining = stack[-1]
            for follower in remaining:  # Resumes where this letter stopped last time.
                if follower in active:
                    return ""  # The path came back to one of its own letters.
                if follower not in done:
                    active.add(follower)
                    stack.append((follower, iter(followers[follower])))
                    break
            else:
                # Everything after this letter is finished, so the letter is next.
                stack.pop()
                active.remove(letter)
                done.add(letter)
                finished.append(letter)
    return "".join(reversed(finished))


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


def is_alien_sorted(words: Iterable[str], order: str) -> bool:
    """Variant: return whether the words are sorted under a known letter order.

    Raise ValueError when order repeats a letter or lacks a letter that some word uses.
    """
    rank = {letter: index for index, letter in enumerate(order)}
    if len(rank) != len(order):
        raise ValueError("the order repeats a letter")
    in_order = True
    previous: list[int] = []
    for word in _checked(words):
        missing = [letter for letter in word if letter not in rank]
        if missing:
            raise ValueError(f"the order lacks these letters: {missing!r}")
        ranks = [rank[letter] for letter in word]
        # Python compares lists at the first difference and puts a strict prefix first.
        if previous > ranks:
            in_order = False
        previous = ranks
    return in_order
