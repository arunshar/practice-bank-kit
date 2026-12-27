import random
import unittest

from solution import (
    LiveScoreboard,
    rank_devices,
    rank_devices_any_length,
    solve,
    top_devices,
)

SOURCE_INPUT = "5\na 0 10\na 100 20\na 300 5\nb 50 40\na 100 20\n"
SOURCE_OUTPUT = "5 4 1\nb 40\na 30"


def brute(events, window=300):
    unique = set(events)
    scores = {}
    for device, start, _ in unique:
        total = sum(v for d, t, v in unique if d == device and start <= t < start + window)
        scores[device] = max(total, scores.get(device, total))
    counts = (len(events), len(unique), len(events) - len(unique))
    return counts, sorted(scores.items(), key=lambda p: (-p[1], p[0]))


def brute_any_length(events, window=300):
    unique = set(events)
    scores = {}
    for device in {e[0] for e in unique}:
        times = [t for d, t, _ in unique if d == device]
        best = None
        for low in times:
            for high in times:
                if low <= high < low + window:
                    total = sum(v for d, t, v in unique if d == device and low <= t <= high)
                    best = total if best is None else max(best, total)
        scores[device] = best
    counts = (len(events), len(unique), len(events) - len(unique))
    return counts, sorted(scores.items(), key=lambda p: (-p[1], p[0]))


def random_events(rng, low_value, size=30):
    events = [
        (rng.choice(["a", "b", "B", "d10", "d2"]), rng.randrange(0, 40), rng.randint(low_value, 4))
        for _ in range(rng.randrange(size))
    ]
    if events:
        events += [rng.choice(events) for _ in range(rng.randrange(5))]
        rng.shuffle(events)
    return events


class BaseTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(solve(SOURCE_INPUT), SOURCE_OUTPUT)

    def test_bank_examples(self):
        self.assertEqual(rank_devices([("x", 7, 1), ("x", 7, 2)]), ((2, 2, 0), [("x", 3)]))
        self.assertEqual(
            rank_devices([("d2", 0, 5), ("d10", 9, 5)]),
            ((2, 2, 0), [("d10", 5), ("d2", 5)]),
        )
        self.assertEqual(solve("0\n"), "0 0 0")

    def test_window_edges(self):
        self.assertEqual(rank_devices([("a", 0, 1), ("a", 299, 2)])[1], [("a", 3)])
        self.assertEqual(rank_devices([("a", 0, 1), ("a", 300, 2)])[1], [("a", 2)])
        self.assertEqual(rank_devices([("a", 0, 1), ("a", 1, 2)], window=1)[1], [("a", 2)])

    def test_best_window_in_the_middle_and_at_the_end(self):
        events = [("a", 0, 1), ("a", 1000, 5), ("a", 1100, 5), ("a", 2000, 2)]
        self.assertEqual(rank_devices(events)[1], [("a", 10)])
        events = [("a", 0, 1), ("a", 500, 1), ("a", 900, 7)]
        self.assertEqual(rank_devices(events)[1], [("a", 7)])

    def test_copies_and_order(self):
        events = [("a", 5, 3)] * 3
        self.assertEqual(rank_devices(events), ((3, 1, 2), [("a", 3)]))
        self.assertEqual(rank_devices([("a", 9, 0), ("Z", 1, 0)])[1], [("Z", 0), ("a", 0)])

    def test_limits_accepted(self):
        events = [("a", 0, 10000), ("a", 10**9, 0)]
        self.assertEqual(rank_devices(events)[1], [("a", 10000)])

    def test_text_spacing(self):
        self.assertEqual(solve("1\r\n  a   3  4 \r\n\r\n"), "1 1 0\na 4")

    def test_bad_events(self):
        bad = [
            ("", 0, 1), ("a b", 0, 1), (7, 0, 1), ("a", -1, 1), ("a", 10**9 + 1, 1),
            ("a", 0, -1), ("a", 0, 10001), ("a", 1.0, 1), ("a", 0, True),
        ]
        for event in bad:
            with self.subTest(event=event):
                with self.assertRaises(ValueError):
                    rank_devices([event])
                with self.assertRaises(ValueError):
                    LiveScoreboard().add(*event)
        for window in (0, -1, 1.5):
            with self.assertRaises(ValueError):
                rank_devices([], window=window)
            with self.assertRaises(ValueError):
                LiveScoreboard(window=window)

    def test_bad_text(self):
        bad = [
            "", "x", "-1", "2\na 0 1", "1\na 0 1\nb 0 1", "1\na 0", "1\na 0 1 2",
            "1\na -1 1", "1\na +1 1", "1\na \u0661 1", "1\na 0 \uff12", "\u0661\na 0 1",
        ]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    solve(text)

    def test_random_against_brute_force(self):
        rng = random.Random(105)
        for _ in range(1500):
            events = random_events(rng, 0)
            window = rng.randrange(1, 15)
            self.assertEqual(rank_devices(events, window), brute(events, window), events)

    def test_large_single_device(self):
        events = [("a", i, 1) for i in range(100000)]
        self.assertEqual(rank_devices(events)[1], [("a", 300)])


