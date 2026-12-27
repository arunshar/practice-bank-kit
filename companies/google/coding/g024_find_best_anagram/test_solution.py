"""Tests for g024. Run: practicebank test g024 --target solution"""

import random
import unittest
from collections import Counter
from itertools import permutations

from solution import (
    AnagramIndex,
    SubanagramIndex,
    best_subanagram,
    best_subanagram_with_blanks,
    find_best_anagram,
    largest_anagram_group,
    scrabble_score,
    signature,
)

DICT = ["enlist", "google", "inlets", "banana", "silent", "tinsel", "listen", "gogole"]
FREQ = {"enlist": 5, "inlets": 3, "silent": 40, "tinsel": 8, "listen": 90, "google": 99}


# ---------------------------------------------------------------------------
# Brute forces written independently of solution.py
# ---------------------------------------------------------------------------


def brute_best_anagram(words, query, weights):
    q = query.lower()
    cands = set()
    for raw in words:
        w = raw.lower()
        if w and w != q and w in {"".join(p) for p in permutations(q)}:
            cands.add(w)
    if not cands:
        return None
    return min(cands, key=lambda w: (-weights.get(w, 0), w))


def brute_subanagram(words, rack, blanks_ok=False):
    rack = rack.lower()
    blanks = rack.count("?") if blanks_ok else 0
    real = Counter(c for c in rack if c != "?") if blanks_ok else Counter(rack)
    best = None
    for raw in words:
        w = raw.lower()
        if not w:
            continue
        # Consume real tiles letter by letter and fall back to a blank.
        pool = Counter(real)
        used_blanks = 0
        score = 0
        for ch in w:
            if pool[ch] > 0:
                pool[ch] -= 1
                score += scrabble_score(ch)
            else:
                used_blanks += 1
        if used_blanks > blanks:
            continue
        key = (score, len(w))
        if best is None or key > best[0] or (key == best[0] and w < best[1]):
            best = (key, w)
    return None if best is None else best[1]


def brute_largest_group(words):
    uniq = sorted({w.lower() for w in words if w})
    best = []
    for w in uniq:
        grp = sorted(x for x in uniq if sorted(x) == sorted(w))
        if len(grp) > len(best) or (len(grp) == len(best) and best and grp[0] < best[0]):
            best = grp
    return best


class TestBase(unittest.TestCase):
    def test_example_1_weighted(self):
        self.assertEqual(find_best_anagram(DICT, "inlets", FREQ), "listen")
        self.assertEqual(AnagramIndex(DICT, FREQ).best("inlets"), "listen")

    def test_example_2_query_excluded(self):
        self.assertEqual(find_best_anagram(DICT, "listen", FREQ), "silent")
        self.assertEqual(AnagramIndex(DICT, FREQ).best("listen"), "silent")

    def test_example_3_unweighted_lexicographic(self):
        self.assertEqual(find_best_anagram(DICT, "listen"), "enlist")
        self.assertEqual(AnagramIndex(DICT).best("listen"), "enlist")

    def test_example_4_no_anagram(self):
        self.assertIsNone(find_best_anagram(DICT, "banana"))
        self.assertIsNone(AnagramIndex(DICT).best("banana"))
        self.assertEqual(find_best_anagram(DICT, "google"), "gogole")

    def test_query_not_in_dictionary(self):
        self.assertEqual(find_best_anagram(DICT, "nlesit", FREQ), "listen")
        self.assertEqual(AnagramIndex(DICT, FREQ).best("NLESIT"), "listen")

    def test_case_insensitive(self):
        self.assertEqual(find_best_anagram(["Silent"], "LISTEN"), "silent")

    def test_empty_inputs(self):
        self.assertIsNone(find_best_anagram([], "abc"))
        self.assertIsNone(AnagramIndex([]).best("abc"))
        self.assertIsNone(find_best_anagram(["", "a"], ""))
        self.assertIsNone(AnagramIndex(["", "a"]).best(""))

    def test_single_letter(self):
        self.assertIsNone(find_best_anagram(["a"], "a"))
        self.assertIsNone(find_best_anagram(["a", "b"], "a"))

    def test_duplicates_and_ties(self):
        words = ["abc", "cab", "bca", "cab"]
        w = {"cab": 7, "bca": 7}
        self.assertEqual(find_best_anagram(words, "abc", w), "bca")
        self.assertEqual(AnagramIndex(words, w).best("abc"), "bca")
        self.assertEqual(AnagramIndex(words, w).all_anagrams("abc"), ["bca", "cab"])

    def test_large_and_negative_weights(self):
        w = {"ab": -5, "ba": 10**18}
        self.assertEqual(find_best_anagram(["ab", "ba"], "ab", w), "ba")
        self.assertEqual(find_best_anagram(["ab", "ba"], "ba", w), "ab")

    def test_signature(self):
        self.assertEqual(signature("Listen"), signature("silent"))

    def test_randomized_vs_brute(self):
        rng = random.Random(24)
        for _ in range(300):
            alpha = "abc"
            words = ["".join(rng.choice(alpha) for _ in range(rng.randint(0, 4))) for _ in range(rng.randint(0, 15))]
            weights = {w: rng.randint(-3, 3) for w in words if rng.random() < 0.6}
            query = "".join(rng.choice(alpha) for _ in range(rng.randint(1, 4)))
            exp = brute_best_anagram(words, query, weights)
            self.assertEqual(find_best_anagram(words, query, weights), exp)
            self.assertEqual(AnagramIndex(words, weights).best(query), exp)


