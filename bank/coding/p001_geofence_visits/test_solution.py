import random
import re
import unittest

from solution import detect_visits


def oracle(pings, center, r_in, r_out, enter_count, exit_count, max_gap):
    """Find visits with a regular expression over zone letters.

    The pings are split at each silence. BAND pings are dropped from the
    string, because they never change a count, but their times still matter
    for the end of a visit.
    """
    parts = []
    for ping in pings:
        if not parts or ping[0] - parts[-1][-1][0] > max_gap:
            parts.append([])
        parts[-1].append(ping)

    pattern = re.compile(
        "I{%d}.*?(?P<tail>O{%d}|O*$)" % (enter_count, exit_count)
    )
    visits = []
    for number, part in enumerate(parts):
        letters = []
        where = []
        for i, (_, x, y) in enumerate(part):
            d_sq = (x - center[0]) ** 2 + (y - center[1]) ** 2
            if d_sq <= r_in ** 2:
                letters.append("I")
                where.append(i)
            elif d_sq > r_out ** 2:
                letters.append("O")
                where.append(i)
        for match in pattern.finditer("".join(letters)):
            tail = match.group("tail")
            if tail:
                end = part[where[match.start("tail")] - 1][0]
            else:
                end = part[-1][0]
            if len(tail) == exit_count:
                status = "left"
            elif number < len(parts) - 1:
                status = "lost"
            else:
                status = "open"
            visits.append((part[where[match.start()]][0], end, status))
    return visits


def on_axis(rows):
    return [(t, x, 0) for t, x in rows]


class DetectVisitsTest(unittest.TestCase):
    RULES = ((0, 0), 10, 15, 2, 2, 60)

    def check(self, rows, expected, rules=None):
        rules = rules or self.RULES
        pings = on_axis(rows)
        self.assertEqual(detect_visits(pings, *rules), expected)
        self.assertEqual(oracle(pings, *rules), expected)

    def test_example_1(self):
        self.check(
            [(0, 30), (10, 8), (20, 12), (30, 5), (40, 16), (50, 9),
             (60, 20), (70, 14), (80, 25)],
            [(10, 50, "left")],
        )

    def test_example_2(self):
        self.check(
            [(0, 0), (10, 0), (20, 40), (100, 0), (110, 0)],
            [(0, 10, "lost"), (100, 110, "open")],
        )

    def test_empty_and_never_inside(self):
        self.check([], [])
        self.check([(0, 12), (10, 14), (20, 15)], [])

    def test_one_inner_ping_is_not_enough(self):
        self.check([(0, 0), (10, 99), (20, 0), (30, 99)], [])

    def test_exact_radii(self):
        self.check([(0, 10), (10, 10)], [(0, 10, "open")])
        self.check([(0, 11), (10, 11)], [])
        self.check(
            [(0, 0), (10, 0), (20, 15), (30, 15), (40, 15)],
            [(0, 40, "open")],
        )

    def test_exact_radius_with_large_integers(self):
        big = 10 ** 9
        rules = ((0, 0), big - 1, big, 1, 1, 60)
        self.assertEqual(
            detect_visits([(0, 0, 0), (1, big, 0), (2, big, 1)], *rules),
            [(0, 1, "left")],
        )

    def test_gap_equal_to_limit_is_not_silence(self):
        self.check([(0, 0), (60, 0)], [(0, 60, "open")])
        self.check([(0, 0), (61, 0)], [])

    def test_silence_clears_the_enter_count(self):
        self.check([(0, 0), (100, 0), (110, 0)], [(100, 110, "open")])

    def test_band_ping_inside_an_exit_run_does_not_move_the_end(self):
        self.check(
            [(0, 0), (10, 0), (20, 99), (30, 12), (40, 12)],
            [(0, 10, "open")],
        )

    def test_counts_of_one(self):
        rules = ((0, 0), 10, 15, 1, 1, 60)
        self.check(
            [(0, 0), (10, 99), (20, 0), (30, 99)],
            [(0, 0, "left"), (20, 20, "left")],
            rules,
        )

    def test_equal_radii(self):
        rules = ((0, 0), 10, 10, 1, 1, 60)
        self.check([(0, 10), (10, 11)], [(0, 0, "left")], rules)

    def test_random_against_oracle(self):
        rng = random.Random(1201)
        seen = {"left": 0, "lost": 0, "open": 0}
        for _ in range(4000):
            t = 0
            pings = []
            for _ in range(rng.randrange(0, 30)):
                t += rng.choice([1, 5, 10, 10, 10, 11, 30])
                pings.append((t, rng.randrange(-3, 8), rng.randrange(-3, 8)))
            r_in = rng.randrange(0, 6)
            rules = (
                (rng.randrange(-1, 3), rng.randrange(-1, 3)),
                r_in,
                r_in + rng.randrange(0, 4),
                rng.randrange(1, 4),
                rng.randrange(1, 4),
                rng.choice([10, 11, 100]),
            )
            expected = oracle(pings, *rules)
            for visit in expected:
                seen[visit[2]] += 1
            self.assertEqual(detect_visits(pings, *rules), expected)
        self.assertTrue(all(count > 100 for count in seen.values()), seen)


if __name__ == "__main__":
    unittest.main()
