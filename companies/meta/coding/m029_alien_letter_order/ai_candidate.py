"""Recover the letter order of an unknown alphabet from a sorted word list.

Each pair of neighboring words gives at most one rule of the form "a comes
before b". The rules form a directed graph over the letters, and a topological
sort of that graph (Kahn's algorithm) gives a valid alphabet.
"""

from collections import deque
from typing import Optional, Sequence

Graph = dict[str, set[str]]


def _check_words(words: Sequence[str]) -> None:
    """Raise ValueError unless words is a list or tuple of strings."""
    if not isinstance(words, (list, tuple)):
        raise ValueError("words must be a list or tuple of strings")
    if not all(isinstance(word, str) for word in words):
        raise ValueError("every word must be a string")


def _build_graph(words: Sequence[str]) -> Optional[tuple[Graph, dict[str, int]]]:
    """Return the followers of each letter and the in-degree of each letter.

    Return None when a word stands before its own proper prefix.
    """
    followers: Graph = {ch: set() for word in words for ch in word}
    in_degree = dict.fromkeys(followers, 0)
    for first, second in zip(words, words[1:]):
        for a, b in zip(first, second):
            if a != b:
                followers[a].add(b)
                in_degree[b] += 1
                break
        else:
            if len(first) > len(second):
                return None
    return followers, in_degree


def letter_order(words: Sequence[str]) -> str:
    """Return the letters of words in an order that makes the list sorted.

    Any valid order may be returned. Return "" when no order works or when
    there are no letters. Raise ValueError for a bad input type.
    """
    _check_words(words)
    graph = _build_graph(words)
    if graph is None:
        return ""
    followers, in_degree = graph
    ready = deque(ch for ch, degree in in_degree.items() if degree == 0)
    result: list[str] = []
    while ready:
        letter = ready.popleft()
        result.append(letter)
        for follower in followers[letter]:
            in_degree[follower] -= 1
            if in_degree[follower] == 0:
                ready.append(follower)
    return "".join(result) if len(result) == len(followers) else ""


def smallest_letter_order(words: Sequence[str]) -> str:
    """Return the valid letter order that is smallest in string comparison.

    Letters are visited in sorted order at every step of the traversal.
    Return "" when no order works or when there are no letters. Raise
    ValueError for a bad input type.
    """
    _check_words(words)
    graph = _build_graph(words)
    if graph is None:
        return ""
    followers, in_degree = graph
    ready = deque(sorted(ch for ch, degree in in_degree.items() if degree == 0))
    result: list[str] = []
    while ready:
        letter = ready.popleft()
        result.append(letter)
        for follower in sorted(followers[letter]):
            in_degree[follower] -= 1
            if in_degree[follower] == 0:
                ready.append(follower)
    return "".join(result) if len(result) == len(followers) else ""


def has_unique_order(words: Sequence[str]) -> bool:
    """Return True when exactly one letter order makes the list sorted.

    The order is unique when every two neighboring letters in it are linked by
    a direct rule. A list without letters has one order, the empty one. Raise
    ValueError for a bad input type.
    """
    _check_words(words)
    graph = _build_graph(words)
    if graph is None:
        return False
    followers, _ = graph
    order = letter_order(words)
    if len(order) != len(followers):
        return False
    return all(b in followers[a] for a, b in zip(order, order[1:]))


def is_sorted_by(words: Sequence[str], order: str) -> bool:
    """Return whether words is in dictionary order for the alphabet order.

    The string order lists the letters from first to last. Extra letters are
    allowed. Raise ValueError for a bad input type, for a repeated letter in
    order, or for a letter in words that order does not contain.
    """
    _check_words(words)
    if not isinstance(order, str):
        raise ValueError("order must be a string")
    rank = {ch: position for position, ch in enumerate(order)}
    if len(rank) != len(order):
        raise ValueError("order must not repeat a letter")
    in_order = True
    for first, second in zip(words, words[1:]):
        for a, b in zip(first, second):
            if a not in rank or b not in rank:
                raise ValueError("order must contain every letter in the words")
            if a != b:
                if rank[a] > rank[b]:
                    in_order = False
                break
        else:
            if len(first) > len(second):
                in_order = False
    return in_order


def letter_order_alternative(words: Sequence[str]) -> str:
    """Return a valid letter order, found with a depth-first search.

    The contract is the one of letter_order. A letter is finished after all
    its followers, so the reversed finishing order is a valid alphabet.
    """
    _check_words(words)
    graph = _build_graph(words)
    if graph is None:
        return ""
    followers, _ = graph
    on_path: set[str] = set()
    done: set[str] = set()
    finished: list[str] = []
    for start in followers:
        if start in done:
            continue
        on_path.add(start)
        stack = [(start, iter(followers[start]))]
        while stack:
            letter, remaining = stack[-1]
            for follower in remaining:
                if follower in on_path:
                    return ""
                if follower not in done:
                    on_path.add(follower)
                    stack.append((follower, iter(followers[follower])))
                    break
            else:
                stack.pop()
                on_path.remove(letter)
                done.add(letter)
                finished.append(letter)
    return "".join(reversed(finished))


def all_letter_orders(words: Sequence[str]) -> list[str]:
    """Return every valid letter order, in ascending string order.

    Return an empty list when no order works. A list without letters has one
    order, the empty one. Raise ValueError for a bad input type.
    """
    _check_words(words)
    graph = _build_graph(words)
    if graph is None:
        return []
    followers, in_degree = graph
    if len(letter_order(words)) != len(followers):
        return []
    orders: list[str] = []
    prefix: list[str] = []
    ready = sorted(ch for ch, degree in in_degree.items() if degree == 0)
    levels = [(ready, iter(ready))]
    while levels:
        if len(prefix) == len(followers):
            orders.append("".join(prefix))
        ready, remaining = levels[-1]
        letter = next(remaining, None)
        if letter is None:
            levels.pop()
            if prefix:
                for follower in followers[prefix.pop()]:
                    in_degree[follower] += 1
            continue
        prefix.append(letter)
        next_ready = [ch for ch in ready if ch != letter]
        for follower in followers[letter]:
            in_degree[follower] -= 1
            if in_degree[follower] == 0:
                next_ready.append(follower)
        next_ready.sort()
        levels.append((next_ready, iter(next_ready)))
    return orders
