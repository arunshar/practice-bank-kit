"""Letter-count comparisons and exhaustive tile assignments over every word, for small dictionaries and racks."""
from __future__ import annotations

import random
import unittest
from collections import Counter
from itertools import product

SEED = 20261211

# Standard English Scrabble letter values, written out letter by letter.
STANDARD_VALUES = dict(zip(
    "abcdefghijklmnopqrstuvwxyz",
    [1, 3, 3, 2, 1, 4, 2, 4, 1, 8, 5, 1, 3, 1, 1, 3, 10, 1, 1, 1, 1, 4, 4, 8, 4, 10],
))

DICT = ["enlist", "google", "inlets", "banana", "silent", "tinsel", "listen", "gogole"]
FREQ = {"enlist": 5, "inlets": 3, "silent": 40, "tinsel": 8, "listen": 90, "google": 99}
RACK_WORDS = ["quiz", "zap", "pa", "apt", "tap", "pat", "a", "zzz"]


def oracle_anagrams(words, query, weights=None):
    """Every other dictionary word with the query's exact letter counts, best first."""
    weights = weights or {}
    q = query.lower()
    weight_of = {}
    for raw in words:
        w = raw.lower()
        if not w or w == q or Counter(w) != Counter(q):
            continue
        # An entry with no weight under its own spelling uses the weight of its
        # lowercase form, because comparison ignores case. A word with neither weighs 0.
        wt = weights.get(raw, weights.get(w, 0))
        if w not in weight_of or wt > weight_of[w]:
            weight_of[w] = wt
    return sorted(weight_of, key=lambda w: (-weight_of[w], w))


def oracle_best_anagram(words, query, weights=None):
    found = oracle_anagrams(words, query, weights)
    return found[0] if found else None


def oracle_score(word, values=None):
    values = STANDARD_VALUES if values is None else values
    return sum(values.get(c, 0) for c in word.lower())


def oracle_spelling_score(word, have, blanks, values):
    """Try every split of each letter between real tiles and blanks and return the top score, or None."""
    need = Counter(word)
    letters = sorted(need)
    best = None
    for real in product(*(range(min(need[c], have[c]) + 1) for c in letters)):
        used_blanks = sum(need[c] - r for c, r in zip(letters, real))
        if used_blanks > blanks:
            continue
        score = sum(r * values.get(c, 0) for c, r in zip(letters, real))
        if best is None or score > best:
            best = score
    return best


def oracle_subanagram(words, rack, values=None, blank=None):
    """Best word under (higher score, longer word, smaller word), or None when no word fits."""
    values = STANDARD_VALUES if values is None else values
    rack = rack.lower()
    blanks = rack.count(blank) if blank is not None else 0
    have = Counter(c for c in rack if blank is None or c != blank)
    best = None
    for raw in words:
        w = raw.lower()
        if not w:
            continue
        score = oracle_spelling_score(w, have, blanks, values)
        if score is None:
            continue
        key = (-score, -len(w), w)
        if best is None or key < best:
            best = key
    return None if best is None else best[2]


def oracle_largest_group(words):
    uniq = sorted({w.lower() for w in words if w})
    groups = []
    for w in uniq:
        group = [x for x in uniq if Counter(x) == Counter(w)]
        if group not in groups:
            groups.append(group)
    if not groups:
        return []
    return min(groups, key=lambda g: (-len(g), g[0]))


def _word(rng, alphabet, lo, hi):
    return "".join(rng.choice(alphabet) for _ in range(rng.randint(lo, hi)))


def _maybe_upper(rng, word):
    return "".join(c.upper() if rng.random() < 0.25 else c for c in word)


def _shuffled(rng, word):
    letters = list(word)
    rng.shuffle(letters)
    return "".join(letters)


