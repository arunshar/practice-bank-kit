"""g024: Best anagram selection (findBestAnagram).

The source report gave only the name and the tags (string, hashmap), so this
file implements the reconstruction stated in question.md:

* Base: given a weighted dictionary and a query word, return the best word in
  the dictionary that is a true anagram of the query (same letters, same
  counts, different word). "Best" means the highest weight, and ties go to the
  lexicographically smallest word.
* Variant A: best sub-anagram. Return the best word that can be spelled from
  the letters of a rack, using each rack letter at most once.
* Variant B: the rack may contain '?' blanks that stand for any letter.
* Variant C: the largest anagram group in a word list.

Only the Python 3 standard library is used.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from itertools import product
from typing import Dict, Iterable, List, Mapping, Optional, Tuple

# Standard English Scrabble letter values, used as the default word score.
LETTER_VALUES: Dict[str, int] = {
    **dict.fromkeys("aeilnorstu", 1),
    **dict.fromkeys("dg", 2),
    **dict.fromkeys("bcmp", 3),
    **dict.fromkeys("fhvwy", 4),
    "k": 5,
    **dict.fromkeys("jx", 8),
    **dict.fromkeys("qz", 10),
}


def normalize(word: str) -> str:
    """Lowercase a word so that 'Listen' and 'silent' compare as anagrams."""
    return word.lower()


def signature(word: str) -> str:
    """Return a canonical key shared by all anagrams of ``word``.

    Sorting the letters costs O(L log L). For lowercase a-z a 26-count tuple
    would be O(L), but the sorted string works for any alphabet.
    """
    return "".join(sorted(normalize(word)))


def _better(cand: Tuple[float, str], best: Optional[Tuple[float, str]]) -> bool:
    """Higher score wins, and on a tie the lexicographically smaller word wins."""
    if best is None:
        return True
    if cand[0] != best[0]:
        return cand[0] > best[0]
    return cand[1] < best[1]


# ---------------------------------------------------------------------------
# Base problem: best exact anagram
# ---------------------------------------------------------------------------


class AnagramIndex:
    """Precomputed signature -> best-first word list, for many queries.

    Build: O(total characters * log L + n log n). Query: O(L log L) to make the
    signature, then O(1) amortized to read the bucket (we skip at most one
    entry, the query itself).
    """

    def __init__(
        self,
        words: Iterable[str],
        weights: Optional[Mapping[str, float]] = None,
    ) -> None:
        weights = weights or {}
        best_weight: Dict[str, float] = {}
        for raw in words:
            w = normalize(raw)
            if not w:
                continue
            # Duplicate words keep their highest weight. The weight stays as
            # given, because float() would merge large integers such as 2**53
            # and 2**53 + 1, and Python compares int and float exactly.
            score = weights.get(raw, weights.get(w, 0))
            if w not in best_weight or score > best_weight[w]:
                best_weight[w] = score
        buckets: Dict[str, List[Tuple[float, str]]] = defaultdict(list)
        for w, score in best_weight.items():
            buckets[signature(w)].append((score, w))
        # Sort each bucket best-first: highest weight, then smallest word.
        self._buckets: Dict[str, List[Tuple[float, str]]] = {
            key: sorted(bucket, key=lambda t: (-t[0], t[1]))
            for key, bucket in buckets.items()
        }

    def best(self, query: str) -> Optional[str]:
        """Return the best anagram of ``query`` other than ``query`` itself."""
        q = normalize(query)
        for _score, w in self._buckets.get(signature(q), []):
            if w != q:
                return w
        return None

    def all_anagrams(self, query: str) -> List[str]:
        """Return every anagram of ``query`` other than itself, best first."""
        q = normalize(query)
        return [w for _s, w in self._buckets.get(signature(q), []) if w != q]


def find_best_anagram(
    words: Iterable[str],
    query: str,
    weights: Optional[Mapping[str, float]] = None,
) -> Optional[str]:
    """One-shot version: a single O(total characters) pass over the dictionary.

    A word qualifies when it has the same letter counts as the query and is not
    the query itself. Returns None when nothing qualifies.
    """
    weights = weights or {}
    q = normalize(query)
    q_count = Counter(q)
    best: Optional[Tuple[float, str]] = None
    for raw in words:
        w = normalize(raw)
        # Cheap length filter before building a Counter.
        if len(w) != len(q) or w == q or not w:
            continue
        if Counter(w) != q_count:
            continue
        # The weight stays exact so that very large weights one apart still differ.
        cand = (weights.get(raw, weights.get(w, 0)), w)
        if _better(cand, best):
            best = cand
    return None if best is None else best[1]


# ---------------------------------------------------------------------------
# Variant A: best sub-anagram from a rack (each letter used at most once)
# ---------------------------------------------------------------------------


def scrabble_score(word: str, values: Mapping[str, int] = LETTER_VALUES) -> int:
    """Sum of letter values. Letters missing from ``values`` score 0."""
    return sum(values.get(c, 0) for c in normalize(word))


def _fits(word_count: Counter, rack_count: Counter, blanks: int = 0) -> Tuple[bool, int]:
    """Check whether a word fits in a rack, using blanks for missing letters.

    Returns (fits, number_of_blanks_used).
    """
    deficit = 0
    for ch, need in word_count.items():
        have = rack_count.get(ch, 0)
        if need > have:
            deficit += need - have
            if deficit > blanks:
                return False, deficit
    return True, deficit


def best_subanagram(
    words: Iterable[str],
    rack: str,
    values: Mapping[str, int] = LETTER_VALUES,
) -> Optional[str]:
    """Scan version: best word spelled from a subset of the rack letters.

    Score is the Scrabble sum, ties go to the longer word, then to the
    lexicographically smaller word. Cost is O(total dictionary characters).
    """
    rack_count = Counter(normalize(rack))
    best: Optional[Tuple[Tuple[int, int], str]] = None
    for raw in words:
        w = normalize(raw)
        if not w or len(w) > len(rack):
            continue
        ok, _ = _fits(Counter(w), rack_count)
        if not ok:
            continue
        key = (scrabble_score(w, values), len(w))
        if best is None or key > best[0] or (key == best[0] and w < best[1]):
            best = (key, w)
    return None if best is None else best[1]


class SubanagramIndex:
    """Many-query version for short racks (Scrabble racks have 7 letters).

    Each query enumerates the distinct sub-multisets of the rack, which number
    at most prod(count_c + 1) <= 2^k, and looks each one up in a signature map.
    That beats scanning a 200k-word dictionary when k is small.
    """

    def __init__(self, words: Iterable[str], values: Mapping[str, int] = LETTER_VALUES) -> None:
        self._values = values
        self._best: Dict[str, Tuple[Tuple[int, int], str]] = {}
        for raw in words:
            w = normalize(raw)
            if not w:
                continue
            key = (scrabble_score(w, values), len(w))
            sig = signature(w)
            cur = self._best.get(sig)
            # Words in one bucket share letters, so the score ties and the
            # smaller word wins.
            if cur is None or key > cur[0] or (key == cur[0] and w < cur[1]):
                self._best[sig] = (key, w)

    def best(self, rack: str) -> Optional[str]:
        counts = sorted(Counter(normalize(rack)).items())
        letters = [c for c, _ in counts]
        best: Optional[Tuple[Tuple[int, int], str]] = None
        # Choose how many copies of each distinct letter to use.
        for picks in product(*(range(n + 1) for _, n in counts)):
            sig = "".join(c * k for c, k in zip(letters, picks))
            hit = self._best.get(sig) if sig else None
            if hit is None:
                continue
            if best is None or hit[0] > best[0] or (hit[0] == best[0] and hit[1] < best[1]):
                best = hit
        return None if best is None else best[1]


# ---------------------------------------------------------------------------
# Variant B: rack with '?' blanks
# ---------------------------------------------------------------------------


def best_subanagram_with_blanks(
    words: Iterable[str],
    rack: str,
    values: Mapping[str, int] = LETTER_VALUES,
    blank: str = "?",
) -> Optional[str]:
    """Best word when ``blank`` characters in the rack can stand for any letter.

    A blank scores 0, as in Scrabble. To maximize the score we spend real
    tiles first and blanks only on the deficit, so a letter covered by a blank
    loses its value. Ties go to the longer word, then the smaller word.
    """
    r = normalize(rack)
    blanks = r.count(blank)
    rack_count = Counter(c for c in r if c != blank)
    best: Optional[Tuple[Tuple[int, int], str]] = None
    for raw in words:
        w = normalize(raw)
        if not w or len(w) > len(r):
            continue
        wc = Counter(w)
        ok, _ = _fits(wc, rack_count, blanks)
        if not ok:
            continue
        # Real tiles cover min(need, have) copies of each letter.
        score = sum(values.get(ch, 0) * min(n, rack_count.get(ch, 0)) for ch, n in wc.items())
        key = (score, len(w))
        if best is None or key > best[0] or (key == best[0] and w < best[1]):
            best = (key, w)
    return None if best is None else best[1]


# ---------------------------------------------------------------------------
# Variant C: largest anagram group
# ---------------------------------------------------------------------------


def largest_anagram_group(words: Iterable[str]) -> List[str]:
    """Return the biggest set of distinct words that are anagrams of each other.

    The group comes back sorted. Ties between groups of the same size go to
    the group whose sorted first word is smallest. Empty input returns [].
    """
    groups: Dict[str, set] = defaultdict(set)
    for raw in words:
        w = normalize(raw)
        if w:
            groups[signature(w)].add(w)
    best: List[str] = []
    for members in groups.values():
        cand = sorted(members)
        if len(cand) > len(best) or (len(cand) == len(best) and best and cand[0] < best[0]):
            best = cand
    return best
