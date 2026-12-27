import random
import tracemalloc
import unittest

from solution import compute, compute_all, compute_with_lookup, find_loop

SOURCE_FROM = [1, 7, 3, 4, 2, 6, 9]
SOURCE_TO = [3, 3, 4, 6, 6, 9, 5]
LOOP_FROM = [10, 20, 30, 40]
LOOP_TO = [20, 30, 40, 20]


def slow_walk(start, from_ids, to_ids):
    """Return (visited nodes in order, repeated node or None) by plain rescans."""
    walk = [start]
    while True:
        following = None
        for source, target in zip(from_ids, to_ids):
            if source == walk[-1]:
                following = target
        if following is None or following in walk:
            return walk, following
        walk.append(following)


def random_network(rng, max_nodes=9):
    """Return shuffled (ids, from_ids, to_ids) with sparse ids and no self-link."""
    ids = rng.sample(range(1, 5000), rng.randint(2, max_nodes))
    density = rng.choice([0.5, 0.8, 1.0])
    sources = [node for node in ids if rng.random() < density]
    rng.shuffle(sources)
    targets = [rng.choice([other for other in ids if other != node]) for node in sources]
    return ids, sources, targets


class TestCompute(unittest.TestCase):
    def test_source_example_from_every_node(self):
        for start in [2, 1, 3, 4, 5, 6, 7, 9]:
            self.assertEqual(compute(start, SOURCE_FROM, SOURCE_TO), 5, start)

    def test_tail_into_loop(self):
        self.assertEqual(compute(10, LOOP_FROM, LOOP_TO), 40)

    def test_start_inside_loop(self):
        self.assertEqual(compute(20, LOOP_FROM, LOOP_TO), 40)
        self.assertEqual(compute(30, LOOP_FROM, LOOP_TO), 20)
        self.assertEqual(compute(40, LOOP_FROM, LOOP_TO), 30)

    def test_two_node_loop(self):
        self.assertEqual(compute(5, [5, 9], [9, 5]), 9)
        self.assertEqual(compute(9, [5, 9], [9, 5]), 5)

    def test_start_without_outgoing_link(self):
        self.assertEqual(compute(8, [3], [8]), 8)
        self.assertEqual(compute(8, [3], [4]), 8)
        self.assertEqual(compute(8, [], []), 8)

    def test_loop_elsewhere_is_ignored(self):
        self.assertEqual(compute(1, [1, 5, 6], [2, 6, 5]), 2)

    def test_id_limits(self):
        self.assertEqual(compute(1, [1], [4999]), 4999)
        self.assertEqual(compute(4999, [4999], [1]), 1)

    def test_longest_path_and_longest_loop(self):
        ids = list(range(1, 5000))
        self.assertEqual(compute(1, ids[:-1], ids[1:]), 4999)
        self.assertEqual(compute(1, ids, ids[1:] + [1]), 4999)
        self.assertEqual(compute(700, ids, ids[1:] + [1]), 699)

    def test_many_links_into_one_node(self):
        from_ids = list(range(2, 5000))
        self.assertEqual(compute(4999, from_ids, [1] * 4998), 1)
        self.assertEqual(set(compute_all(from_ids, [1] * 4998).values()), {1})

    def test_longest_tail_into_a_two_node_loop(self):
        # 1 -> 2 -> ... -> 4999 -> 4998, so the last step before the repeat is at 4999.
        ids = list(range(1, 5000))
        to_ids = ids[1:] + [4998]
        self.assertEqual(compute(1, ids, to_ids), 4999)
        self.assertEqual(find_loop(1, ids, to_ids), [4998, 4999])
        everything = compute_all(ids, to_ids)
        self.assertEqual((everything[1], everything[4998], everything[4999]), (4999, 4999, 4998))

    def test_inputs_are_not_changed(self):
        from_ids, to_ids = list(LOOP_FROM), list(LOOP_TO)
        compute(10, from_ids, to_ids)
        find_loop(10, from_ids, to_ids)
        compute_all(from_ids, to_ids)
        self.assertEqual((from_ids, to_ids), (LOOP_FROM, LOOP_TO))


class TestValidation(unittest.TestCase):
    def assert_all_reject(self, from_ids, to_ids):
        for call in (
            lambda: compute(1, from_ids, to_ids),
            lambda: find_loop(1, from_ids, to_ids),
            lambda: compute_all(from_ids, to_ids),
        ):
            with self.assertRaises(ValueError):
                call()

    def test_bad_links(self):
        self.assert_all_reject([1, 2], [2])
        self.assert_all_reject([1], [2, 3])
        self.assert_all_reject([7], [7])
        self.assert_all_reject([7, 7], [8, 9])
        self.assert_all_reject([7, 7], [8, 8])

    def test_bad_ids_in_links(self):
        for bad in (0, -1, 5000, 10**30, True, 2.0, "3", "\u0663", None):
            with self.subTest(bad=bad):
                self.assert_all_reject([bad], [4])
                self.assert_all_reject([4], [bad])

    def test_bad_start(self):
        for bad in (0, -1, 5000, 10**30, True, 2.0, "3", "\u0663", None):
            for function in (compute, find_loop):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    function(bad, SOURCE_FROM, SOURCE_TO)


