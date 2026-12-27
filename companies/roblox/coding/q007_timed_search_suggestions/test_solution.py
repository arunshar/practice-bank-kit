"""Tests for q007. They import only from the module solution."""

import json
import random
import unittest

from solution import SearchSuggester, autocomplete, autocomplete_batch, solve

LOG = ["apple", "app", "apple", "apply", "banana", "app", "app"]
LOG_TIMES = [1, 2, 3, 4, 5, 6, 7]
REQUESTS = ["app", "app", "app", "b", "c"]
REQUEST_TIMES = [3, 6, 7, 5, 10]
EXPECTED = [["apple", "app"], ["apple", "app"], ["app", "apple"], ["banana"], []]


def brute(queries, times, prefix, limit_time=None, k=None):
    """Answer one request by looking at the definition directly."""
    usable = [
        (q, t)
        for q, t in zip(queries, times)
        if q[: len(prefix)] == prefix and (limit_time is None or t <= limit_time)
    ]
    rows = []
    for text in {q for q, _ in usable}:
        own = [t for q, t in usable if q == text]
        rows.append((-len(own), min(own), text))
    ranked = [text for _, _, text in sorted(rows)]
    return ranked if k is None else ranked[:k]


def random_log(rng, size, letters="ab", longest=4, last_time=12):
    queries = [
        "".join(rng.choice(letters) for _ in range(rng.randint(1, longest)))
        for _ in range(size)
    ]
    return queries, [rng.randint(0, last_time) for _ in range(size)]


class TimedTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(
            autocomplete(LOG, LOG_TIMES, REQUESTS, REQUEST_TIMES, 2), EXPECTED
        )

    def test_unsorted_log(self):
        self.assertEqual(
            autocomplete(
                ["cat", "car", "car", "cat"], [9, 4, 8, 2], ["ca"] * 3, [9, 8, 1], 5
            ),
            [["cat", "car"], ["car", "cat"], []],
        )

    def test_full_tie_and_empty_prefix(self):
        self.assertEqual(
            autocomplete(["bee", "ant"], [3, 3], ["", ""], [3, 2], 1), [["ant"], []]
        )

    def test_zero_results(self):
        self.assertEqual(
            autocomplete(LOG, LOG_TIMES, REQUESTS, REQUEST_TIMES, 0), [[]] * 5
        )

    def test_time_is_inclusive(self):
        self.assertEqual(
            autocomplete(["x"], [5], ["x"] * 3, [4, 5, 6], 1), [[], ["x"], ["x"]]
        )

    def test_time_zero(self):
        self.assertEqual(autocomplete(["x"], [0], ["x"], [0], 1), [["x"]])

    def test_same_text_and_time_counts_twice(self):
        self.assertEqual(
            autocomplete(["b", "a", "b"], [2, 1, 2], [""], [2], 2), [["b", "a"]]
        )

    def test_first_time_and_not_latest_time_breaks_ties(self):
        # "b" is first at 1 and last at 9. "a" is first at 2 and last at 3.
        self.assertEqual(
            autocomplete(["b", "a", "a", "b"], [1, 2, 3, 9], [""], [9], 2),
            [["b", "a"]],
        )

    def test_prefix_longer_than_query(self):
        self.assertEqual(autocomplete(["ab"], [1], ["abc", "ab"], [1, 1], 3),
                         [[], ["ab"]])

    def test_match_only_at_the_start(self):
        self.assertEqual(autocomplete(["xab"], [1], ["ab"], [1], 3), [[]])

    def test_shorter_text_first_in_a_full_tie(self):
        self.assertEqual(
            autocomplete(["abc", "ab"], [1, 1], ["a"], [1], 2), [["ab", "abc"]]
        )

    def test_text_outside_the_limit_can_return(self):
        # With one place, "c" is pushed out twice before it wins.
        queries = ["a", "c", "a", "c", "c"]
        self.assertEqual(
            autocomplete(queries, [1, 2, 3, 4, 5], [""] * 5, [1, 2, 3, 4, 5], 1),
            [["a"], ["a"], ["a"], ["a"], ["c"]],
        )

    def test_dropped_text_returns_on_an_equal_count(self):
        # At time 4 both texts have two searches, and "b" was first.
        self.assertEqual(
            autocomplete(["b", "a", "a", "b"], [1, 2, 3, 4], [""] * 4, [4, 3, 2, 1], 1),
            [["b"], ["a"], ["b"], ["b"]],
        )

    def test_empty_inputs(self):
        self.assertEqual(autocomplete([], [], [], [], 3), [])
        self.assertEqual(autocomplete([], [], ["a", ""], [1, 1], 3), [[], []])
        self.assertEqual(autocomplete(["a"], [1], [], [], 3), [])

    def test_case_spaces_and_other_characters(self):
        self.assertEqual(
            autocomplete(["Ab", "ab", "a b", "é"], [1] * 4, ["a", "A", "é"], [1] * 3, 9),
            [["a b", "ab"], ["Ab"], ["é"]],
        )

    def test_inputs_unchanged_and_results_independent(self):
        queries, times = ["b", "a"], [2, 1]
        prefixes, at = ["", ""], [2, 2]
        answer = autocomplete(queries, times, prefixes, at, 2)
        answer[0].append("changed")
        self.assertEqual(answer[1], ["a", "b"])
        self.assertEqual((queries, times, prefixes, at), (["b", "a"], [2, 1], ["", ""], [2, 2]))

    def test_bad_input(self):
        bad = [
            (["a"], [], ["a"], [1], 1),
            (["a"], [1], ["a"], [], 1),
            (["a"], [1], ["a"], [1, 2], 1),
            ([""], [1], ["a"], [1], 1),
            (["a"], [-1], ["a"], [1], 1),
            (["a"], [1], ["a"], [-1], 1),
            (["a"], [1.5], ["a"], [1], 1),
            (["a"], [1], ["a"], ["1"], 1),
            (["a"], [1], [None], [1], 1),
            (["a"], [1], ["a"], [1], -1),
            (["a"], [1], ["a"], [1], True),
            (["a"], [1], ["a"], [1], None),
        ]
        for args in bad:
            with self.subTest(args=args), self.assertRaises(ValueError):
                autocomplete(*args)

    def test_bad_input_with_zero_results(self):
        with self.assertRaises(ValueError):
            autocomplete(["a"], [], ["a"], [1], 0)

    def test_long_text(self):
        text = "a" * 5000
        self.assertEqual(
            autocomplete([text], [1], [text, text + "a"], [1, 1], 1), [[text], []]
        )

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(1500):
            queries, times = random_log(rng, rng.randint(0, 14))
            prefixes = [
                "".join(rng.choice("ab") for _ in range(rng.randint(0, 4)))
                for _ in range(rng.randint(0, 6))
            ]
            at = [rng.randint(0, 13) for _ in prefixes]
            k = rng.randint(0, 5)
            self.assertEqual(
                autocomplete(queries, times, prefixes, at, k),
                [brute(queries, times, p, t, k) for p, t in zip(prefixes, at)],
                (queries, times, prefixes, at, k),
            )

    def test_practice_limits(self):
        rng = random.Random(8)
        queries, times = random_log(rng, 2000, "abc", 100, 10**9)
        prefixes = [q[: rng.randint(0, 4)] for q in queries]
        at = [rng.randint(0, 10**9) for _ in prefixes]
        answer = autocomplete(queries, times, prefixes, at, 2000)
        for j in range(0, 2000, 400):
            self.assertEqual(answer[j], brute(queries, times, prefixes[j], at[j]))


class BatchTests(unittest.TestCase):
    ROBLOX = ["roblox studio", "roblox", "roadblocks", "roblox studio",
              "roblox game", "roblox"]

    def test_source_examples(self):
        family = ["roblox", "roblox studio", "roblox game"]
        self.assertEqual(
            autocomplete_batch(
                self.ROBLOX, [5, 1, 7, 3, 4, 2], ["rob", "robl", "road", "x"]
            ),
            [family, family, ["roadblocks"], []],
        )
        self.assertEqual(
            autocomplete_batch(
                ["alpha", "alpine", "alpha", "alpine"], [10, 3, 2, 8], ["al"]
            ),
            [["alpha", "alpine"]],
        )
        self.assertEqual(
            autocomplete_batch(["aba", "abb", "aba", "abb"], [1, 1, 5, 7], ["ab"]),
            [["aba", "abb"]],
        )

    def test_limit(self):
        args = (self.ROBLOX, [5, 1, 7, 3, 4, 2], ["rob", ""])
        self.assertEqual(autocomplete_batch(*args, k=0), [[], []])
        self.assertEqual(autocomplete_batch(*args, k=1), [["roblox"], ["roblox"]])

    def test_empty_and_independent(self):
        self.assertEqual(autocomplete_batch([], [], ["", "a"]), [[], []])
        answer = autocomplete_batch(["a"], [1], ["a", "a"])
        answer[0].clear()
        self.assertEqual(answer[1], ["a"])

    def test_bad_input(self):
        for args in [
            (["a"], [], ["a"]),
            ([""], [1], ["a"]),
            (["a"], [-1], ["a"]),
            (["a"], [1], [3]),
            (["a"], [1], ["a"], -1),
        ]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                autocomplete_batch(*args)

    def test_random_against_brute_force(self):
        rng = random.Random(9)
        for _ in range(800):
            queries, times = random_log(rng, rng.randint(0, 14), "a b", 4, 5)
            prefixes = ["", "a", "b", "a ", "ab", "bb"]
            k = rng.choice([None, 0, 1, 2, 3])
            self.assertEqual(
                autocomplete_batch(queries, times, prefixes, k),
                [brute(queries, times, p, None, k) for p in prefixes],
                (queries, times, k),
            )


