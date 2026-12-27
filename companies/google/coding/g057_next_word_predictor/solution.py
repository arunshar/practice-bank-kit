"""g057: Next-word predictor with O(1) prediction.

The predictor counts adjacent word pairs and keeps the best follower for every
predecessor word up to date during process(). predict() is then one dict lookup.
"""

from __future__ import annotations

import heapq
import re
from collections import defaultdict
from typing import Dict, List, Optional, Sequence, Tuple

TIE_LEXICOGRAPHIC = "lexicographic"
TIE_KEEP_LEADER = "keep_leader"


class WordPredictor:
    """Bigram counter that answers predict(word) in expected O(1) time.

    tie_rule:
        "lexicographic" (base problem): ties go to the smallest follower.
        "keep_leader" (variant 1): the current leader stays on a tie, so the
            answer is the follower that first reached the top count.
    join_sequences:
        False (base problem): each process() call is a separate sequence.
        True (variant 2): the last word of one call pairs with the first word
            of the next call.
    """

    def __init__(self, tie_rule: str = TIE_LEXICOGRAPHIC, join_sequences: bool = False) -> None:
        if tie_rule not in (TIE_LEXICOGRAPHIC, TIE_KEEP_LEADER):
            raise ValueError(f"unknown tie_rule: {tie_rule}")
        self.tie_rule = tie_rule
        self.join_sequences = join_sequences
        # counts[word][follower] = number of times follower came right after word.
        self.counts: Dict[str, Dict[str, int]] = defaultdict(dict)
        # best[word] = (follower, count) for the current leader.
        self.best: Dict[str, Tuple[str, int]] = {}
        self._last_word: Optional[str] = None

    def _add_pair(self, word: str, nxt: str) -> None:
        followers = self.counts[word]
        c = followers.get(nxt, 0) + 1
        followers[nxt] = c
        leader = self.best.get(word)
        # Counts only rise, so only the pair that just changed can overtake the leader.
        if leader is None or c > leader[1]:
            self.best[word] = (nxt, c)
        elif c == leader[1] and self.tie_rule == TIE_LEXICOGRAPHIC and nxt < leader[0]:
            self.best[word] = (nxt, c)

    def process(self, words: Sequence[str]) -> None:
        """Add one to the count of every adjacent pair in words."""
        if not words:
            return
        if self.join_sequences and self._last_word is not None:
            self._add_pair(self._last_word, words[0])
        for i in range(len(words) - 1):
            self._add_pair(words[i], words[i + 1])
        self._last_word = words[-1]

    def predict(self, word: str) -> str:
        """Return the most frequent follower of word, or "" if none exists."""
        leader = self.best.get(word)
        return leader[0] if leader else ""

    def top_k(self, word: str, k: int) -> List[str]:
        """Follow-up: the k most frequent followers, ties broken lexicographically.

        This scans the follower map, so it costs O(d log k) for d distinct followers.
        """
        followers = self.counts.get(word, {})
        return [w for _, w in heapq.nsmallest(k, ((-c, w) for w, c in followers.items()))]


class RemovableWordPredictor:
    """Follow-up: counts can go down. Uses count buckets per predecessor word.

    buckets[word][c] holds the set of followers whose count is exactly c, and
    max_count[word] tracks the top bucket. Increment and decrement are O(1)
    expected. predict() returns the smallest word in the top bucket, which costs
    O(size of top bucket). A sorted container would make that O(log d).
    """

    def __init__(self) -> None:
        self.counts: Dict[str, Dict[str, int]] = defaultdict(dict)
        self.buckets: Dict[str, Dict[int, set]] = defaultdict(lambda: defaultdict(set))
        self.max_count: Dict[str, int] = defaultdict(int)

    def _change(self, word: str, nxt: str, delta: int) -> None:
        followers = self.counts[word]
        old = followers.get(nxt, 0)
        new = old + delta
        if new < 0:
            raise ValueError(f"pair ({word!r}, {nxt!r}) was never added")
        b = self.buckets[word]
        if old:
            b[old].discard(nxt)
            if not b[old]:
                del b[old]
        if new:
            followers[nxt] = new
            b[new].add(nxt)
        else:
            del followers[nxt]
        if new > self.max_count[word]:
            self.max_count[word] = new
        elif old == self.max_count[word] and old not in b:
            # The top bucket emptied. Counts change by one, so the new top is old - 1.
            self.max_count[word] = old - 1 if (old - 1) in b else 0

    def process(self, words: Sequence[str]) -> None:
        for i in range(len(words) - 1):
            self._change(words[i], words[i + 1], +1)

    def remove(self, words: Sequence[str]) -> None:
        for i in range(len(words) - 1):
            self._change(words[i], words[i + 1], -1)

    def predict(self, word: str) -> str:
        m = self.max_count.get(word, 0)
        if m == 0:
            return ""
        return min(self.buckets[word][m])


def tokenize(text: str) -> List[List[str]]:
    """Variant 3: split raw text into sentences of lowercase word tokens.

    Sentence breaks are '.', '!' and '?'. Apostrophes stay inside words.
    """
    sentences = re.split(r"[.!?]+", text)
    out: List[List[str]] = []
    for s in sentences:
        toks = re.findall(r"[a-z0-9']+", s.lower())
        if toks:
            out.append(toks)
    return out


def run_commands(text: str, tie_rule: str = TIE_LEXICOGRAPHIC) -> List[str]:
    """Parse the practice input format and return one output line per predict."""
    lines = text.strip("\n").split("\n")
    q = int(lines[0].strip())
    model = WordPredictor(tie_rule=tie_rule)
    out: List[str] = []
    for line in lines[1 : 1 + q]:
        parts = line.split()
        if parts[0] == "process":
            k = int(parts[1])
            model.process(parts[2 : 2 + k])
        elif parts[0] == "predict":
            out.append(model.predict(parts[1] if len(parts) > 1 else ""))
        else:
            raise ValueError(f"bad command: {line}")
    return out


if __name__ == "__main__":
    import sys

    print("\n".join(run_commands(sys.stdin.read())))
