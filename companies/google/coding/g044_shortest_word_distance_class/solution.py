"""g044: Shortest Word Distance (LC 243 family) plus a word-utility class.

Standard library only. Every function returns -1 when no valid pair exists.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Dict, List, Sequence


def shortest_distance(words: Sequence[str], word1: str, word2: str) -> int:
    """Base problem and same-word variant in one pass.

    Keep the last index seen for each target. When the targets differ, every
    new hit on one target is compared with the latest hit on the other one.
    When the targets are equal, each hit is compared with the previous hit.
    Time O(n), space O(1).
    """
    best = -1
    if word1 == word2:
        prev = -1
        for i, w in enumerate(words):
            if w == word1:
                if prev != -1 and (best == -1 or i - prev < best):
                    best = i - prev
                prev = i
        return best

    last1 = last2 = -1
    for i, w in enumerate(words):
        if w == word1:
            last1 = i
        elif w == word2:
            last2 = i
        else:
            continue
        if last1 != -1 and last2 != -1:
            d = abs(last1 - last2)
            if best == -1 or d < best:
                best = d
    return best


def merge_min_gap(a: Sequence[int], b: Sequence[int]) -> int:
    """Smallest |x - y| for x in a, y in b. Both lists must be sorted.

    Two pointers: always advance the pointer at the smaller value, because
    that element cannot pair better with anything further right.
    Time O(len(a) + len(b)).
    """
    if not a or not b:
        return -1
    i = j = 0
    best = abs(a[0] - b[0])
    while i < len(a) and j < len(b):
        d = abs(a[i] - b[j])
        if d < best:
            best = d
            if best == 0:
                break
        if a[i] < b[j]:
            i += 1
        else:
            j += 1
    return best


def is_anagram(a: str, b: str) -> bool:
    """True when a and b hold the same characters with the same counts."""
    return len(a) == len(b) and Counter(a) == Counter(b)


class WordDistance:
    """Many-queries variant (LC 244 style).

    Preprocess word -> sorted list of positions once in O(n). A query for
    (w1, w2) then costs O(k1 + k2), where k is the occurrence count.
    Results are cached per unordered pair, and the cache is cleared on add.
    """

    def __init__(self, words: Sequence[str]) -> None:
        self._words: List[str] = list(words)
        self._pos: Dict[str, List[int]] = defaultdict(list)
        for i, w in enumerate(self._words):
            self._pos[w].append(i)
        self._cache: Dict[tuple, int] = {}

    def add(self, word: str) -> None:
        """Append a word. Positions stay sorted because the index only grows."""
        self._pos[word].append(len(self._words))
        self._words.append(word)
        self._cache.clear()

    def shortest(self, word1: str, word2: str) -> int:
        key = (word1, word2) if word1 <= word2 else (word2, word1)
        if key in self._cache:
            return self._cache[key]
        p1 = self._pos.get(word1, [])
        if word1 == word2:
            # Same word: adjacent occurrences give the smallest gap.
            ans = min((p1[k + 1] - p1[k] for k in range(len(p1) - 1)), default=-1)
        else:
            ans = merge_min_gap(p1, self._pos.get(word2, []))
        self._cache[key] = ans
        return ans


class WordUtility(WordDistance):
    """Follow-up class bundling several word utilities over one word list."""

    def shortest_distance(self, word1: str, word2: str) -> int:
        return self.shortest(word1, word2)

    @staticmethod
    def is_anagram(a: str, b: str) -> bool:
        return is_anagram(a, b)

    def frequency(self, word: str) -> int:
        return len(self._pos.get(word, []))

    def anagram_groups(self) -> List[List[str]]:
        """Group distinct stored words by sorted-letter signature.

        Groups keep first-appearance order, and words inside a group keep
        first-appearance order too. Time O(n * L log L).
        """
        groups: Dict[str, List[str]] = {}
        seen = set()
        for w in self._words:
            if w in seen:
                continue
            seen.add(w)
            groups.setdefault("".join(sorted(w)), []).append(w)
        return list(groups.values())
