import random
import unittest

from solution import (
    RankedTrie,
    SubstringIndex,
    WordTrie,
    search_prefix_sorted,
)

SOURCE_WORDS = ["apple", "app", "apricot", "banana"]


def random_word(rng, low=1, high=6, letters="abc"):
    return "".join(rng.choices(letters, k=rng.randint(low, high)))


def one_edit_set(text, letters):
    """List every string within one edit, straight from the definition."""
    near = {text}
    for i in range(len(text) + 1):
        for char in letters:
            near.add(text[:i] + char + text[i:])
            if i < len(text):
                near.add(text[:i] + char + text[i + 1 :])
        if i < len(text):
            near.add(text[:i] + text[i + 1 :])
    return near


class PrefixTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(
            WordTrie(SOURCE_WORDS).search_prefix("ap"), ["app", "apple", "apricot"]
        )

    def test_edges(self):
        trie = WordTrie(SOURCE_WORDS)
        self.assertEqual(trie.search_prefix(""), sorted(SOURCE_WORDS))
        self.assertEqual(trie.search_prefix("banana"), ["banana"])
        self.assertEqual(trie.search_prefix("bananas"), [])
        self.assertEqual(trie.search_prefix("x"), [])
        self.assertEqual(WordTrie().search_prefix(""), [])
        self.assertEqual(WordTrie(["a", "a"]).search_prefix("a"), ["a"])

    def test_contains_needs_the_end_mark(self):
        trie = WordTrie(["apple"])
        self.assertTrue(trie.contains("apple"))
        self.assertFalse(trie.contains("app"))
        self.assertFalse(trie.contains(""))

    def test_order_is_by_character_code(self):
        words = ["é", "z", "Z", "a", "a-b", "ab"]
        self.assertEqual(WordTrie(words).search_prefix(""), sorted(words))

    def test_limit(self):
        trie = WordTrie(SOURCE_WORDS)
        self.assertEqual(trie.search_prefix("ap", 2), ["app", "apple"])
        self.assertEqual(trie.search_prefix("ap", 9), ["app", "apple", "apricot"])

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            WordTrie([""])
        for bad in (0, -1):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                WordTrie(["a"]).search_prefix("a", bad)
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                WordTrie(["a"]).suggest_each_prefix("a", bad)

    def test_very_long_word(self):
        word = "a" * 20000
        trie = WordTrie([word, "a"])
        self.assertEqual(trie.search_prefix("a"), ["a", word])
        self.assertTrue(trie.delete(word))
        self.assertEqual(trie.search_prefix("a"), ["a"])

    def test_random_against_brute_force(self):
        rng = random.Random(115)
        for _ in range(600):
            words = [random_word(rng) for _ in range(rng.randint(0, 25))]
            prefix = random_word(rng, low=0, high=4)
            expected = sorted({w for w in words if w[: len(prefix)] == prefix})
            limit = rng.randint(1, 5)
            trie = WordTrie(words)
            self.assertEqual(trie.search_prefix(prefix), expected)
            self.assertEqual(trie.search_prefix(prefix, limit), expected[:limit])
            self.assertEqual(
                search_prefix_sorted(sorted(set(words)), prefix), expected
            )


class SuggestTests(unittest.TestCase):
    def test_small_case(self):
        trie = WordTrie(SOURCE_WORDS + ["apt"])
        self.assertEqual(
            trie.suggest_each_prefix("appx"),
            [["app", "apple", "apricot"]] * 2 + [["app", "apple"], []],
        )
        self.assertEqual(trie.suggest_each_prefix(""), [])

    def test_no_match_after_a_miss(self):
        # "xbc" must not come back after "ab" has failed.
        self.assertEqual(
            WordTrie(["xbc", "ac"]).suggest_each_prefix("abc"), [["ac"], [], []]
        )

    def test_random_against_brute_force(self):
        rng = random.Random(1268)
        for _ in range(500):
            words = {random_word(rng) for _ in range(rng.randint(0, 25))}
            typed = random_word(rng, low=0)
            limit = rng.randint(1, 4)
            expected = [
                sorted(w for w in words if w.startswith(typed[:i]))[:limit]
                for i in range(1, len(typed) + 1)
            ]
            self.assertEqual(
                WordTrie(words).suggest_each_prefix(typed, limit), expected
            )


class DeleteTests(unittest.TestCase):
    def test_shared_paths_survive(self):
        trie = WordTrie(["app", "apple"])
        self.assertTrue(trie.delete("app"))
        self.assertEqual(trie.search_prefix("a"), ["apple"])
        trie.insert("app")
        self.assertTrue(trie.delete("apple"))
        self.assertEqual(trie.search_prefix("a"), ["app"])
        self.assertEqual(trie.search_prefix("appl"), [])

    def test_absent_words(self):
        trie = WordTrie(["apple"])
        for word in ("app", "apples", "x", ""):
            with self.subTest(word=word):
                self.assertFalse(trie.delete(word))
        self.assertEqual(trie.search_prefix(""), ["apple"])

    def test_random_operations_and_no_dead_nodes(self):
        rng = random.Random(208)
        for _ in range(60):
            trie, model = WordTrie(), set()
            for _ in range(80):
                word = random_word(rng, high=4)
                if rng.random() < 0.5:
                    trie.insert(word)
                    model.add(word)
                else:
                    self.assertEqual(trie.delete(word), word in model)
                    model.discard(word)
                probe = random_word(rng, low=0, high=4)
                hits = sorted(w for w in model if w.startswith(probe))
                self.assertEqual(trie.search_prefix(probe), hits)
                self.assertEqual(trie.contains(probe), probe in model)
            # The limit relies on this: each node leads to a stored word.
            prefixes = {w[:i] for w in model for i in range(1, len(w) + 1)}
            self.assertEqual(trie.node_count(), len(prefixes))


