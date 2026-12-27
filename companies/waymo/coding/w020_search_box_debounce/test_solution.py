"""Tests for w020. They import only from the module solution."""
import random
import unittest

from solution import (
    DebouncedSearchBox,
    debounce_searches,
    displayed_results,
    run_simulation,
    searches_with_max_wait,
)

SOURCE_EVENTS = [(0, "a"), (100, "ab"), (250, "abc"), (700, "abcd")]
SOURCE_TEXT = "300\n4\n0 a\n100 ab\n250 abc\n700 abcd\n"


def brute_searches(delay, events, max_wait=None):
    """Walk through every millisecond and handle input before searches."""
    by_time = dict(events)
    if not by_time:
        return []
    fired, first, last, text = [], None, None, ""
    for now in range(max(by_time) + delay + 1):
        if now in by_time:
            text, last = by_time[now], now
            if first is None:
                first = now
        if first is None:
            continue
        if now - last == delay or (max_wait is not None and now - first == max_wait):
            fired.append((now, text))
            first = None
    return fired


def brute_displayed(delay, events, latencies):
    """Walk through every millisecond, run searches first, then responses."""
    searches = brute_searches(delay, events)
    if not searches:
        return []
    shown, newest = [], -1
    for now in range(searches[-1][0] + max(latencies) + 1):
        for index, (sent, _) in enumerate(searches):
            if sent == now:
                newest = index
        for index, (sent, query) in enumerate(searches):
            if sent + latencies[index] == now and index == newest:
                shown.append((now, query))
    return shown


def random_case(rng):
    delay = rng.randint(1, 8)
    times = sorted(rng.sample(range(50), rng.randint(0, 14)))
    return delay, [(t, rng.choice(["", "a", "ab", "b", "\u00e9"])) for t in times]


class DebounceTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(
            debounce_searches(300, SOURCE_EVENTS), [(550, "abc"), (1000, "abcd")]
        )

    def test_bank_examples(self):
        cases = [
            (300, [(0, "a")], [(300, "a")]),
            (300, [(0, "a"), (300, "ab")], [(600, "ab")]),
            (300, [(0, "a"), (301, "ab")], [(300, "a"), (601, "ab")]),
            (1, [(0, "a"), (1, "ab"), (3, "abc")], [(2, "ab"), (4, "abc")]),
            (300, [], []),
        ]
        for delay, events, expected in cases:
            with self.subTest(events=events):
                self.assertEqual(debounce_searches(delay, events), expected)

    def test_repeated_and_empty_text_still_search(self):
        events = [(0, "a"), (10, "a"), (20, "")]
        self.assertEqual(debounce_searches(5, events), [(5, "a"), (15, "a"), (25, "")])

    def test_random_against_brute_force(self):
        rng = random.Random(20)
        for _ in range(1500):
            delay, events = random_case(rng)
            self.assertEqual(debounce_searches(delay, events), brute_searches(delay, events))

    def test_large_inputs(self):
        n = 100_000
        dense = [(i, "q") for i in range(n)]
        self.assertEqual(debounce_searches(100_000, dense), [(n - 1 + 100_000, "q")])
        sparse = [(i * 10_000, "q") for i in range(n)]
        self.assertEqual(
            debounce_searches(9_999, sparse), [(t + 9_999, "q") for t, _ in sparse]
        )

    def test_bad_delay(self):
        for delay in (0, -1, True, 1.5, "3", None):
            with self.subTest(delay=delay), self.assertRaises(ValueError):
                debounce_searches(delay, [(0, "a")])

    def test_bad_events(self):
        bad = [
            [(-1, "a")],
            [(5, "a"), (5, "b")],
            [(5, "a"), (4, "b")],
            [(True, "a")],
            [(1.0, "a")],
            [(0, "a b")],
            [(0, "a\nb")],
            [(0, None)],
        ]
        for events in bad:
            with self.subTest(events=events), self.assertRaises(ValueError):
                debounce_searches(3, events)