class TestSubanagram(unittest.TestCase):
    WORDS = ["quiz", "zap", "pa", "apt", "tap", "pat", "a", "zzz"]

    def test_example_rack(self):
        # z=10, a=1, p=3 -> "zap" scores 14, beats "apt"/"pat"/"tap" at 5.
        self.assertEqual(best_subanagram(self.WORDS, "pazt"), "zap")
        self.assertEqual(SubanagramIndex(self.WORDS).best("pazt"), "zap")

    def test_tie_prefers_lexicographic(self):
        self.assertEqual(best_subanagram(self.WORDS, "tap"), "apt")
        self.assertEqual(SubanagramIndex(self.WORDS).best("tap"), "apt")

    def test_letter_used_once(self):
        self.assertIsNone(best_subanagram(["zzz"], "zz"))
        self.assertIsNone(SubanagramIndex(["zzz"]).best("zz"))

    def test_empty_rack(self):
        self.assertIsNone(best_subanagram(self.WORDS, ""))
        self.assertIsNone(SubanagramIndex(self.WORDS).best(""))

    def test_blanks_example(self):
        # With one blank, "quiz" is possible: q=10, u=1, z=10 real, i blank.
        self.assertEqual(best_subanagram_with_blanks(self.WORDS, "quz?"), "quiz")
        # Every letter of "quiz" is a real tile here, so it scores 22 and wins.
        self.assertEqual(best_subanagram_with_blanks(self.WORDS, "qui?zap"), "quiz")
        self.assertEqual(best_subanagram_with_blanks(["zap", "quiz"], "qui?ap"), "quiz")
        self.assertEqual(best_subanagram_with_blanks(["zap", "pa"], "??"), "pa")

    def test_randomized_vs_brute(self):
        rng = random.Random(7)
        for _ in range(300):
            alpha = "aqzt"
            words = ["".join(rng.choice(alpha) for _ in range(rng.randint(1, 4))) for _ in range(rng.randint(0, 12))]
            rack = "".join(rng.choice(alpha) for _ in range(rng.randint(0, 6)))
            exp = brute_subanagram(words, rack)
            self.assertEqual(best_subanagram(words, rack), exp)
            self.assertEqual(SubanagramIndex(words).best(rack), exp)
            rack_b = rack + "?" * rng.randint(0, 2)
            self.assertEqual(best_subanagram_with_blanks(words, rack_b), brute_subanagram(words, rack_b, True))


class TestLargestGroup(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            largest_anagram_group(DICT),
            ["enlist", "inlets", "listen", "silent", "tinsel"],
        )

    def test_tie_and_empty(self):
        self.assertEqual(largest_anagram_group(["ba", "ab", "dc", "cd"]), ["ab", "ba"])
        self.assertEqual(largest_anagram_group([]), [])
        self.assertEqual(largest_anagram_group(["x"]), ["x"])

    def test_randomized_vs_brute(self):
        rng = random.Random(3)
        for _ in range(200):
            words = ["".join(rng.choice("ab") for _ in range(rng.randint(0, 3))) for _ in range(rng.randint(0, 10))]
            self.assertEqual(largest_anagram_group(words), brute_largest_group(words))


class TestAdversarial(unittest.TestCase):
    def test_query_with_repeated_letters(self):
        # Letter counts matter: "aab" and "abb" share letters but not counts.
        words = ["abb", "bab", "aba", "baa"]
        self.assertEqual(find_best_anagram(words, "aab"), "aba")
        self.assertEqual(AnagramIndex(words).best("aab"), "aba")
        self.assertEqual(AnagramIndex(words).all_anagrams("aab"), ["aba", "baa"])

    def test_mixed_case_duplicates_keep_highest_weight(self):
        words = ["Silent", "silent", "listen"]
        w = {"Silent": 50, "silent": 1, "listen": 10}
        self.assertEqual(find_best_anagram(words, "tinsel", w), "silent")
        self.assertEqual(AnagramIndex(words, w).best("tinsel"), "silent")

    def test_blank_should_cover_the_cheap_letter(self):
        # Rack "qa?" spells "qat" with real q and a. The blank covers t.
        self.assertEqual(best_subanagram_with_blanks(["qat", "at"], "qa?"), "qat")
        # A blank-only spelling scores 0 and loses to any real-tile word.
        self.assertEqual(best_subanagram_with_blanks(["zz", "a"], "a??"), "a")

    def test_large_dictionary_index(self):
        rng = random.Random(2024)
        words = ["".join(rng.choice("abcdefgh") for _ in range(6)) for _ in range(30000)]
        idx = AnagramIndex(words)
        for q in words[:50]:
            self.assertEqual(idx.best(q), find_best_anagram(words, q))

    def test_differential_large_weight_near_tie(self):
        # Found by the seeded differential test: 2**53 + 1 is the higher weight, so the expected answer is "bca".
        w = {"abc": 2**53, "bca": 2**53 + 1}
        self.assertEqual(find_best_anagram(["abc", "bca"], "cab", w), "bca")


if __name__ == "__main__":
    unittest.main()
