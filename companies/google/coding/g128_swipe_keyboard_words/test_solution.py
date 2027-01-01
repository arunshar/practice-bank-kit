import random
import threading
import time
import unittest
from itertools import combinations, combinations_with_replacement

from solution import SwipeDictionary, find_swiped_words, find_swiped_words_with_doubles


def brute(swipe, words, doubles=False):
    """Try every way to give each letter of a word an index of the swipe.

    The indexes must grow. With doubles they may also stay equal.
    """
    pick = combinations_with_replacement if doubles else combinations
    found = []
    for word in words:
        spelled = (
            "".join(swipe[i] for i in chosen)
            for chosen in pick(range(len(swipe)), len(word))
        )
        if word not in found and word in spelled:
            found.append(word)
    return found


class ExampleTests(unittest.TestCase):
    def test_source_example(self):
        words = ["cat", "sat", "you", "insert"]
        self.assertEqual(find_swiped_words("cxsasert", words), ["cat", "sat"])

    def test_source_doubled_letter(self):
        self.assertEqual(find_swiped_words("gokgle", ["google"]), [])
        self.assertEqual(find_swiped_words_with_doubles("gokgle", ["google"]), ["google"])

    def test_own_examples(self):
        words = ["tap", "pat", "tap", "apt", "ta"]
        self.assertEqual(find_swiped_words("trap", words), ["tap", "ta"])
        words = ["to", "too", "two"]
        self.assertEqual(find_swiped_words("two", words), ["to", "two"])
        self.assertEqual(find_swiped_words_with_doubles("two", words), ["to", "too", "two"])


class RuleTests(unittest.TestCase):
    def both(self, swipe, words):
        return find_swiped_words(swipe, words), find_swiped_words_with_doubles(swipe, words)

    def test_order_matters(self):
        self.assertEqual(self.both("tac", ["cat"]), ([], []))

    def test_word_equal_to_the_swipe_and_longer_word(self):
        self.assertEqual(self.both("cat", ["cat", "cats"]), (["cat"], ["cat"]))

    def test_first_and_last_letter_of_the_swipe_can_be_used(self):
        self.assertEqual(self.both("axb", ["a", "b", "ab"])[0], ["a", "b", "ab"])

    def test_one_swiped_letter_serves_once_in_the_base_rule(self):
        self.assertEqual(self.both("a", ["a", "aa"]), (["a"], ["a", "aa"]))
        self.assertEqual(self.both("aba", ["aa", "aaa"]), (["aa"], ["aa", "aaa"]))

    def test_reuse_needs_letters_that_are_next_to_each_other(self):
        # The two letters a of "aba" are not neighbors, so one a is not enough.
        self.assertEqual(self.both("ab", ["aba"]), ([], []))

    def test_reuse_does_not_go_back(self):
        self.assertEqual(find_swiped_words_with_doubles("ot", ["too"]), [])

    def test_a_swipe_that_repeats_a_letter_still_works_with_reuse(self):
        self.assertEqual(self.both("hello", ["hello", "helo"]), (["hello", "helo"],) * 2)

    def test_a_word_and_its_prefix(self):
        self.assertEqual(self.both("cart", ["cart", "car", "ca"])[0], ["cart", "car", "ca"])

    def test_many_ways_give_one_result(self):
        self.assertEqual(find_swiped_words("aaaaaa", ["aaa"]), ["aaa"])

    def test_runs_of_three_and_separate_pairs(self):
        # With doubles, a whole run may share one letter, but the swipe never goes back.
        self.assertEqual(self.both("ab", ["aaab", "aabb", "abab"]), ([], ["aaab", "aabb"]))
        self.assertEqual(self.both("aab", ["aaab"]), ([], ["aaab"]))
        self.assertEqual(self.both("abab", ["aabb", "bbaab"]), ([], ["aabb", "bbaab"]))

    def test_shared_beginning_with_endings_at_different_places(self):
        # Each ending must be searched from the same place after the shared "ab".
        words = ["abz", "abc", "abcz", "abzc"]
        self.assertEqual(self.both("xabzabcx", words)[0], ["abz", "abc", "abzc"])

    def test_repeated_word_and_list_order(self):
        self.assertEqual(find_swiped_words("abc", ["c", "a", "c", "b"]), ["c", "a", "b"])

    def test_case_and_other_characters(self):
        self.assertEqual(find_swiped_words("Cat", ["cat", "Cat"]), ["Cat"])
        self.assertEqual(find_swiped_words("caf\u00e9", ["\u00e9", "cafe"]), ["\u00e9"])

    def test_empty_inputs(self):
        self.assertEqual(self.both("", ["a"]), ([], []))
        self.assertEqual(self.both("abc", []), ([], []))

    def test_bad_word_lists(self):
        for bad in ("cat", ["cat", ""], ["cat", None], [7]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    find_swiped_words("cat", bad)
                with self.assertRaises(ValueError):
                    find_swiped_words_with_doubles("cat", bad)
                with self.assertRaises(ValueError):
                    SwipeDictionary(bad)

    def test_generator_is_accepted(self):
        self.assertEqual(find_swiped_words("cat", (w for w in ["at", "ca"])), ["at", "ca"])


class DictionaryTests(unittest.TestCase):
    def test_calls_do_not_affect_each_other(self):
        d = SwipeDictionary(["cat", "sat", "google"])
        first = d.find("cxsasert")
        self.assertEqual(first, ["cat", "sat"])
        first.append("changed")
        self.assertEqual(d.find("cxsasert"), ["cat", "sat"])
        self.assertEqual(d.find("gokgle", reuse_doubles=True), ["google"])
        self.assertEqual(d.find("gokgle"), [])

    def test_later_changes_to_the_list_have_no_effect(self):
        words = ["cat"]
        d = SwipeDictionary(words)
        words.append("at")
        self.assertEqual(d.find("cat"), ["cat"])

    def test_many_threads_share_one_dictionary(self):
        rng = random.Random(1)
        words = ["".join(rng.choices("abcd", k=rng.randint(1, 5))) for _ in range(60)]
        swipes = ["".join(rng.choices("abcd", k=8)) for _ in range(40)]
        d = SwipeDictionary(words)
        want = [d.find(s) for s in swipes]
        got = [None] * 8

        def work(slot):
            got[slot] = [d.find(s) for s in swipes]

        threads = [threading.Thread(target=work, args=(slot,)) for slot in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(got, [want] * 8)


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(128)
        for _ in range(500):
            letters = rng.choice(["ab", "abc", "abcde"])
            swipe = "".join(rng.choices(letters, k=rng.randint(0, 7)))
            words = [
                "".join(rng.choices(letters, k=rng.randint(1, 4)))
                for _ in range(rng.randint(0, 8))
            ]
            self.assertEqual(find_swiped_words(swipe, words), brute(swipe, words), (swipe, words))
            self.assertEqual(
                find_swiped_words_with_doubles(swipe, words),
                brute(swipe, words, doubles=True),
                (swipe, words),
            )


class ScaleTests(unittest.TestCase):
    def test_many_ways_stay_fast(self):
        # A search that follows every choice would try C(3000, 1500) index sets.
        begin = time.perf_counter()
        swipe = "a" * 3000
        self.assertEqual(find_swiped_words(swipe, ["a" * 1500 + "b", "a" * 3000]), ["a" * 3000])
        self.assertLess(time.perf_counter() - begin, 2)

    def test_long_word_needs_no_deep_call_stack(self):
        word = "ab" * 20_000
        self.assertEqual(find_swiped_words(word, [word, word + "a"]), [word])


if __name__ == "__main__":
    unittest.main()