class TextFormTest(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(run_simulation(SOURCE_TEXT), "550 abc\n1000 abcd")

    def test_line_endings_and_trailing_blank_lines(self):
        text = SOURCE_TEXT.replace("\n", "\r\n") + "\r\n\n"
        self.assertEqual(run_simulation(text), "550 abc\n1000 abcd")

    def test_empty_query_and_no_events(self):
        self.assertEqual(run_simulation("5\n2\n0 a\n9\n"), "5 a\n14")
        self.assertEqual(run_simulation("5\n1\n9 \n"), "14")
        self.assertEqual(run_simulation("5\n0\n"), "")

    def test_bad_text(self):
        bad = [
            "",
            "300",
            "300\n2\n0 a\n",
            "300\n1\n0 a\n1 b\n",
            "0\n1\n0 a",
            "-3\n1\n0 a",
            "300\n-1\n",
            "300\n1\n-1 a",
            "300\n1\nx a",
            "300\n1\n0 a b",
            "300\n2\n5 a\n5 b",
            "\u0663\n1\n0 a",
            "300\n1\n\u0661 a",
        ]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                run_simulation(text)


class MaxWaitTest(unittest.TestCase):
    def test_bank_example(self):
        events = [(0, "a"), (200, "ab"), (400, "abc"), (600, "abcd")]
        self.assertEqual(
            searches_with_max_wait(300, 500, events), [(500, "abc"), (900, "abcd")]
        )

    def test_event_at_the_forced_time_is_handled_first(self):
        events = [(0, "a"), (200, "ab"), (400, "abc"), (500, "abcd")]
        self.assertEqual(searches_with_max_wait(300, 500, events), [(500, "abcd")])

    def test_event_at_the_normal_time_still_cancels(self):
        self.assertEqual(
            searches_with_max_wait(300, 900, [(0, "a"), (300, "ab")]), [(600, "ab")]
        )

    def test_random_against_brute_force(self):
        rng = random.Random(21)
        for _ in range(1500):
            delay, events = random_case(rng)
            max_wait = delay + rng.randint(0, 12)
            self.assertEqual(
                searches_with_max_wait(delay, max_wait, events),
                brute_searches(delay, events, max_wait),
            )

    def test_huge_wait_changes_nothing(self):
        self.assertEqual(
            searches_with_max_wait(300, 10**9, SOURCE_EVENTS),
            debounce_searches(300, SOURCE_EVENTS),
        )
        self.assertEqual(searches_with_max_wait(1, 1, []), [])

    def test_bad_arguments(self):
        for delay, max_wait in ((0, 5), (5, 4), (5, None), (1, True)):
            with self.subTest(max_wait=max_wait), self.assertRaises(ValueError):
                searches_with_max_wait(delay, max_wait, [(0, "a")])
        with self.assertRaises(ValueError):
            searches_with_max_wait(1, 2, [(3, "a"), (3, "b")])


class AdversarialTest(unittest.TestCase):
    def test_long_run_of_exact_ties_gives_one_search(self):
        events = [(7 * i, f"q{i}") for i in range(50)]
        self.assertEqual(debounce_searches(7, events), [(350, "q49")])
        self.assertEqual(debounce_searches(6, events), [(t + 6, q) for t, q in events])

    def test_wait_equal_to_delay(self):
        # The event at 5 lands on the forced time, so its text runs at 5.
        events = [(0, "a"), (5, "b"), (6, "c"), (12, "d")]
        self.assertEqual(
            searches_with_max_wait(5, 5, events), [(5, "b"), (11, "c"), (17, "d")]
        )

    def test_unicode_whitespace_is_rejected(self):
        for query in ("a\u00a0b", "\u3000", "a\t", "\u2028"):
            with self.subTest(query=query):
                with self.assertRaises(ValueError):
                    debounce_searches(3, [(0, query)])
                with self.assertRaises(ValueError):
                    run_simulation(f"3\n1\n0 {query}x")

    def test_live_box_handles_each_event_at_the_planned_time(self):
        box = DebouncedSearchBox(4)
        for i in range(20):
            self.assertIsNone(box.on_input(4 * i, str(i)))
        self.assertIsNone(box.advance_to(79))
        self.assertEqual(box.advance_to(80), (80, "19"))


class LateResponseTest(unittest.TestCase):
    def test_bank_example(self):
        self.assertEqual(
            displayed_results(300, SOURCE_EVENTS, [600, 100]), [(1100, "abcd")]
        )

    def test_arrival_ties(self):
        # The second search runs at 1000.
        self.assertEqual(
            displayed_results(300, SOURCE_EVENTS, [449, 0]), [(999, "abc"), (1000, "abcd")]
        )
        self.assertEqual(
            displayed_results(300, SOURCE_EVENTS, [450, 0]), [(1000, "abcd")]
        )

    def test_random_against_brute_force(self):
        rng = random.Random(22)
        for _ in range(800):
            delay, events = random_case(rng)
            latencies = [rng.randint(0, 20) for _ in brute_searches(delay, events)]
            self.assertEqual(
                displayed_results(delay, events, latencies),
                brute_displayed(delay, events, latencies),
            )

    def test_bad_latencies(self):
        for latencies in ([], [1], [1, 2, 3], [-1, 2], [1, -1], [1, True], [1, 2.0]):
            with self.subTest(latencies=latencies), self.assertRaises(ValueError):
                displayed_results(300, SOURCE_EVENTS, latencies)


class LiveBoxTest(unittest.TestCase):
    def test_source_example(self):
        box = DebouncedSearchBox(300)
        self.assertEqual(
            [box.on_input(t, q) for t, q in SOURCE_EVENTS],
            [None, None, None, (550, "abc")],
        )
        self.assertIsNone(box.advance_to(999))
        self.assertEqual(box.advance_to(1000), (1000, "abcd"))
        self.assertIsNone(box.advance_to(5000))

    def test_tie_cancels(self):
        box = DebouncedSearchBox(5)
        self.assertIsNone(box.on_input(0, "a"))
        self.assertIsNone(box.on_input(5, "b"))
        self.assertEqual(box.on_input(11, "c"), (10, "b"))

    def test_a_search_is_reported_once(self):
        box = DebouncedSearchBox(5)
        self.assertIsNone(box.advance_to(0))
        self.assertIsNone(box.on_input(1, "a"))
        self.assertEqual(box.advance_to(8), (6, "a"))
        self.assertIsNone(box.on_input(9, "b"))
        self.assertEqual(box.advance_to(14), (14, "b"))

    def test_bad_calls_change_nothing(self):
        for delay in (0, -2, True, None):
            with self.subTest(delay=delay), self.assertRaises(ValueError):
                DebouncedSearchBox(delay)
        box = DebouncedSearchBox(5)
        with self.assertRaises(ValueError):
            box.on_input(-1, "a")
        box.on_input(2, "a")
        for time, query in ((2, "b"), (1, "b"), (3, "b c")):
            with self.assertRaises(ValueError):
                box.on_input(time, query)
        with self.assertRaises(ValueError):
            box.advance_to(2)
        self.assertEqual(box.advance_to(7), (7, "a"))
        with self.assertRaises(ValueError):
            box.on_input(7, "late")

    def test_random_matches_the_batch_answer(self):
        rng = random.Random(23)
        for _ in range(800):
            delay, events = random_case(rng)
            texts = dict(events)
            box, seen = DebouncedSearchBox(delay), []
            for now in range(60):
                if now in texts:
                    seen.append(box.on_input(now, texts[now]))
                elif rng.random() < 0.3:
                    seen.append(box.advance_to(now))
            seen.append(box.advance_to(100))
            self.assertEqual(
                [s for s in seen if s is not None], brute_searches(delay, events)
            )


if __name__ == "__main__":
    unittest.main()
