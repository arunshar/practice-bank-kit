"""Run: python3 -m unittest test_context_sim"""
import random
import unittest

from context_sim import QUESTION, RULES, next_start, simulate


class ContextTest(unittest.TestCase):
    def test_start_moves_only_above_the_limit(self):
        self.assertEqual(next_start([5, 5, 5], 0, 15, 5), 0)      # Exactly at the limit, nothing moves.
        self.assertEqual(next_start([5, 5, 6], 0, 15, 6), 2)
        self.assertEqual(next_start([5, 5, 6], 0, 15, 11), 1)     # It stops as soon as the rest fits in `low`.
        self.assertEqual(next_start([9], 0, 3, 1), 0)             # The newest message always stays.
        for bad in (([5], 0, 3, 4), ([5], 1, 9, 1), ([], 0, 9, 1), ([5], -1, 9, 1)):
            with self.assertRaises(ValueError):
                next_start(*bad)

    def test_start_against_a_scan(self):
        rng = random.Random(5)
        for _ in range(2000):
            sizes = [rng.randint(1, 9) for _ in range(rng.randint(1, 8))]
            start, low = rng.randrange(len(sizes)), rng.randint(0, 20)
            high = low + rng.randint(0, 20)
            want = start
            if sum(sizes[start:]) > high:
                want = next(i for i in range(start, len(sizes)) if sum(sizes[i:]) <= low or i == len(sizes) - 1)
            self.assertEqual(next_start(sizes, start, high, low), want)

    def test_simulation_small_cases(self):
        self.assertEqual(simulate(1, 10**9, 10**9), (RULES + QUESTION, RULES + QUESTION, 0))
        # Three turns with no limit: prompts of 700, 1200 and 1700, and reads of 700, 200 and 200.
        self.assertEqual(simulate(3, 10**9, 10**9), (1200.0, 1100 / 3, 200))
        # A limit of 200 keeps only the new message, so turn 2 reads 200 tokens of a 700-token prompt.
        self.assertEqual(simulate(2, 200, 200), (700.0, 450.0, 200))
        # Above 600 tokens only the new message stays, with a summary of 50: 750 sent and 250 read.
        self.assertEqual(simulate(3, 600, 250, 50), (2200 / 3, 400.0, 250))

    def test_numbers_in_the_answer(self):
        for high, low, summary, want in [(10**9, 10**9, 0, (25450, 205, 200)), (6000, 6000, 0, (6134, 5309, 6000)),
                                         (6000, 3000, 200, (4960, 595, 3200))]:
            self.assertEqual(tuple(round(x) for x in simulate(100, high, low, summary)), want)


if __name__ == "__main__":
    unittest.main()
