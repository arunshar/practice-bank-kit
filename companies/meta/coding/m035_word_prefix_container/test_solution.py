"""Tests for m035. They import only from the module named solution."""
import random
import tracemalloc
import unittest

from solution import (AlternativeWordContainer, BaselineWordContainer,
                      WordContainer, compare_containers, run_benchmark,
                      run_commands, solve)

CONTAINERS = (BaselineWordContainer, WordContainer, AlternativeWordContainer)


def brute_force(words, text):
    """Compare each stored word with the front of text, letter by letter."""
    for word in words:
        if len(word) <= len(text) and all(
                word[i] == text[i] for i in range(len(word))):
            return True
    return False


class AlwaysNo:
    """A wrong container, used to check that the comparison notices it."""

    def add(self, word):
        pass

    def query(self, text):
        return False


class ContainerTests(unittest.TestCase):
    def check(self, words, expected):
        for container_type in CONTAINERS:
            container = container_type()
            for word in words:
                container.add(word)
            for text, answer in expected.items():
                with self.subTest(container=container_type.__name__, text=text):
                    self.assertIs(container.query(text), answer)

    def test_empty_container(self):
        self.check([], {"a": False, "": False})

    def test_word_equal_to_query(self):
        self.check(["car"], {"car": True})

    def test_word_shorter_than_query(self):
        self.check(["car"], {"cart": True, "carpet": True})

    def test_query_shorter_than_word(self):
        self.check(["car"], {"ca": False, "c": False, "": False})

    def test_match_must_start_at_the_front(self):
        self.check(["car"], {"scar": False, "oscars": False})

    def test_last_letter_differs(self):
        self.check(["car"], {"cat": False, "cab": False})

    def test_shorter_word_added_after_longer(self):
        self.check(["carpet", "car"], {"cart": True, "carpet": True, "ca": False})

    def test_longer_word_added_after_shorter(self):
        self.check(["car", "carpet"], {"cart": True, "carpet": True, "ca": False})

    def test_duplicates(self):
        self.check(["go", "go"], {"gone": True, "g": False})

    def test_words_are_not_joined(self):
        self.check(["ab", "cd"], {"abcd": True, "cdab": True, "acd": False,
                                  "bcd": False})

    def test_empty_word_matches_everything(self):
        self.check([""], {"": True, "a": True, "zebra": True})

    def test_empty_word_among_others(self):
        self.check(["dog", ""], {"": True, "cat": True})

    def test_other_characters_and_case(self):
        self.check(["\u00e9t", "A1"], {"\u00e9t\u00e9": True, "et": False,
                                       "A1b": True, "a1b": False})

    def test_answer_changes_after_add(self):
        for container_type in CONTAINERS:
            with self.subTest(container=container_type.__name__):
                container = container_type()
                self.assertIs(container.query("apple"), False)
                container.add("app")
                self.assertIs(container.query("apple"), True)
                self.assertIs(container.query("ap"), False)

    def test_containers_do_not_share_state(self):
        for container_type in CONTAINERS:
            with self.subTest(container=container_type.__name__):
                first, second = container_type(), container_type()
                first.add("a")
                self.assertIs(second.query("a"), False)

    def test_non_string_is_rejected(self):
        for container_type in CONTAINERS:
            for bad in (None, 5, b"a", ["a"]):
                with self.subTest(container=container_type.__name__, bad=bad):
                    container = container_type()
                    with self.assertRaises(ValueError):
                        container.add(bad)
                    with self.assertRaises(ValueError):
                        container.query(bad)

    def test_one_very_long_word(self):
        word = "a" * 100_000
        for container_type in (WordContainer, AlternativeWordContainer):
            with self.subTest(container=container_type.__name__):
                container = container_type()
                container.add(word)
                self.assertIs(container.query(word), True)
                self.assertIs(container.query(word[:-1]), False)
                self.assertIs(container.query(word[:-1] + "b"), False)

    def test_random_against_brute_force(self):
        rng = random.Random(35)
        for trial in range(400):
            containers = [container_type() for container_type in CONTAINERS]
            words = []
            low = 0 if trial % 10 == 0 else 1
            for _ in range(rng.randint(1, 40)):
                text = "".join(rng.choice("abc")
                               for _ in range(rng.randint(low, 7)))
                if rng.random() < 0.4:
                    words.append(text)
                    for container in containers:
                        container.add(text)
                else:
                    expected = brute_force(words, text)
                    for container in containers:
                        self.assertIs(container.query(text), expected,
                                      (type(container).__name__, words, text))