class FuzzyTests(unittest.TestCase):
    def test_each_kind_of_edit(self):
        trie = WordTrie(["cat", "cart", "at", "cut", "act", "dog"])
        # "act" needs two edits, because a swap is not a single edit here.
        self.assertEqual(trie.search_fuzzy("cat"), ["at", "cart", "cat", "cut"])

    def test_prefix_mode(self):
        trie = WordTrie(SOURCE_WORDS)
        self.assertEqual(
            trie.search_fuzzy("aqp", prefix=True), ["app", "apple", "apricot"]
        )
        self.assertEqual(trie.search_fuzzy("aqp"), ["app"])
        self.assertEqual(trie.search_fuzzy("a", prefix=True), sorted(SOURCE_WORDS))

    def test_empty_query(self):
        self.assertEqual(WordTrie(["a", "ab", "b"]).search_fuzzy(""), ["a", "b"])

    def test_random_against_brute_force(self):
        rng = random.Random(1)
        for _ in range(500):
            words = {random_word(rng) for _ in range(rng.randint(0, 25))}
            query = random_word(rng, low=0, high=5, letters="abcd")
            near = one_edit_set(query, "abcd")
            trie = WordTrie(words)
            self.assertEqual(
                trie.search_fuzzy(query), sorted(w for w in words if w in near)
            )
            self.assertEqual(
                trie.search_fuzzy(query, prefix=True),
                sorted(
                    w for w in words
                    if any(w[:i] in near for i in range(len(w) + 1))
                ),
            )


class RankedTests(unittest.TestCase):
    def test_counts_then_alphabet(self):
        trie = RankedTrie(2)
        for word, count in (("apple", 3), ("app", 3), ("apricot", 5), ("b", 9)):
            trie.add(word, count)
        self.assertEqual(trie.complete("ap"), ["apricot", "app"])
        self.assertEqual(trie.complete("ap", 1), ["apricot"])
        self.assertEqual(trie.complete(""), ["b", "apricot"])
        self.assertEqual(trie.complete("zz"), [])

    def test_a_word_pushed_out_can_return(self):
        trie = RankedTrie(1)
        trie.add("aa", 2)
        trie.add("ab", 3)
        self.assertEqual(trie.complete("a"), ["ab"])
        trie.add("aa", 2)
        self.assertEqual(trie.complete("a"), ["aa"])
        self.assertTrue(trie.remove("aa"))
        self.assertEqual(trie.complete("a"), ["ab"])
        self.assertFalse(trie.remove("aa"))

    def test_caller_cannot_change_the_index(self):
        trie = RankedTrie()
        trie.add("a")
        trie.complete("a").clear()
        self.assertEqual(trie.complete("a"), ["a"])

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            RankedTrie(0)
        trie = RankedTrie(2)
        for call in (
            lambda: trie.add(""),
            lambda: trie.add("a", 0),
            lambda: trie.complete("a", 3),
            lambda: trie.complete("a", 0),
        ):
            with self.assertRaises(ValueError):
                call()

    def test_random_operations_against_brute_force(self):
        rng = random.Random(642)
        for _ in range(80):
            limit = rng.randint(1, 4)
            trie, model = RankedTrie(limit), {}
            for _ in range(100):
                word = random_word(rng, high=4)
                if rng.random() < 0.65:
                    count = rng.randint(1, 4)
                    trie.add(word, count)
                    model[word] = model.get(word, 0) + count
                else:
                    self.assertEqual(trie.remove(word), word in model)
                    model.pop(word, None)
                prefix = random_word(rng, low=0, high=3)
                k = rng.randint(1, limit)
                expected = sorted(
                    (w for w in model if w.startswith(prefix)),
                    key=lambda w: (-model[w], w),
                )[:k]
                self.assertEqual(trie.complete(prefix, k), expected)


class SubstringTests(unittest.TestCase):
    def test_differs_from_prefix(self):
        index = SubstringIndex(SOURCE_WORDS)
        self.assertEqual(index.search("an"), ["banana"])
        self.assertEqual(WordTrie(SOURCE_WORDS).search_prefix("an"), [])
        self.assertEqual(index.search(""), sorted(SOURCE_WORDS))
        with self.assertRaises(ValueError):
            SubstringIndex(["a", ""])

    def test_random_against_brute_force(self):
        rng = random.Random(5)
        for _ in range(400):
            words = [random_word(rng) for _ in range(rng.randint(0, 20))]
            query = random_word(rng, low=0, high=4)
            self.assertEqual(
                SubstringIndex(words).search(query),
                sorted({w for w in words if query in w}),
            )


if __name__ == "__main__":
    unittest.main()
