import itertools
import random
import tracemalloc
import unittest
from collections import deque

from solution import can_transform, fewest_moves, move_list


def neighbors(s):
    """Every (index, string) reachable from s by one legal move."""
    for k in range(len(s) - 1):
        pair = s[k:k + 2]
        if pair == "XL":
            yield k, s[:k] + "LX" + s[k + 2:]
        elif pair == "RX":
            yield k, s[:k] + "XR" + s[k + 2:]


def distances(start):
    """Breadth-first search: fewest moves to every reachable string."""
    seen = {start: 0}
    queue = deque([start])
    while queue:
        cur = queue.popleft()
        for _, nxt in neighbors(cur):
            if nxt not in seen:
                seen[nxt] = seen[cur] + 1
                queue.append(nxt)
    return seen


def replay(case, start, moves):
    cur = start
    for k in moves:
        options = dict(neighbors(cur))
        case.assertIn(k, options, f"illegal move {k} on {cur}")
        cur = options[k]
    return cur


class Checks(unittest.TestCase):
    def check(self, start, result, dist):
        """Compare all three functions with the true distance (or None)."""
        self.assertIs(can_transform(start, result), dist is not None,
                      (start, result))
        self.assertEqual(fewest_moves(start, result), dist, (start, result))
        moves = move_list(start, result)
        if dist is None:
            self.assertIsNone(moves, (start, result))
        else:
            self.assertEqual(len(moves), dist, (start, result))
            self.assertEqual(replay(self, start, moves), result)

    def test_examples(self):
        self.check("RXXLRXRXL", "XRLXXRRLX", 4)
        self.check("X", "L", None)
        self.check("XXL", "LXX", 2)
        self.check("LXX", "XXL", None)
        self.check("RL", "LR", None)
        self.check("RXXL", "XRLX", 2)

    def test_boundaries(self):
        self.check("", "", 0)
        for s in ("X", "L", "R", "XL", "RX", "LRXXL"):
            self.check(s, s, 0)
        self.check("XL", "LX", 1)
        self.check("RX", "XR", 1)
        self.check("LX", "XL", None)
        self.check("XR", "RX", None)

    def test_letter_order_and_count(self):
        self.check("LR", "RL", None)
        self.check("LX", "RX", None)
        self.check("LL", "LX", None)
        self.check("XX", "XL", None)
        self.check("XL", "XX", None)
        self.check("RXXX", "XXXL", None)

    def test_long_single_piece(self):
        n = 10_000
        for start, result in (("X" * (n - 1) + "L", "L" + "X" * (n - 1)),
                              ("R" + "X" * (n - 1), "X" * (n - 1) + "R")):
            self.assertTrue(can_transform(start, result))
            self.assertFalse(can_transform(result, start))
            self.assertEqual(fewest_moves(start, result), n - 1)
            self.assertEqual(len(move_list(start, result)), n - 1)

    def test_bad_input(self):
        for bad in (("X", "XX"), ("XX", "X"), ("", "X"), ("A", "X"),
                    ("X", "A"), ("l", "L"), ("L ", "LX"), ("LA", "RX")):
            for func in (can_transform, fewest_moves, move_list):
                with self.subTest(bad=bad, func=func.__name__):
                    with self.assertRaises(ValueError):
                        func(*bad)

    def test_extra_piece_at_either_end(self):
        self.check("XXLL", "XXLX", None)
        self.check("XXLX", "XXLL", None)
        self.check("XXXX", "XXXR", None)
        self.check("RXXX", "XXXX", None)

    def test_check_uses_constant_extra_space(self):
        start, result = "XL" * 100_000, "LX" * 100_000
        tracemalloc.start()
        try:
            self.assertTrue(can_transform(start, result))
            self.assertEqual(fewest_moves(start, result), 100_000)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 100_000)

    def test_every_short_pair(self):
        for n in range(1, 6):
            words = ["".join(p) for p in itertools.product("LRX", repeat=n)]
            for start in words:
                dist = distances(start)
                for result in words:
                    self.check(start, result, dist.get(result))

    def test_random_against_search(self):
        rng = random.Random(777)
        for _ in range(400):
            n = rng.randint(6, 11)
            start = "".join(rng.choice("LRXXX") for _ in range(n))
            dist = distances(start)
            reachable = rng.choice(sorted(dist))
            self.check(start, reachable, dist[reachable])
            other = list(start)
            rng.shuffle(other)
            other = "".join(other)
            self.check(start, other, dist.get(other))


if __name__ == "__main__":
    unittest.main()