class LiveScoreboardTests(unittest.TestCase):
    def test_source_example(self):
        board = LiveScoreboard()
        added = [
            board.add(*e)
            for e in [("a", 0, 10), ("a", 100, 20), ("a", 300, 5), ("b", 50, 40), ("a", 100, 20)]
        ]
        self.assertEqual(added, [True, True, True, True, False])
        self.assertEqual(board.counts(), (5, 4, 1))
        self.assertEqual(board.ranking(), [("b", 40), ("a", 30)])
        self.assertEqual(board.score("a"), 30)
        self.assertIsNone(board.score("zz"))

    def test_late_event_before_and_after(self):
        board = LiveScoreboard()
        board.add("a", 500, 1)
        board.add("a", 201, 2)
        self.assertEqual(board.score("a"), 3)
        board = LiveScoreboard()
        board.add("a", 201, 2)
        board.add("a", 501, 1)
        self.assertEqual(board.score("a"), 2)
        board.add("a", 500, 1)
        self.assertEqual(board.score("a"), 3)

    def test_random_after_every_event(self):
        rng = random.Random(1050)
        for _ in range(300):
            events = random_events(rng, 0)
            window = rng.randrange(1, 15)
            board = LiveScoreboard(window)
            for index, event in enumerate(events):
                self.assertEqual(board.add(*event), event not in events[:index])
                counts, ranking = brute(events[: index + 1], window)
                self.assertEqual(board.counts(), counts)
                self.assertEqual(board.ranking(), ranking, events[: index + 1])


class AnyLengthTests(unittest.TestCase):
    def test_skips_negative_ends(self):
        events = [("a", 0, -5), ("a", 10, 8), ("a", 20, -5)]
        self.assertEqual(rank_devices_any_length(events)[1], [("a", 8)])

    def test_all_negative_and_same_second(self):
        events = [("a", 0, -5), ("a", 400, -3), ("b", 7, -10), ("b", 7, 4)]
        self.assertEqual(rank_devices_any_length(events)[1], [("a", -3), ("b", -6)])

    def test_edges(self):
        self.assertEqual(rank_devices_any_length([("a", 0, 1), ("a", 299, 2)])[1], [("a", 3)])
        self.assertEqual(rank_devices_any_length([("a", 0, 1), ("a", 300, 2)])[1], [("a", 2)])
        self.assertEqual(rank_devices_any_length([]), ((0, 0, 0), []))
        with self.assertRaises(ValueError):
            rank_devices_any_length([("a", 0, -10001)])
        with self.assertRaises(ValueError):
            rank_devices_any_length([], window=0)

    def test_random_against_brute_force(self):
        rng = random.Random(10500)
        for _ in range(1500):
            events = random_events(rng, -4, size=20)
            window = rng.randrange(1, 20)
            self.assertEqual(
                rank_devices_any_length(events, window),
                brute_any_length(events, window),
                events,
            )


class TopDevicesTests(unittest.TestCase):
    def test_prefix_of_ranking(self):
        rng = random.Random(7)
        for _ in range(300):
            events = random_events(rng, 0)
            ranking = brute(events, 10)[1]
            for k in range(7):
                self.assertEqual(top_devices(events, k, 10), ranking[:k])

    def test_bad_k(self):
        for k in (-1, 1.0, True):
            with self.assertRaises(ValueError):
                top_devices([], k)
        with self.assertRaises(ValueError):
            top_devices([], 1, window=0)

class AdversarialTests(unittest.TestCase):
    def test_same_second_on_both_edges(self):
        events = [("a", 0, 1), ("a", 0, 2), ("a", 299, 4), ("a", 299, 8), ("a", 300, 16)]
        self.assertEqual(rank_devices(events)[1], [("a", 28)])
        events = [("a", 0, -1), ("a", 0, 5), ("a", 300, 5)]
        self.assertEqual(rank_devices_any_length(events)[1], [("a", 5)])

    def test_hostile_text(self):
        # A non-breaking space splits fields, and a huge number is out of range.
        for text in ("1\na\u00a0b 1 2", "1\na " + "9" * 5000 + " 1", "1\na 1 " + "9" * 50):
            with self.assertRaises(ValueError):
                solve(text)
        self.assertEqual(solve("2\n\u00e9 0 1\nz 0 1"), "2 2 0\nz 1\n\u00e9 1")


if __name__ == "__main__":
    unittest.main()
