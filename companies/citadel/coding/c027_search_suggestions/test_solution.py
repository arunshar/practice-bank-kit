"""Tests for c027: product suggestions for each typed prefix."""
import random
import tracemalloc
import unittest

from solution import (
    LiveCatalog,
    SuggestionIndex,
    solve,
    suggested_by_popularity,
    suggested_products,
    suggested_products_low_memory,
)

SOURCE_PRODUCTS = ["mobile", "mouse", "moneypot", "monitor", "mousepad"]
SOURCE_ANSWER = [
    ["mobile", "moneypot", "monitor"],
    ["mobile", "moneypot", "monitor"],
    ["mouse", "mousepad"],
    ["mouse", "mousepad"],
    ["mouse", "mousepad"],
]

EXAMPLES = [
    (SOURCE_PRODUCTS, "mouse", SOURCE_ANSWER),
    (["havana"], "tatiana", [[], [], [], [], [], [], []]),
    (["cat", "car"], "cards", [["car", "cat"], ["car", "cat"], ["car"], [], []]),
    (["ab", "a", "abc", "b"], "ab", [["a", "ab", "abc"], ["ab", "abc"]]),
    (["pen", "pen", "pencil"], "pen", [["pen", "pen", "pencil"]] * 3),
]


def by_index(products, word, limit=3):
    return SuggestionIndex(products, limit).suggest(word)


def by_live_catalog(products, word, limit=3):
    return LiveCatalog(products, limit).suggest(word)


# Every one of these must give the same answers.
SOLVERS = [suggested_products, by_index, suggested_products_low_memory, by_live_catalog]


def brute_force(products, word, limit=3):
    """Filter and sort the whole list again for each prefix."""
    answer = []
    for length in range(1, len(word) + 1):
        prefix = word[:length]
        answer.append(sorted(p for p in products if p[:length] == prefix)[:limit])
    return answer


def brute_force_popularity(scores, word, limit=3):
    answer = []
    for length in range(1, len(word) + 1):
        pool = [p for p in scores if p[:length] == word[:length]]
        pool.sort(key=lambda p: (-scores[p], p))
        answer.append(pool[:limit])
    return answer


def random_text(rng, alphabet, longest):
    return "".join(rng.choice(alphabet) for _ in range(rng.randint(1, longest)))


