"""s064: longest run of one letter after at most k replacements, plus variants."""

from collections import Counter, defaultdict, deque
from typing import DefaultDict, Deque, Dict, Sequence, Tuple


def _check_count(name: str, value: int) -> None:
    """Reject negatives, bools and non-integers."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{name} must be a non-negative integer")


def _check_char(char: str) -> None:
    if not isinstance(char, str) or len(char) != 1:
        raise ValueError("expected exactly one character")


def _slide(s: str, k: int) -> Tuple[int, int, int]:
    """Return (start, length, top) for the leftmost longest valid block.

    top is the largest count of one letter seen in any valid window. It is never
    lowered, because a smaller count cannot give a longer block.
    """
    counts: DefaultDict[str, int] = defaultdict(int)
    left = top = start = length = 0
    for right, char in enumerate(s):
        counts[char] += 1
        top = max(top, counts[char])
        if right - left + 1 - top > k:
            # Too many letters to change, so move the window without shrinking it.
            counts[s[left]] -= 1
            left += 1
        if right - left + 1 > length:  # strict, so the leftmost block wins a tie
            start, length = left, right - left + 1
    return start, length, top


def longest_run_after_replacements(s: str, k: int) -> int:
    """Base problem: length of the longest block that can become one letter."""
    _check_count("k", k)
    return _slide(s, k)[1]


def longest_run_simple(s: str, k: int) -> int:
    """Same result as longest_run_after_replacements. It may be slow on long text."""
    _check_count("k", k)
    best = 0
    for start in range(len(s)):
        # Extend the block one letter at a time and keep its counts up to date.
        counts: DefaultDict[str, int] = defaultdict(int)
        top = 0
        for end in range(start, len(s)):
            counts[s[end]] += 1
            top = max(top, counts[s[end]])
            size = end - start + 1
            if size - top <= k:
                best = max(best, size)
    return best


def longest_run_block(s: str, k: int) -> Tuple[int, int, str]:
    """Variant 1: (start, length, letter) of the leftmost longest block."""
    _check_count("k", k)
    start, length, _ = _slide(s, k)
    if length == 0:
        return 0, 0, ""
    counts = Counter(s[start:start + length])
    # Counter keeps first-seen order and max keeps the first maximum, so a tie
    # goes to the letter that appears first in the block.
    return start, length, max(counts, key=lambda letter: counts[letter])


def longest_run_of_letter(s: str, letter: str, k: int) -> int:
    """Variant 2: the run must consist of the given letter."""
    _check_char(letter)
    _check_count("k", k)
    left = others = best = 0
    for right, char in enumerate(s):
        others += char != letter
        while others > k:
            others -= s[left] != letter
            left += 1
        best = max(best, right - left + 1)
    return best


def min_replacements(s: str, length: int) -> int:
    """Variant 3: fewest replacements that create a run of `length` letters."""
    _check_count("length", length)
    if length > len(s):
        raise ValueError("length must not exceed len(s)")
    counts: DefaultDict[str, int] = defaultdict(int)
    top = 0  # largest count of one letter in any window of at most `length`
    for right, char in enumerate(s):
        if right >= length:
            counts[s[right - length]] -= 1
        counts[char] += 1
        top = max(top, counts[char])
    # With length 0 every letter leaves before it enters, so top stays 0.
    return length - top


def longest_run_with_costs(s: str, costs: Sequence[int], budget: int) -> int:
    """Variant 4: changing position i costs costs[i]. Return the longest length within budget."""
    _check_count("budget", budget)
    if len(costs) != len(s):
        raise ValueError("costs must have one entry per character")
    for cost in costs:
        _check_count("cost", cost)
    best = 0
    for letter in set(s):
        left = spent = 0
        for right, char in enumerate(s):
            if char != letter:
                spent += costs[right]
            while spent > budget:
                if s[left] != letter:
                    spent -= costs[left]
                left += 1
            best = max(best, right - left + 1)
    return best


def longest_run_after_deletions(s: str, k: int) -> int:
    """Variant 5: delete at most k characters, then take the longest run."""
    _check_count("k", k)
    return _slide(s, k)[2]


class RunStream:
    """Variant 6: push(char) returns the best length for the text so far."""

    # For each letter seen, keep the last k + 1 positions that hold another
    # character. The oldest of them blocks the longest block of that letter.

    def __init__(self, k: int) -> None:
        _check_count("k", k)
        self._k = k
        self._size = 0
        self._best = 0
        self._others: Dict[str, Deque[int]] = {}

    def push(self, char: str) -> int:
        """Add one character and return the best length so far."""
        _check_char(char)
        now = self._size
        if char not in self._others:
            # Every earlier position holds a different character.
            recent = range(max(0, now - self._k - 1), now)
            self._others[char] = deque(recent)
        for letter, others in self._others.items():
            if letter != char:
                others.append(now)
                if len(others) > self._k + 1:
                    others.popleft()
            start = others[0] + 1 if len(others) == self._k + 1 else 0
            self._best = max(self._best, now - start + 1)
        self._size += 1
        return self._best
