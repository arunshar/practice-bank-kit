"""Letter order of an unknown alphabet: base problem and three variants."""

from collections import deque
from heapq import heapify, heappop, heappush
from typing import Optional, Sequence


def _check_words(words: Sequence[str]) -> None:
    """Raise ValueError unless words is a list or tuple of strings."""
    if not isinstance(words, (list, tuple)):
        raise ValueError("words must be a list or tuple of strings")
    if not all(isinstance(word, str) for word in words):
        raise ValueError("every word must be a string")


def _build_graph(words: Sequence[str]) -> Optional[dict[str, set[str]]]:
    """Map each letter to the letters that must come later.

    Return None when a word stands before its own proper prefix.
    """
    # Every letter becomes a node, even one that no comparison mentions.
    later: dict[str, set[str]] = {ch: set() for word in words for ch in word}
    for first, second in zip(words, words[1:]):
        for a, b in zip(first, second):
            if a != b:
                later[a].add(b)
                break  # Letters after the first difference prove nothing.
        else:
            # No difference was found, so one word is a prefix of the other.
            if len(first) > len(second):
                return None
    return later


def _count_earlier(later: dict[str, set[str]]) -> dict[str, int]:
    """Count, for each letter, the distinct letters directly before it."""
    earlier = dict.fromkeys(later, 0)
    for followers in later.values():
        for ch in followers:
            earlier[ch] += 1
    return earlier


def letter_order(words: Sequence[str]) -> str:
    """Return the letters of words in an order that makes the list sorted.

    Each letter that appears is in the result exactly once. Any valid order
    may be returned. Return "" when no order works or there are no letters.
    Raise ValueError unless words is a list or tuple of strings.
    """
    _check_words(words)
    later = _build_graph(words)
    if later is None:
        return ""
    earlier = _count_earlier(later)
    ready = deque(ch for ch, count in earlier.items() if count == 0)
    result: list[str] = []
    while ready:
        letter = ready.popleft()
        result.append(letter)
        for follower in later[letter]:
            earlier[follower] -= 1
            if earlier[follower] == 0:
                ready.append(follower)
    # Letters on a cycle never become ready, so the result is then too short.
    return "".join(result) if len(result) == len(later) else ""


def smallest_letter_order(words: Sequence[str]) -> str:
    """Return the valid letter order that is smallest as a Python string.

    Return "" when no order works or there are no letters.
    Raise ValueError unless words is a list or tuple of strings.
    """
    _check_words(words)
    later = _build_graph(words)
    if later is None:
        return ""
    earlier = _count_earlier(later)
    ready = [ch for ch, count in earlier.items() if count == 0]
    heapify(ready)
    result: list[str] = []
    while ready:
        letter = heappop(ready)
        result.append(letter)
        for follower in later[letter]:
            earlier[follower] -= 1
            if earlier[follower] == 0:
                heappush(ready, follower)
    return "".join(result) if len(result) == len(later) else ""


def has_unique_order(words: Sequence[str]) -> bool:
    """Return True when exactly one letter order makes the list sorted.

    Return False when no order works or when several orders work.
    A list without any letters has one order, the empty one.
    Raise ValueError unless words is a list or tuple of strings.
    """
    _check_words(words)
    order = letter_order(words)
    later = _build_graph(words)
    if later is None or len(order) != len(later):
        return False
    # Two neighbors without a direct rule could swap places.
    return all(b in later[a] for a, b in zip(order, order[1:]))


def is_sorted_by(words: Sequence[str], order: str) -> bool:
    """Return whether words is in dictionary order for the alphabet order.

    The string order lists the letters from first to last.
    Raise ValueError when words is not a list or tuple of strings, when order
    is not a string, when order repeats a letter, or when a word uses a letter
    that order does not contain.
    """
    _check_words(words)
    if not isinstance(order, str):
        raise ValueError("order must be a string")
    rank = {ch: position for position, ch in enumerate(order)}
    if len(rank) != len(order):
        raise ValueError("order must not repeat a letter")
    if any(ch not in rank for word in words for ch in word):
        raise ValueError("order must contain every letter in the words")
    for first, second in zip(words, words[1:]):
        for a, b in zip(first, second):
            if a != b:
                if rank[a] > rank[b]:
                    return False
                break
        else:
            if len(first) > len(second):
                return False
    return True