class TestFindLoop(unittest.TestCase):
    def test_no_loop(self):
        self.assertEqual(find_loop(2, SOURCE_FROM, SOURCE_TO), [])
        self.assertEqual(find_loop(8, [], []), [])
        self.assertEqual(find_loop(1, [1, 5, 6], [2, 6, 5]), [])

    def test_loop_starts_at_first_loop_node_of_the_walk(self):
        self.assertEqual(find_loop(10, LOOP_FROM, LOOP_TO), [20, 30, 40])
        self.assertEqual(find_loop(30, LOOP_FROM, LOOP_TO), [30, 40, 20])


class TestComputeAll(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(
            compute_all(SOURCE_FROM, SOURCE_TO),
            {node: 5 for node in (1, 2, 3, 4, 5, 6, 7, 9)},
        )
        self.assertEqual(compute_all(LOOP_FROM, LOOP_TO), {10: 40, 20: 40, 30: 20, 40: 30})
        self.assertEqual(compute_all([], []), {})

    def test_two_tails_enter_one_loop_at_different_nodes(self):
        # The loop is 1, 2, 3. Node 8 enters at 2, and node 9 enters at 3.
        self.assertEqual(
            compute_all([8, 1, 2, 3, 9], [2, 2, 3, 1, 3]),
            {8: 1, 1: 3, 2: 1, 3: 2, 9: 2},
        )

    def test_long_path(self):
        ids = list(range(1, 5000))
        self.assertEqual(compute_all(ids[:-1], ids[1:]), {node: 4999 for node in ids})


class TestComputeWithLookup(unittest.TestCase):
    def test_examples(self):
        source = dict(zip(SOURCE_FROM, SOURCE_TO))
        loop = dict(zip(LOOP_FROM, LOOP_TO))
        self.assertEqual(compute_with_lookup(2, source.get), 5)
        self.assertEqual(compute_with_lookup(8, {}.get), 8)
        self.assertEqual(
            [compute_with_lookup(start, loop.get) for start in LOOP_FROM], [40, 40, 20, 30]
        )

    def test_node_that_returns_itself(self):
        self.assertEqual(compute_with_lookup(1, {1: 2, 2: 2}.get), 2)
        self.assertEqual(compute_with_lookup(2, {2: 2}.get), 2)

    def test_id_zero_is_a_normal_id_here(self):
        self.assertEqual(compute_with_lookup(0, {0: 1, 1: 0}.get), 1)
        self.assertEqual(compute_with_lookup(3, {3: 0}.get), 0)
        self.assertEqual(compute_with_lookup(-5, {-5: -7, -7: 0, 0: -7}.get), 0)

    def test_every_small_tail_and_loop_length(self):
        for tail in range(20):
            for length in range(1, 20):
                last = tail + length - 1
                calls = 0

                def next_node(node):
                    nonlocal calls
                    calls += 1
                    return tail if node == last else node + 1

                with self.subTest(tail=tail, length=length):
                    self.assertEqual(compute_with_lookup(0, next_node), last)
                    self.assertLessEqual(calls, 4 * (tail + length))

    def test_memory_stays_small(self):
        tail, last = 20_000, 59_999

        def next_node(node):
            return tail if node == last else node + 1

        tracemalloc.start()
        try:
            result = compute_with_lookup(0, next_node)
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertEqual(result, last)
        self.assertLess(peak, 100_000)  # 60,000 stored ids need far more


class TestRandom(unittest.TestCase):
    def test_all_functions_against_slow_walk(self):
        rng = random.Random(34)
        loops = ends = 0
        for _ in range(3000):
            ids, from_ids, to_ids = random_network(rng)
            links = dict(zip(from_ids, to_ids))
            everything = compute_all(from_ids, to_ids)
            self.assertEqual(set(everything), set(from_ids) | set(to_ids))
            for start in ids:
                walk, repeated = slow_walk(start, from_ids, to_ids)
                loop = [] if repeated is None else walk[walk.index(repeated):]
                loops += bool(loop)
                ends += not loop
                self.assertEqual(compute(start, from_ids, to_ids), walk[-1])
                self.assertEqual(find_loop(start, from_ids, to_ids), loop)
                self.assertEqual(compute_with_lookup(start, links.get), walk[-1])
                self.assertEqual(everything.get(start, start), walk[-1])
        # Both outcomes must be well covered.
        self.assertGreater(loops, 1000)
        self.assertGreater(ends, 1000)


if __name__ == "__main__":
    unittest.main()