class SameAnswerTests(unittest.TestCase):
    def test_examples(self):
        for solver in SOLVERS:
            with self.subTest(solver=solver.__name__):
                for products, word, expected in EXAMPLES:
                    self.assertEqual(solver(products, word), expected)

    def test_word_longer_than_every_name(self):
        for solver in SOLVERS:
            with self.subTest(solver=solver.__name__):
                self.assertEqual(solver(["a"], "aaa"), [["a"], [], []])

    def test_match_does_not_resume_after_a_miss(self):
        # "xbc" shares later characters with the word but not the first one.
        for solver in SOLVERS:
            with self.subTest(solver=solver.__name__):
                self.assertEqual(solver(["xbc", "ac"], "abc"), [["ac"], [], []])

    def test_exactly_three_and_four_matches(self):
        for solver in SOLVERS:
            with self.subTest(solver=solver.__name__):
                self.assertEqual(solver(["ac", "ab", "aa"], "a"), [["aa", "ab", "ac"]])
                self.assertEqual(solver(["ad", "ac", "ab", "aa"], "a"), [["aa", "ab", "ac"]])

    def test_limits(self):
        names = ["ac", "ab", "aa", "b"]
        for solver in SOLVERS:
            with self.subTest(solver=solver.__name__):
                self.assertEqual(solver(names, "ab", 1), [["aa"], ["ab"]])
                self.assertEqual(solver(names, "ab", 9), [["aa", "ab", "ac"], ["ab"]])

    def test_repeated_names_fill_the_limit(self):
        for solver in SOLVERS:
            with self.subTest(solver=solver.__name__):
                self.assertEqual(solver(["b", "a", "a", "a", "a"], "a"), [["a", "a", "a"]])

    def test_empty_catalog(self):
        for solver in SOLVERS:
            with self.subTest(solver=solver.__name__):
                self.assertEqual(solver([], "ab"), [[], []])

    def test_other_characters_use_character_code_order(self):
        names = ["a-1", "aB", "ab", "a é", "a\u0661"]
        for solver in SOLVERS:
            with self.subTest(solver=solver.__name__):
                self.assertEqual(solver(names, "ab"), [["a é", "a-1", "aB"], ["ab"]])

    def test_neighbours_in_sorted_order_do_not_leak_in(self):
        # In sorted order these names surround the block for each prefix.
        names = ["az", "b", "ba", "bz", "c", "bb" + chr(0x10FFFF)]
        want = [["b", "ba", "bb" + chr(0x10FFFF)], ["bb" + chr(0x10FFFF)], []]
        for solver in SOLVERS:
            with self.subTest(solver=solver.__name__):
                self.assertEqual(solver(names, "bbb"), want)

    def test_names_longer_than_the_word_keep_their_full_order(self):
        # The names differ only after the last typed character.
        names = ["aaz", "aay", "aa", "aax", "aaw"]
        for solver in SOLVERS:
            with self.subTest(solver=solver.__name__):
                self.assertEqual(solver(names, "aa"), [["aa", "aaw", "aax"]] * 2)

    def test_input_is_not_changed(self):
        for solver in SOLVERS:
            with self.subTest(solver=solver.__name__):
                products = ["b", "a", "ab"]
                solver(products, "ab")
                self.assertEqual(products, ["b", "a", "ab"])

    def test_result_lists_are_independent(self):
        for solver in SOLVERS:
            with self.subTest(solver=solver.__name__):
                result = solver(["aaa", "aab"], "aax")
                self.assertEqual(result, [["aaa", "aab"], ["aaa", "aab"], []])
                result[0].clear()
                self.assertEqual(result[1], ["aaa", "aab"])
                misses = solver(["b"], "aaa")
                misses[0].append("changed")
                self.assertEqual(misses[1:], [[], []])

    def test_bad_input(self):
        for solver in SOLVERS:
            with self.subTest(solver=solver.__name__):
                for products, word, limit in [
                    (["a", ""], "a", 3),
                    (["a"], "", 3),
                    ([], "", 3),
                    (["a"], "a", 0),
                    (["a"], "a", -1),
                ]:
                    with self.assertRaises(ValueError):
                        solver(products, word, limit)

    def test_random_against_brute_force(self):
        for solver in SOLVERS:
            with self.subTest(solver=solver.__name__):
                rng = random.Random(27)
                for _ in range(1500):
                    alphabet = rng.choice(["a", "ab", "abc"])
                    products = [
                        random_text(rng, alphabet, 6) for _ in range(rng.randint(0, 12))
                    ]
                    word = random_text(rng, alphabet, 7)
                    limit = rng.randint(1, 5)
                    self.assertEqual(
                        solver(products, word, limit),
                        brute_force(products, word, limit),
                        (products, word, limit),
                    )

    def test_long_strings(self):
        # Deep inputs: recursion on characters would pass Python's default limit.
        products = ["a" * length for length in range(3000, 2900, -1)]
        for solver in SOLVERS:
            with self.subTest(solver=solver.__name__):
                result = solver(products, "a" * 1000)
                self.assertEqual(len(result), 1000)
                expected = ["a" * 2901, "a" * 2902, "a" * 2903]
                self.assertTrue(all(row == expected for row in result))


class SolveTests(unittest.TestCase):
    def test_source_example(self):
        text = "5\nmobile\nmouse\nmoneypot\nmonitor\nmousepad\nmouse\n"
        self.assertEqual(
            solve(text),
            '[["mobile", "moneypot", "monitor"], ["mobile", "moneypot", "monitor"], '
            '["mouse", "mousepad"], ["mouse", "mousepad"], ["mouse", "mousepad"]]',
        )

    def test_no_match_and_windows_line_ends(self):
        self.assertEqual(solve("1\r\nb\r\nab\r\n"), "[[], []]")

    def test_bad_text(self):
        for text in [
            "",
            "0\na",
            "-1\na\nb",
            "x\na\nb",
            "\u0661\na\nb",  # An Arabic-Indic digit one.
            "2\na\nb",
            "1\na\nb\nc",
            "1\na",
        ]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)