class CommandTests(unittest.TestCase):
    def test_question_example_one(self):
        text = ("7\nQUERY apple\nADD app\nQUERY apple\nQUERY ap\n"
                "QUERY app\nADD a\nQUERY ap\n")
        self.assertEqual(solve(text), "NO\nYES\nNO\nYES\nYES")

    def test_question_example_two(self):
        text = "5\nADD car\nADD car\nQUERY scar\nQUERY cat\nQUERY carpet"
        self.assertEqual(solve(text), "NO\nNO\nYES")

    def test_only_adds_gives_empty_output(self):
        self.assertEqual(solve("1\nADD a\n"), "")

    def test_smallest_query_input(self):
        self.assertEqual(solve("1\nQUERY a"), "NO")

    def test_windows_line_ends_and_trailing_blank_lines(self):
        self.assertEqual(solve("2\r\nADD a\r\nQUERY ab\r\n\r\n"), "YES")

    def test_bad_input_text(self):
        bad_texts = ("", "0", "0\n", "-1\nADD a", "+1\nADD a", "x\nADD a",
                     "\u0661\nADD a", "\u00b2\nADD a\nADD b", "2\nADD a",
                     "1\nADD a\nQUERY a", "1\n\nADD a", "2\nADD a\n\nQUERY a")
        for text in bad_texts:
            with self.subTest(text=text), self.assertRaises(ValueError):
                solve(text)

    def test_bad_commands(self):
        for command in ("", "ADD", "QUERY", "ADD a b", "add a", "DROP a", "a"):
            with self.subTest(command=command), self.assertRaises(ValueError):
                run_commands([command])

    def test_run_commands_uses_the_factory(self):
        commands = ["ADD a", "QUERY ab"]
        for container_type in CONTAINERS:
            self.assertEqual(run_commands(commands, container_type), ["YES"])
        self.assertEqual(run_commands(commands, AlwaysNo), ["NO"])
        self.assertEqual(run_commands(commands), ["YES"])
        self.assertEqual(run_commands([]), [])

    def test_full_size_input(self):
        # 100,000 one-letter adds and 100,000 one-letter queries: q = 200,000.
        lines = ["200000"] + ["ADD a"] * 100_000 + ["QUERY a", "QUERY b"] * 50_000
        self.assertEqual(solve("\n".join(lines)),
                         "\n".join(["YES", "NO"] * 50_000))


class BenchmarkTests(unittest.TestCase):
    COMMANDS = ["ADD ab", "QUERY abc", "QUERY a"]

    def test_result_fields(self):
        for container_type in CONTAINERS:
            result = run_benchmark(container_type, self.COMMANDS)
            self.assertEqual(result.answers, ["YES", "NO"])
            self.assertGreaterEqual(result.seconds, 0.0)
            self.assertGreater(result.peak_bytes, 0)

    def test_more_words_need_more_memory(self):
        # Equal lengths, so no word is a prefix of another word.
        many = [f"ADD w{number:04d}" for number in range(3000)]
        for container_type in CONTAINERS:
            small = run_benchmark(container_type, many[:1]).peak_bytes
            large = run_benchmark(container_type, many).peak_bytes
            self.assertGreater(large, small + 3000)

    def test_tracing_state_is_restored(self):
        self.assertFalse(tracemalloc.is_tracing())
        run_benchmark(WordContainer, self.COMMANDS)
        self.assertFalse(tracemalloc.is_tracing())
        tracemalloc.start()
        try:
            run_benchmark(WordContainer, self.COMMANDS)
            self.assertTrue(tracemalloc.is_tracing())
        finally:
            tracemalloc.stop()

    def test_unstable_container_is_reported(self):
        created = []

        class Unstable(AlwaysNo):
            def __init__(self):
                created.append(self)
                self.answer = len(created) % 2 == 0

            def query(self, text):
                return self.answer

        with self.assertRaises(ValueError):
            run_benchmark(Unstable, ["QUERY a"])

    def test_compare_keeps_names_and_order(self):
        results = compare_containers(
            {"slow": BaselineWordContainer, "one": WordContainer,
             "two": AlternativeWordContainer}, self.COMMANDS)
        self.assertEqual(list(results), ["slow", "one", "two"])
        for result in results.values():
            self.assertEqual(result.answers, ["YES", "NO"])

    def test_compare_reports_disagreement(self):
        with self.assertRaises(ValueError):
            compare_containers({"slow": BaselineWordContainer, "bad": AlwaysNo},
                               self.COMMANDS)

    def test_compare_needs_a_container(self):
        with self.assertRaises(ValueError):
            compare_containers({}, self.COMMANDS)


class AdversarialTests(unittest.TestCase):
    def test_short_queries_against_many_lengths(self):
        words = ["b" * (length - 1) + "c" for length in range(2, 400)]
        for container_type in CONTAINERS:
            with self.subTest(container=container_type.__name__):
                container = container_type()
                for word in words:
                    container.add(word)
                self.assertIs(container.query("b"), False)
                self.assertIs(container.query("c"), False)
                self.assertIs(container.query("bc"), True)
                self.assertIs(container.query("b" * 398 + "c"), True)
                self.assertIs(container.query("b" * 500), False)

    def test_skipped_longer_word_never_changes_an_answer(self):
        for container_type in CONTAINERS:
            with self.subTest(container=container_type.__name__):
                container = container_type()
                for word in ("ab", "abcd", "abcd", "a", "abz"):
                    container.add(word)
                answers = [container.query(t) for t in ("", "a", "ab", "abc", "b")]
                self.assertEqual(answers, [False, True, True, True, False])

    def test_letters_that_look_equal_are_different(self):
        # One accented character against a plain letter plus a combining mark.
        for container_type in CONTAINERS:
            with self.subTest(container=container_type.__name__):
                container = container_type()
                container.add("\u00e9")
                self.assertIs(container.query("e\u0301"), False)
                self.assertIs(container.query("\u00e9\U0001f600"), True)


if __name__ == "__main__":
    unittest.main()
