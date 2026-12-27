import random
import unittest

from solution import (
    END_OF_WORD,
    build_vocabulary,
    combine_counts,
    count_pairs,
    count_pairs_from_records,
    encode_word,
    learn_merges,
    learn_merges_large,
    merge_pair,
    most_frequent_pair,
)

E = "</w>"

WORDS = {"low": 5, "lower": 2, "newest": 6, "widest": 3}
VOCABULARY = {
    ("l", "o", "w", E): 5,
    ("l", "o", "w", "e", "r", E): 2,
    ("n", "e", "w", "e", "s", "t", E): 6,
    ("w", "i", "d", "e", "s", "t", E): 3,
}
PAIRS = {
    ("e", "s"): 9, ("s", "t"): 9, ("t", E): 9, ("w", "e"): 8,
    ("l", "o"): 7, ("o", "w"): 7, ("n", "e"): 6, ("e", "w"): 6,
    ("w", E): 5, ("w", "i"): 3, ("i", "d"): 3, ("d", "e"): 3,
    ("e", "r"): 2, ("r", E): 2,
}


def brute_count(records):
    """Write out every occurrence of every word, then scan once per pair."""
    occurrences = []
    for symbols, frequency in records:
        occurrences.extend([list(symbols)] * frequency)
    alphabet = sorted({s for word in occurrences for s in word})
    result = {}
    for left in alphabet:
        for right in alphabet:
            total = 0
            for word in occurrences:
                for i in range(1, len(word)):
                    if word[i - 1] == left and word[i] == right:
                        total += 1
            if total:
                result[(left, right)] = total
    return result


def brute_merge(symbols, pair):
    """Join the leftmost match, then continue only to the right of it."""
    symbols = list(symbols)
    start = 0
    while True:
        hits = [i for i in range(start, len(symbols) - 1)
                if (symbols[i], symbols[i + 1]) == pair]
        if not hits:
            return tuple(symbols)
        i = hits[0]
        symbols[i:i + 2] = [pair[0] + pair[1]]
        start = i + 1


def brute_train(word_counts, num_merges):
    """Return the merge list and the final spelling of each word."""
    words = {w: tuple(w) + (E,) for w in word_counts}
    merges = []
    for _ in range(num_merges):
        counts = brute_count([(words[w], f) for w, f in word_counts.items()])
        if not counts:
            break
        top = max(counts.values())
        best = sorted(p for p, c in counts.items() if c == top)[0]
        merges.append(best)
        words = {w: brute_merge(s, best) for w, s in words.items()}
    return merges, words


def random_words(rng, alphabet, how_many, longest):
    return {
        "".join(rng.choice(alphabet) for _ in range(rng.randint(1, longest))):
            rng.randint(1, 4)
        for _ in range(rng.randint(0, how_many))
    }