class AnagramDifferential(unittest.TestCase):
    def _check_base(self, words, query, weights, label):
        """Compare the one-shot function and the index on one query, and return the comparison count."""
        import solution

        args = (weights,) if weights is not None else ()
        want_all = oracle_anagrams(words, query, weights)
        want = want_all[0] if want_all else None
        if solution.find_best_anagram(list(words), query, *args) != want:
            self.fail(f"find_best_anagram {label} seed {SEED} {(words, query, weights)!r}")
        if solution.find_best_anagram(iter(list(words)), query, *args) != want:
            self.fail(f"find_best_anagram iterator {label} seed {SEED} {(words, query, weights)!r}")
        index = solution.AnagramIndex(iter(list(words)), *args)
        if index.best(query) != want:
            self.fail(f"AnagramIndex.best {label} seed {SEED} {(words, query, weights)!r}")
        if index.all_anagrams(query) != want_all:
            self.fail(f"AnagramIndex.all_anagrams {label} seed {SEED} {(words, query, weights)!r}")
        return 4

    def _check_rack(self, words, rack, values, label):
        """Compare the scan, the index and the blank-aware scan with no blanks on one rack."""
        import solution

        kwargs = {} if values is None else {"values": values}
        want = oracle_subanagram(words, rack, values)
        if solution.best_subanagram(list(words), rack, **kwargs) != want:
            self.fail(f"best_subanagram {label} seed {SEED} {(words, rack, values)!r}")
        if solution.SubanagramIndex(iter(list(words)), **kwargs).best(rack) != want:
            self.fail(f"SubanagramIndex {label} seed {SEED} {(words, rack, values)!r}")
        if solution.best_subanagram_with_blanks(list(words), rack, **kwargs) != want:
            self.fail(f"blanks with no blank {label} seed {SEED} {(words, rack, values)!r}")
        return 3

    def _check_blanks(self, words, rack, values, blank, label):
        import solution

        kwargs = {} if values is None else {"values": values}
        if blank != "?":
            kwargs["blank"] = blank
        want = oracle_subanagram(words, rack, values, blank)
        if solution.best_subanagram_with_blanks(list(words), rack, **kwargs) != want:
            self.fail(f"best_subanagram_with_blanks {label} seed {SEED} {(words, rack, values, blank)!r}")
        return 1

    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        # Hand-picked base samples: the question's table, empty input, one letter,
        # duplicates, ties, mixed case and the extreme weights.
        base_samples = [
            (DICT, "inlets", FREQ),
            (DICT, "listen", FREQ),
            (DICT, "listen", None),
            (DICT, "banana", None),
            (DICT, "google", None),
            (DICT, "nlesit", FREQ),
            (DICT, "NLESIT", FREQ),
            ([], "abc", None),
            ([], "", {}),
            (["", "a"], "", None),
            (["", "a"], "a", None),
            (["a"], "a", None),
            (["a", "b"], "a", None),
            (["a", "A"], "a", {"A": 3}),
            (["Silent"], "LISTEN", None),
            (["abc", "cab", "bca", "cab"], "abc", {"cab": 7, "bca": 7}),
            (["ab", "ba"], "ab", {"ab": -5, "ba": 10**18}),
            (["ab", "ba"], "ba", {"ab": -5, "ba": 10**18}),
            (["ab", "ba", "Ba"], "ab", {"ba": -(10**18), "Ba": -3}),
            (["abb", "bab", "aba", "baa"], "aab", None),
            (["Silent", "silent", "listen"], "tinsel", {"Silent": 50, "silent": 1, "listen": 10}),
            (["abc", "ABC", "bca"], "Abc", {"ABC": 100, "bca": 1}),
            (["ab", "ba"], "ab", {"ab": 2.5, "ba": 2.5}),
            (["ab"], "ba", {"bA": 9}),
            (["Abc", "bca"], "cab", {"Abc": -5}),
            # Very large integer weights that differ by one. The higher one must
            # win, so a weight may not be rounded to a float before comparing.
            (["abc", "bca"], "cab", {"abc": 2**53, "bca": 2**53 + 1}),
            (["abc", "acb", "bca"], "cab", {"abc": 10**18, "acb": 10**18 + 1, "bca": 10**18}),
            (["abc", "acb", "bca", "cba"], "bac",
             {"abc": -(10**18) - 1, "acb": -(10**18), "bca": -(10**18) - 2}),
        ]
        for words, query, weights in base_samples:
            checked += self._check_base(words, query, weights, "sample")

        # Hand-picked rack samples from the question, plus empty racks, repeated
        # letters, mixed case and blanks that must cover the cheap letter.
        rack_samples = [
            (RACK_WORDS, "pazt", None),
            (RACK_WORDS, "tap", None),
            (RACK_WORDS, "TAP", None),
            (["zzz"], "zz", None),
            (RACK_WORDS, "", None),
            ([], "abc", None),
            (["", "a"], "a", None),
            (["Quiz", "QUIZ"], "zuiq", None),
            (["ab", "ba", "a"], "ab", {"a": 0, "b": 0}),
            (["ab", "cd"], "abcd", {"a": 5, "d": 5}),
        ]
        for words, rack, values in rack_samples:
            checked += self._check_rack(words, rack, values, "sample")
        blank_samples = [
            (RACK_WORDS, "quz?", None, "?"),
            (RACK_WORDS, "qui?zap", None, "?"),
            (["zap", "quiz"], "qui?ap", None, "?"),
            (["zap", "pa"], "??", None, "?"),
            (["qat", "at"], "qa?", None, "?"),
            (["zz", "a"], "a??", None, "?"),
            (["zz", "a"], "", None, "?"),
            (["zz", "a"], "?", None, "?"),
            (["quiz"], "QUZ*", None, "*"),
            (["aab", "ab"], "a?", None, "?"),
            (["aab", "ab"], "ab?", {"a": 2, "b": 0}, "?"),
        ]
        for words, rack, values, blank in blank_samples:
            checked += self._check_blanks(words, rack, values, blank, "sample")

        group_samples = [
            DICT,
            [],
            [""],
            ["x"],
            ["ba", "ab", "dc", "cd"],
            ["Ab", "ba", "AB", "c"],
            ["abc", "acb", "x", "y", "z"],
        ]
        for words in group_samples:
            if solution.largest_anagram_group(list(words)) != oracle_largest_group(words):
                self.fail(f"largest_anagram_group sample seed {SEED} {words!r}")
            checked += 1

        for a, b in [("Listen", "silent"), ("", ""), ("a", "A"), ("ab", "abb"), ("ad", "bc"), ("aab", "abb")]:
            same = Counter(a.lower()) == Counter(b.lower())
            if (solution.signature(a) == solution.signature(b)) != same:
                self.fail(f"signature sample seed {SEED} {(a, b)!r}")
            checked += 1

        for word in ["", "a", "Q", "zap", "QuIz", "xyzzy", "?"]:
            if solution.scrabble_score(word) != oracle_score(word):
                self.fail(f"scrabble_score sample seed {SEED} {word!r}")
            checked += 1

        # The pool holds pairs of very large weights one apart, so near ties at a
        # size where floats cannot tell them apart also come up at random.
        weight_pool = [-3, -1, 0, 0, 1, 2, 3, 3, 2.5, 10**18, 10**18 + 1, -(10**18), -(10**18) - 1,
                       2**53, 2**53 + 1]
        rounds = 0
        while checked < 4000:
            family = rounds % 4
            rounds += 1
            if family == 0:
                # One dictionary, one index, several queries.
                alpha = rng.choice(["ab", "abc", "abcd"])
                words = [_maybe_upper(rng, _word(rng, alpha, 0, 4)) for _ in range(rng.randint(0, 10))]
                mode = rng.randrange(4)
                if mode == 0:
                    weights = None
                elif mode == 1:
                    weights = {}
                else:
                    weights = {w: rng.choice(weight_pool) for w in words if rng.random() < 0.6}
                    # Keys for words that are not in the dictionary in any case.
                    lowered = {w.lower() for w in words}
                    for _ in range(rng.randint(0, 2)):
                        extra = _word(rng, alpha, 1, 4)
                        if extra not in lowered:
                            weights[extra] = rng.choice([50, 10**18])
                args = (weights,) if weights is not None else ()
                index = solution.AnagramIndex(list(words), *args)
                for _ in range(3):
                    pick = rng.randrange(4)
                    if pick == 0 and words:
                        query = _maybe_upper(rng, rng.choice(words))
                    elif pick == 1 and words:
                        query = _shuffled(rng, rng.choice(words))
                    elif pick == 2:
                        query = ""
                    else:
                        query = _maybe_upper(rng, _word(rng, alpha, 1, 4))
                    want_all = oracle_anagrams(words, query, weights)
                    want = want_all[0] if want_all else None
                    if solution.find_best_anagram(list(words), query, *args) != want:
                        self.fail(f"find_best_anagram seed {SEED} {(words, query, weights)!r}")
                    if index.best(query) != want:
                        self.fail(f"AnagramIndex.best seed {SEED} {(words, query, weights)!r}")
                    if index.all_anagrams(query) != want_all:
                        self.fail(f"AnagramIndex.all_anagrams seed {SEED} {(words, query, weights)!r}")
                    checked += 3
                checked += self._check_base(words, rng.choice(words) if words else "a", weights, "random")
            elif family == 1:
                # One dictionary and one index, several racks, with and without blanks.
                alpha = rng.choice(["aqz", "aptz", "abqz"])
                words = [_maybe_upper(rng, _word(rng, alpha, 0, 4)) for _ in range(rng.randint(0, 10))]
                values = None
                if rng.random() < 0.3:
                    values = {c: rng.randint(0, 6) for c in alpha if rng.random() < 0.8}
                kwargs = {} if values is None else {"values": values}
                index = solution.SubanagramIndex(list(words), **kwargs)
                for _ in range(3):
                    rack = _maybe_upper(rng, _word(rng, alpha, 0, 6))
                    want = oracle_subanagram(words, rack, values)
                    if solution.best_subanagram(list(words), rack, **kwargs) != want:
                        self.fail(f"best_subanagram seed {SEED} {(words, rack, values)!r}")
                    if index.best(rack) != want:
                        self.fail(f"SubanagramIndex seed {SEED} {(words, rack, values)!r}")
                    checked += 2
                    blank = "?" if rng.random() < 0.8 else "*"
                    blank_rack = list(rack) + [blank] * rng.randint(0, 2)
                    rng.shuffle(blank_rack)
                    checked += self._check_blanks(words, "".join(blank_rack), values, blank, "random")
            elif family == 2:
                words = [_maybe_upper(rng, _word(rng, rng.choice(["ab", "abc"]), 0, 3))
                         for _ in range(rng.randint(0, 10))]
                if solution.largest_anagram_group(iter(list(words))) != oracle_largest_group(words):
                    self.fail(f"largest_anagram_group seed {SEED} {words!r}")
                checked += 1
                for _ in range(3):
                    a = _maybe_upper(rng, _word(rng, "abc", 0, 4))
                    b = _shuffled(rng, a) if rng.random() < 0.5 else _maybe_upper(rng, _word(rng, "abc", 0, 4))
                    same = Counter(a.lower()) == Counter(b.lower())
                    if (solution.signature(a) == solution.signature(b)) != same:
                        self.fail(f"signature seed {SEED} {(a, b)!r}")
                    checked += 1
            else:
                for _ in range(3):
                    word = _maybe_upper(rng, _word(rng, "abcdefghijklmnopqrstuvwxyz", 0, 6))
                    if solution.scrabble_score(word) != oracle_score(word):
                        self.fail(f"scrabble_score seed {SEED} {word!r}")
                    values = {c: rng.randint(0, 9) for c in "aeiouqz" if rng.random() < 0.7}
                    if solution.scrabble_score(word, values) != oracle_score(word, values):
                        self.fail(f"scrabble_score custom values seed {SEED} {(word, values)!r}")
                    checked += 2
                checked += self._check_rack(
                    [_word(rng, "aqz", 1, 3) for _ in range(rng.randint(0, 6))],
                    _word(rng, "aqz", 0, 5), None, "random")


if __name__ == "__main__":
    unittest.main()