class SolveTests(unittest.TestCase):
    def setUp(self):
        self.data = {
            "searchQueries": LOG,
            "searchTimestamps": LOG_TIMES,
            "prefixes": REQUESTS,
            "prefixTimestamps": REQUEST_TIMES,
            "resultCount": 2,
        }

    def test_source_example(self):
        self.assertEqual(
            solve(json.dumps(self.data)),
            '[["apple","app"],["apple","app"],["app","apple"],["banana"],[]]',
        )

    def test_extra_field_is_ignored(self):
        self.data["note"] = 1
        self.assertEqual(json.loads(solve(json.dumps(self.data))), EXPECTED)

    def test_other_characters_are_escaped(self):
        self.data.update(searchQueries=["\u00e9"], searchTimestamps=[1],
                         prefixes=["\u00e9"], prefixTimestamps=[1])
        self.assertEqual(solve(json.dumps(self.data)), '[["\\u00e9"]]')

    def test_very_deep_nesting_is_bad_text(self):
        for text in ["[" * 200_000, '{"searchQueries":' * 200_000]:
            with self.assertRaises(ValueError):
                solve(text)

    def test_bad_text(self):
        for text in ["", "{", "[]", "3", "{}"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)
        for name in list(self.data):
            missing = {key: v for key, v in self.data.items() if key != name}
            with self.subTest(missing=name), self.assertRaises(ValueError):
                solve(json.dumps(missing))
            with self.subTest(wrong=name), self.assertRaises(ValueError):
                solve(json.dumps({**self.data, name: "text"}))


class LiveTests(unittest.TestCase):
    def test_source_example_as_a_stream(self):
        live = SearchSuggester(2)
        seen = {}
        for query, time in zip(LOG, LOG_TIMES):
            live.record(query, time)
            seen[time] = (live.suggest("app"), live.suggest("b"), live.suggest("c"))
        self.assertEqual(seen[3][0], EXPECTED[0])
        self.assertEqual(seen[6][0], EXPECTED[1])
        self.assertEqual(seen[7][0], EXPECTED[2])
        self.assertEqual(seen[5][1], EXPECTED[3])
        self.assertEqual(seen[7][2], EXPECTED[4])

    def test_late_record_moves_the_first_time(self):
        live = SearchSuggester(1)
        for query, time in [("a", 5), ("b", 6), ("a", 7), ("b", 1)]:
            live.record(query, time)
        self.assertEqual(live.suggest(""), ["b"])

    def test_empty_zero_and_independent(self):
        live = SearchSuggester(1)
        self.assertEqual(live.suggest(""), [])
        live.record("ab", 1)
        live.suggest("a").clear()
        self.assertEqual(live.suggest("a"), ["ab"])
        self.assertEqual(live.suggest("abc"), [])
        none = SearchSuggester(0)
        none.record("a", 1)
        self.assertEqual(none.suggest("a"), [])

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            SearchSuggester(-1)
        live = SearchSuggester(1)
        for args in [("", 1), ("a", -1), ("a", True), (None, 1)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                live.record(*args)
        with self.assertRaises(ValueError):
            live.suggest(None)
        self.assertEqual(live.suggest(""), [])

    def test_random_against_brute_force(self):
        rng = random.Random(10)
        for _ in range(300):
            queries, times = random_log(rng, 14, "ab", 3, 6)
            k = rng.randint(0, 4)
            live = SearchSuggester(k)
            for n, (query, time) in enumerate(zip(queries, times), 1):
                live.record(query, time)
                for prefix in ("", "a", "ab", "bab"):
                    self.assertEqual(
                        live.suggest(prefix),
                        brute(queries[:n], times[:n], prefix, None, k),
                        (queries[:n], times[:n], prefix, k),
                    )


if __name__ == "__main__":
    unittest.main()
