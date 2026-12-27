"""Tests for s013. Run with: practicebank test s013 --target solution"""

import random
import unittest

from solution import MessageGate, accept_messages, accept_messages_with_refresh


def brute(timestamps, messages, k, refresh=False, block_at_k=False):
    """Compare each message with every earlier message that counts."""
    out = []
    for i, (t, text) in enumerate(zip(timestamps, messages)):
        blocked = False
        for j in range(i):
            if messages[j] == text and (refresh or out[j]):
                gap = t - timestamps[j]
                if gap < k or (block_at_k and gap == k):
                    blocked = True
        out.append(not blocked)
    return out


def run_gate(timestamps, messages, k):
    gate = MessageGate(k)
    return [gate.allow(t, m) for t, m in zip(timestamps, messages)]


SOURCE_TIMES = [1, 2, 3, 8, 11]
SOURCE_TEXTS = ["foo", "bar", "foo", "foo", "foo"]


class TestBase(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(
            accept_messages(SOURCE_TIMES, SOURCE_TEXTS, 10),
            [True, True, False, False, True],
        )

    def test_repeat_every_k_minus_one(self):
        self.assertEqual(
            accept_messages([0, 9, 18, 27, 36], ["a"] * 5, 10),
            [True, False, True, False, True],
        )

    def test_same_time(self):
        self.assertEqual(accept_messages([5, 5, 5], ["a", "a", "b"], 1), [True, False, True])

    def test_empty_and_single(self):
        self.assertEqual(accept_messages([], [], 5), [])
        self.assertEqual(accept_messages([0], ["a"], 5), [True])

    def test_boundary_on_each_side(self):
        for gap, expected in [(9, False), (10, True), (11, True)]:
            with self.subTest(gap=gap):
                self.assertEqual(accept_messages([0, gap], ["a", "a"], 10), [True, expected])

    def test_smallest_window(self):
        self.assertEqual(accept_messages([0, 1, 1, 2], ["a"] * 4, 1), [True, True, False, True])

    def test_largest_values(self):
        big = 10**9
        self.assertEqual(accept_messages([0, big - 1, big], ["a"] * 3, big), [True, False, True])

    def test_exact_text_match(self):
        self.assertEqual(accept_messages([0, 0, 0], ["a", "A", "a "], 10), [True, True, True])

    def test_non_ascii_texts_are_not_normalized(self):
        # An accented letter as one code point, then as a letter plus a mark.
        texts = ["\u00e9", "e\u0301", "\u00e9", "\u0661", "1"]
        self.assertEqual(accept_messages([0] * 5, texts, 3), [True, True, False, True, True])

    def test_interleaved_texts_expire_on_their_own(self):
        times, texts = [0, 1, 4, 5, 5, 6, 9, 10], list("ababbaab")
        expected = [True, True, False, False, False, True, False, True]
        self.assertEqual(accept_messages(times, texts, 5), brute(times, texts, 5))
        self.assertEqual(run_gate(times, texts, 5), brute(times, texts, 5))
        self.assertEqual(accept_messages(times, texts, 5), expected)

    def test_inputs_are_not_changed(self):
        times, texts = [1, 2], ["a", "a"]
        accept_messages(times, texts, 3)
        self.assertEqual((times, texts), ([1, 2], ["a", "a"]))


class TestVariants(unittest.TestCase):
    def test_refresh_suppresses_steady_repeats(self):
        self.assertEqual(
            accept_messages_with_refresh([0, 9, 18, 27, 36], ["a"] * 5, 10),
            [True, False, False, False, False],
        )

    def test_refresh_recovers_after_a_quiet_window(self):
        self.assertEqual(
            accept_messages_with_refresh([0, 9, 19, 28], ["a"] * 4, 10),
            [True, False, True, False],
        )

    def test_refresh_keeps_texts_separate(self):
        self.assertEqual(
            accept_messages_with_refresh([0, 5, 10], ["a", "b", "a"], 10), [True, True, True]
        )

    def test_blocked_boundary(self):
        self.assertEqual(
            accept_messages(SOURCE_TIMES, SOURCE_TEXTS, 10, block_at_k=True),
            [True, True, False, False, False],
        )
        for f in (accept_messages, accept_messages_with_refresh):
            with self.subTest(f=f.__name__):
                self.assertEqual(f([0, 10], ["a", "a"], 10, block_at_k=True), [True, False])
                self.assertEqual(f([0, 11], ["a", "a"], 10, block_at_k=True), [True, True])


class TestGate(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(
            run_gate(SOURCE_TIMES, SOURCE_TEXTS, 10), [True, True, False, False, True]
        )

    def test_remembered_texts(self):
        gate = MessageGate(10)
        self.assertEqual(gate.remembered_texts(), 0)
        gate.allow(0, "a")
        gate.allow(5, "b")
        self.assertEqual(gate.remembered_texts(), 2)
        gate.allow(9, "a")  # Suppressed, so both texts are still active.
        self.assertEqual(gate.remembered_texts(), 2)
        gate.allow(10, "c")  # The window of "a" has just ended.
        self.assertEqual(gate.remembered_texts(), 2)
        gate.allow(100, "d")
        self.assertEqual(gate.remembered_texts(), 1)

    def test_memory_stays_bounded(self):
        gate = MessageGate(10)
        for t in range(5000):
            self.assertTrue(gate.allow(t, "text %d" % t))
            self.assertLessEqual(gate.remembered_texts(), 10)

    def test_error_changes_nothing(self):
        gate = MessageGate(10)
        gate.allow(20, "a")
        with self.assertRaises(ValueError):
            gate.allow(19, "b")
        self.assertEqual(gate.remembered_texts(), 1)
        self.assertTrue(gate.allow(20, "b"))
        self.assertFalse(gate.allow(29, "a"))
        self.assertTrue(gate.allow(30, "a"))

    def test_bad_values(self):
        for k in (0, -1):
            with self.assertRaises(ValueError):
                MessageGate(k)
        with self.assertRaises(ValueError):
            MessageGate(5).allow(-1, "a")


class TestValidation(unittest.TestCase):
    def test_bad_batches(self):
        cases = [
            ([1], ["a", "b"], 5),
            ([1, 2], ["a"], 5),
            ([-1], ["a"], 5),
            ([3, 2], ["a", "b"], 5),
            ([1], ["a"], 0),
            ([], [], -1),
        ]
        for f in (accept_messages, accept_messages_with_refresh):
            for case in cases:
                with self.subTest(f=f.__name__, case=case):
                    with self.assertRaises(ValueError):
                        f(*case)


class TestRandom(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(13)
        for _ in range(1500):
            n = rng.randint(0, 25)
            k = rng.randint(1, 8)
            times = sorted(rng.randint(0, 40) for _ in range(n))
            texts = [rng.choice(["a", "b", "c"]) for _ in range(n)]
            with self.subTest(times=times, texts=texts, k=k):
                self.assertEqual(accept_messages(times, texts, k), brute(times, texts, k))
                self.assertEqual(run_gate(times, texts, k), brute(times, texts, k))
                self.assertEqual(
                    accept_messages(times, texts, k, block_at_k=True),
                    brute(times, texts, k, block_at_k=True),
                )
                self.assertEqual(
                    accept_messages_with_refresh(times, texts, k),
                    brute(times, texts, k, refresh=True),
                )
                self.assertEqual(
                    accept_messages_with_refresh(times, texts, k, block_at_k=True),
                    brute(times, texts, k, refresh=True, block_at_k=True),
                )

    def test_full_size_input(self):
        n = 100000
        times = list(range(n))
        # One text repeated each second is accepted once every 10 seconds.
        self.assertEqual(sum(accept_messages(times, ["x"] * n, 10)), n // 10)
        self.assertEqual(sum(run_gate(times, ["x"] * n, 10)), n // 10)
        # All texts are new, and they all expire at the same moment.
        gate = MessageGate(10)
        self.assertTrue(all(gate.allow(0, str(i)) for i in range(n)))
        self.assertTrue(gate.allow(10, "0"))
        self.assertEqual(gate.remembered_texts(), 1)


if __name__ == "__main__":
    unittest.main()