class CountPairsTest(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(count_pairs(VOCABULARY), PAIRS)

    def test_example_2_overlapping_positions(self):
        self.assertEqual(count_pairs({("a", "a", "a", E): 2}),
                         {("a", "a"): 4, ("a", E): 2})

    def test_example_3_marker_only(self):
        self.assertEqual(count_pairs({(E,): 4}), {})

    def test_empty_inputs(self):
        self.assertEqual(count_pairs({}), {})
        self.assertEqual(count_pairs({(): 3}), {})

    def test_order_matters(self):
        self.assertEqual(count_pairs({("a", "b", "a"): 1}),
                         {("a", "b"): 1, ("b", "a"): 1})

    def test_no_pair_across_words(self):
        self.assertEqual(count_pairs({("a", "b"): 1, ("c", "d"): 1}),
                         {("a", "b"): 1, ("c", "d"): 1})

    def test_long_symbols_do_not_collide(self):
        # Both pairs spell "abc", but they are different pairs.
        self.assertEqual(count_pairs({("ab", "c"): 2, ("a", "bc"): 3}),
                         {("ab", "c"): 2, ("a", "bc"): 3})

    def test_result_is_a_plain_dict_and_input_is_unchanged(self):
        vocabulary = dict(VOCABULARY)
        result = count_pairs(vocabulary)
        self.assertEqual(vocabulary, VOCABULARY)
        with self.assertRaises(KeyError):
            result[("z", "z")]

    def test_large_frequency_and_long_word(self):
        self.assertEqual(count_pairs({("x",) * 5001: 10 ** 15}),
                         {("x", "x"): 5000 * 10 ** 15})

    def test_bad_frequency(self):
        for bad in (0, -1, 1.5, True, "2", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                count_pairs({("a", "b"): bad})

    def test_bad_symbols(self):
        for bad in ("ab", ("a", ""), ("a", 1), ("a", None)):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                count_pairs({bad: 1})

    def test_random_against_brute_force(self):
        rng = random.Random(84)
        for _ in range(300):
            records = [
                (tuple(rng.choice(["a", "b", "ab", E]) for _ in range(rng.randint(0, 7))),
                 rng.randint(1, 4))
                for _ in range(rng.randint(0, 6))
            ]
            self.assertEqual(count_pairs_from_records(records), brute_count(records))
            vocabulary = dict(records)
            self.assertEqual(count_pairs(vocabulary), brute_count(vocabulary.items()))


class MarkerEffectTest(unittest.TestCase):
    def test_marker_adds_one_ending_pair_per_word(self):
        bare = {tuple(word): f for word, f in WORDS.items()}
        without = count_pairs(bare)
        with_marker = count_pairs(VOCABULARY)
        self.assertEqual(sum(with_marker.values()), 79)
        self.assertEqual(sum(without.values()), 63)
        endings = {p: c for p, c in with_marker.items() if p[1] == E}
        self.assertEqual(endings, {("w", E): 5, ("r", E): 2, ("t", E): 9})
        self.assertEqual({p: c for p, c in with_marker.items() if p[1] != E}, without)
        self.assertFalse(any(p[0] == E for p in with_marker))

    def test_one_character_word(self):
        self.assertEqual(count_pairs({("a",): 3}), {})
        self.assertEqual(count_pairs(build_vocabulary({"a": 3})), {("a", E): 3})

    def test_total_equals_weighted_character_count(self):
        rng = random.Random(1384)
        for _ in range(100):
            words = random_words(rng, "abcd", 8, 6)
            total = sum(count_pairs(build_vocabulary(words)).values())
            self.assertEqual(total, sum(len(w) * f for w, f in words.items()))


class RecordsAndPartsTest(unittest.TestCase):
    def test_one_pass_iterable_with_lists_and_repeats(self):
        records = iter([(["a", "b"], 2), (["a", "b"], 3), (["b"], 1)])
        self.assertEqual(count_pairs_from_records(records), {("a", "b"): 5})

    def test_records_are_validated(self):
        with self.assertRaises(ValueError):
            count_pairs_from_records([("ab", 1)])
        with self.assertRaises(ValueError):
            count_pairs_from_records([(["a", "b"], 0)])

    def test_combining_parts_equals_one_pass(self):
        items = list(VOCABULARY.items())
        for cut in range(len(items) + 1):
            parts = [count_pairs(dict(items[:cut])), count_pairs(dict(items[cut:]))]
            self.assertEqual(combine_counts(iter(parts)), PAIRS)

    def test_combine_edge_cases(self):
        self.assertEqual(combine_counts([]), {})
        part = {("a", "b"): 1}
        self.assertEqual(combine_counts([part, part, {}]), {("a", "b"): 2})
        self.assertEqual(part, {("a", "b"): 1})


class BuildVocabularyTest(unittest.TestCase):
    def test_example(self):
        self.assertEqual(END_OF_WORD, E)
        self.assertEqual(build_vocabulary(WORDS), VOCABULARY)
        self.assertEqual(build_vocabulary({}), {})

    def test_any_alphabet_and_case(self):
        self.assertEqual(build_vocabulary({"Né5<": 1}),
                         {("N", "é", "5", "<", E): 1})

    def test_bad_input(self):
        for bad in ({"": 1}, {"a</w>": 1}, {E: 1}, {"a": 0}, {"a": -2},
                    {"a": True}, {3: 1}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                build_vocabulary(bad)


class BestPairTest(unittest.TestCase):
    def test_highest_count(self):
        self.assertEqual(most_frequent_pair({("a", "b"): 1, ("z", "z"): 2}), ("z", "z"))

    def test_tie_takes_smallest_pair(self):
        self.assertEqual(most_frequent_pair(PAIRS), ("e", "s"))
        self.assertEqual(
            most_frequent_pair({("b", "a"): 3, ("a", "c"): 3, ("a", "b"): 3}),
            ("a", "b"))

    def test_nothing_to_pick(self):
        self.assertIsNone(most_frequent_pair({}))


class MergePairTest(unittest.TestCase):
    def test_left_to_right_without_reuse(self):
        self.assertEqual(merge_pair({("a", "a", "a"): 1}, ("a", "a")), {("aa", "a"): 1})
        self.assertEqual(merge_pair({("a",) * 4: 1}, ("a", "a")), {("aa", "aa"): 1})

    def test_match_at_both_ends(self):
        self.assertEqual(merge_pair({("a", "b", "c", "a", "b"): 2}, ("a", "b")),
                         {("ab", "c", "ab"): 2})

    def test_absent_pair_and_unchanged_input(self):
        vocabulary = dict(VOCABULARY)
        self.assertEqual(merge_pair(vocabulary, ("s", "e")), VOCABULARY)
        merge_pair(vocabulary, ("e", "s"))
        self.assertEqual(vocabulary, VOCABULARY)

    def test_equal_words_add_up(self):
        self.assertEqual(merge_pair({("a", "b"): 2, ("ab",): 3}, ("a", "b")), {("ab",): 5})

    def test_bad_input(self):
        for bad in (("a",), ("a", "b", "c"), ("a", ""), "ab"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                merge_pair({("a", "b"): 1}, bad)
        with self.assertRaises(ValueError):
            merge_pair({("a", "b"): 0}, ("a", "b"))


class TrainingTest(unittest.TestCase):
    def test_example(self):
        expected = [("e", "s"), ("es", "t"), ("est", E), ("l", "o"), ("lo", "w")]
        for learn in (learn_merges, learn_merges_large):
            self.assertEqual(learn(WORDS, 5), expected)
            self.assertEqual(learn(WORDS, 1), expected[:1])
            self.assertEqual(learn(WORDS, 0), [])

    def test_stops_when_no_pair_is_left(self):
        for learn in (learn_merges, learn_merges_large):
            self.assertEqual(learn({}, 3), [])
            self.assertEqual(learn({"ab": 1}, 10), [("a", "b"), ("ab", E)])

    def test_repeated_symbols(self):
        for learn in (learn_merges, learn_merges_large):
            self.assertEqual(learn({"aaaaa": 1}, 2), [("a", "a"), ("a", E)])

    def test_bad_input(self):
        for learn in (learn_merges, learn_merges_large):
            for bad in (-1, 1.0, True, None):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    learn(WORDS, bad)
            with self.assertRaises(ValueError):
                learn({"a": 0}, 1)

    def test_random_against_brute_force(self):
        rng = random.Random(2026)
        for _ in range(200):
            words = random_words(rng, "abc"[:rng.randint(1, 3)], 6, 8)
            num_merges = rng.randint(0, 12)
            merges, spelled = brute_train(words, num_merges)
            self.assertEqual(learn_merges(words, num_merges), merges)
            self.assertEqual(learn_merges_large(words, num_merges), merges)
            for word, symbols in spelled.items():
                self.assertEqual(encode_word(word, merges), list(symbols))

    def test_both_trainers_agree_on_a_bigger_input(self):
        words = random_words(random.Random(7), "abcdefgh", 400, 10)
        self.assertEqual(learn_merges_large(words, 120), learn_merges(words, 120))


class EncodeWordTest(unittest.TestCase):
    def test_unseen_word(self):
        merges = learn_merges(WORDS, 5)
        self.assertEqual(encode_word("lowest", merges), ["low", "est</w>"])
        self.assertEqual(encode_word("estz", merges), ["est", "z", E])

    def test_merge_order_is_respected(self):
        self.assertEqual(encode_word("abc", [("b", "c"), ("a", "b")]), ["a", "bc", E])
        self.assertEqual(encode_word("abc", [("a", "b"), ("b", "c")]), ["ab", "c", E])

    def test_no_merges_and_bad_input(self):
        self.assertEqual(encode_word("hi", []), ["h", "i", E])
        for word, merges in (("", []), (E, []), ("a", [("a",)])):
            with self.subTest(word=word), self.assertRaises(ValueError):
                encode_word(word, merges)


class AdversarialTest(unittest.TestCase):
    def test_unordered_or_unsplit_words_are_rejected(self):
        for word in (frozenset("ab"), 7, None, b"ab"):
            with self.subTest(word=word), self.assertRaises(ValueError):
                count_pairs({word: 1})
        with self.assertRaises(ValueError):
            merge_pair({("a", "b"): 1}, {"a", "b"})
        with self.assertRaises(ValueError):
            count_pairs_from_records([(iter("ab"), 1)])

    def test_words_that_resemble_the_marker(self):
        words = {"</w": 3, "/w>": 2, "w><": 1}
        merges, spelled = brute_train(words, 30)
        self.assertEqual(learn_merges(words, 30), merges)
        self.assertEqual(learn_merges_large(words, 30), merges)
        for word, symbols in spelled.items():
            self.assertEqual(encode_word(word, merges), list(symbols))

    def test_combining_marks_and_other_digits_stay_separate(self):
        vocabulary = build_vocabulary({"e\u0301": 2, "\u00e9": 3, "2\u0662": 1})
        self.assertEqual(count_pairs(vocabulary), {
            ("e", "\u0301"): 2, ("\u0301", E): 2, ("\u00e9", E): 3,
            ("2", "\u0662"): 1, ("\u0662", E): 1,
        })

    def test_same_text_built_from_different_pairs(self):
        words = {"abcabcabc": 3, "bcbcab": 5, "cabcab": 2, "aabbcc": 4}
        merges, _ = brute_train(words, 40)
        self.assertEqual(learn_merges(words, 40), merges)
        self.assertEqual(learn_merges_large(words, 40), merges)

    def test_long_run_of_one_character(self):
        merges = learn_merges_large({"a" * 4096: 1}, 11)
        self.assertEqual(merges, [("a" * 2 ** i,) * 2 for i in range(11)])

    def test_a_pair_can_be_learned_twice(self):
        # Different splits can spell the same symbols again, so both trainers
        # must keep a current count for a pair that was already merged.
        words = {"abab": 5, "aabab": 4, "ababab": 3, "babab": 2, "aaabbb": 1}
        merges, _ = brute_train(words, 30)
        self.assertEqual(learn_merges(words, 30), merges)
        self.assertEqual(learn_merges_large(words, 30), merges)

    def test_frequency_is_added_not_counted(self):
        self.assertEqual(count_pairs({("a", "b"): 7, ("x", "a", "b"): 5}),
                         {("a", "b"): 12, ("x", "a"): 5})


if __name__ == "__main__":
    unittest.main()