class SuggestionIndexTests(unittest.TestCase):
    def test_many_words_and_no_leaked_state(self):
        index = SuggestionIndex(SOURCE_PRODUCTS)
        index.suggest("mouse")[0].clear()
        self.assertEqual(index.suggest("mouse"), SOURCE_ANSWER)
        self.assertEqual(index.suggest("x"), [[]])
        # This word is longer than any name and shares a full name.
        self.assertEqual(
            index.suggest("mousepads"),
            SOURCE_ANSWER + [["mousepad"]] * 3 + [[]],
        )

    def test_later_changes_to_the_input_do_not_matter(self):
        products = ["a"]
        index = SuggestionIndex(products)
        products.append("aa")
        self.assertEqual(index.suggest("a"), [["a"]])


class LowMemoryTests(unittest.TestCase):
    def test_extra_memory_stays_small(self):
        rng = random.Random(5)
        products = [random_text(rng, "ab", 1) + "ab" * 500 for _ in range(1000)]
        word = "a" + "ab" * 499 + "a"
        tracemalloc.start()
        try:
            result = suggested_products_low_memory(products, word)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertEqual(len(result), len(word))
        self.assertLess(peak, 1_000_000)


class PopularityTests(unittest.TestCase):
    def test_score_then_name(self):
        scores = {"mouse": 5, "mobile": 1, "monitor": 5, "moneypot": 9, "mousepad": -2}
        self.assertEqual(
            suggested_by_popularity(scores, "mou"),
            [
                ["moneypot", "monitor", "mouse"],
                ["moneypot", "monitor", "mouse"],
                ["mouse", "mousepad"],
            ],
        )

    def test_bad_input_and_empty_catalog(self):
        self.assertEqual(suggested_by_popularity({}, "ab"), [[], []])
        for scores, word, limit in [({"": 1}, "a", 3), ({"a": 1}, "", 3), ({"a": 1}, "a", 0)]:
            with self.assertRaises(ValueError):
                suggested_by_popularity(scores, word, limit)

    def test_random_against_brute_force(self):
        rng = random.Random(270)
        for _ in range(1500):
            scores = {
                random_text(rng, "ab", 5): rng.randint(-2, 2)
                for _ in range(rng.randint(0, 12))
            }
            word = random_text(rng, "ab", 6)
            limit = rng.randint(1, 4)
            self.assertEqual(
                suggested_by_popularity(scores, word, limit),
                brute_force_popularity(scores, word, limit),
            )


class LiveCatalogTests(unittest.TestCase):
    def test_add_and_remove_one_copy(self):
        catalog = LiveCatalog()
        catalog.add("pen")
        catalog.add("pen")
        self.assertEqual(catalog.suggest("p"), [["pen", "pen"]])
        catalog.remove("pen")
        self.assertEqual(catalog.suggest("p"), [["pen"]])
        catalog.remove("pen")
        self.assertEqual(catalog.suggest("p"), [[]])

    def test_bad_changes(self):
        catalog = LiveCatalog(["b"])
        with self.assertRaises(ValueError):
            catalog.add("")
        for missing in ["a", "bb", "c"]:
            with self.assertRaises(KeyError):
                catalog.remove(missing)
        self.assertEqual(catalog.suggest("b"), [["b"]])

    def test_random_changes_against_brute_force(self):
        rng = random.Random(2700)
        catalog, names = LiveCatalog(), []
        for _ in range(3000):
            if names and rng.random() < 0.45:
                name = names.pop(rng.randrange(len(names)))
                catalog.remove(name)
            else:
                name = random_text(rng, "abc", 4)
                names.append(name)
                catalog.add(name)
            word = random_text(rng, "abc", 5)
            self.assertEqual(catalog.suggest(word), brute_force(names, word))


if __name__ == "__main__":
    unittest.main()
