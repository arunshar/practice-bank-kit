import random
import unittest

from solution import (
    HASH_PRIME,
    DirectAddressMap,
    IncrementalHashMap,
    LinearProbingHashMap,
    MyHashMap,
    make_universal_hash,
    run_commands,
)

HASHED_MAPS = (MyHashMap, LinearProbingHashMap, IncrementalHashMap)
ALL_MAPS = HASHED_MAPS + (DirectAddressMap,)
LARGEST = 10**6


def identity(key):
    return key


def constant(key):
    return 7


class PairList:
    """Brute force: one unsorted list of pairs, scanned on every call."""

    def __init__(self):
        self.pairs = []

    def get(self, key):
        for stored_key, value in self.pairs:
            if stored_key == key:
                return value
        return -1

    def put(self, key, value):
        self.remove(key)
        self.pairs.append((key, value))

    def remove(self, key):
        self.pairs = [pair for pair in self.pairs if pair[0] != key]


class CountingHash:
    """A hash that counts its calls, which shows how many keys a resize touches."""

    def __init__(self):
        self.calls = 0

    def __call__(self, key):
        self.calls += 1
        return key


class ExampleTests(unittest.TestCase):
    def test_example_1_put_update_remove(self):
        for map_class in ALL_MAPS:
            with self.subTest(map_class=map_class.__name__):
                table = map_class()
                table.put(5, 50)
                table.put(21, 210)
                self.assertEqual(table.get(5), 50)
                self.assertEqual(table.get(8), -1)
                table.put(5, 55)
                self.assertEqual(table.get(5), 55)
                table.remove(5)
                self.assertEqual(table.get(5), -1)
                self.assertEqual(table.get(21), 210)
                table.remove(5)
                self.assertEqual(table.get(21), 210)

    def test_example_2_every_key_collides(self):
        for map_class in HASHED_MAPS:
            with self.subTest(map_class=map_class.__name__):
                table = map_class(constant)
                for key in (1, 2, 3):
                    table.put(key, key * 10)
                table.remove(2)
                self.assertEqual([table.get(key) for key in (1, 2, 3)], [10, -1, 30])

    def test_example_3_console(self):
        text = "6\nput 1 10\nget 1\nput 1 11\nget 1\nremove 1\nget 1\n"
        self.assertEqual(run_commands(text), "10\n11\n-1")


class EdgeTests(unittest.TestCase):
    def test_empty_map(self):
        for map_class in ALL_MAPS:
            with self.subTest(map_class=map_class.__name__):
                table = map_class()
                table.remove(0)
                self.assertEqual(table.get(0), -1)

    def test_range_ends_and_zero_value(self):
        for map_class in ALL_MAPS:
            with self.subTest(map_class=map_class.__name__):
                table = map_class()
                table.put(0, 0)
                table.put(LARGEST, LARGEST)
                self.assertEqual(table.get(0), 0)
                self.assertEqual(table.get(LARGEST), LARGEST)
                self.assertEqual(table.get(LARGEST - 1), -1)

    def test_invalid_arguments(self):
        for map_class in ALL_MAPS:
            table = map_class()
            table.put(LARGEST, 3)
            for bad in (-1, LARGEST + 1, True, 1.0, "1", None):
                with self.subTest(map_class=map_class.__name__, bad=bad):
                    with self.assertRaises(ValueError):
                        table.get(bad)
                    with self.assertRaises(ValueError):
                        table.remove(bad)
                    with self.assertRaises(ValueError):
                        table.put(bad, 1)
                    with self.assertRaises(ValueError):
                        table.put(1, bad)
                    self.assertEqual(table.get(1), -1)
                    self.assertEqual(table.get(LARGEST), 3)

    def test_length_counts_keys_once(self):
        for map_class in HASHED_MAPS:
            with self.subTest(map_class=map_class.__name__):
                table = map_class()
                table.put(4, 1)
                table.put(4, 2)
                self.assertEqual(len(table), 1)
                table.remove(9)
                self.assertEqual(len(table), 1)
                table.remove(4)
                table.remove(4)
                self.assertEqual(len(table), 0)

    def test_removed_key_can_return_with_a_new_value(self):
        for map_class in HASHED_MAPS:
            for function in (constant, lambda key: -key):  # full collision, negative hashes
                with self.subTest(map_class=map_class.__name__):
                    table = map_class(function)
                    for key in range(40):
                        table.put(key, key)
                    for key in range(0, 40, 2):
                        table.remove(key)
                        table.put(key, key + 100)
                    self.assertEqual(len(table), 40)
                    self.assertEqual([table.get(key) for key in range(40)],
                                     [key if key % 2 else key + 100 for key in range(40)])

    def test_two_maps_do_not_share_storage(self):
        for map_class in ALL_MAPS:
            with self.subTest(map_class=map_class.__name__):
                first, second = map_class(), map_class()
                first.put(1, 1)
                self.assertEqual(second.get(1), -1)


class GrowthTests(unittest.TestCase):
    def check_boundary(self, map_class, full):
        table = map_class(identity)
        self.assertEqual(table.bucket_count(), 16)
        for key in range(full):
            table.put(key, key)
        table.put(0, 5)  # an update adds no key
        self.assertEqual(table.bucket_count(), 16)
        table.put(full, full)
        self.assertEqual(table.bucket_count(), 32)
        self.assertEqual([table.get(key) for key in range(full + 1)], [5] + list(range(1, full + 1)))

    def test_chaining_grows_only_past_three_quarters(self):
        self.check_boundary(MyHashMap, 12)
        self.check_boundary(IncrementalHashMap, 12)

    def test_probing_grows_only_past_one_half(self):
        self.check_boundary(LinearProbingHashMap, 8)

    def test_table_does_not_shrink(self):
        for map_class in HASHED_MAPS:
            with self.subTest(map_class=map_class.__name__):
                table = map_class(identity)
                for key in range(100):
                    table.put(key, key)
                buckets = table.bucket_count()
                for key in range(100):
                    table.remove(key)
                self.assertEqual((len(table), table.bucket_count()), (0, buckets))

    def test_ten_thousand_calls(self):
        for map_class in HASHED_MAPS:
            with self.subTest(map_class=map_class.__name__):
                table = map_class()
                for key in range(10**4):
                    table.put(key * 100, key)
                self.assertEqual(len(table), 10**4)
                self.assertTrue(all(table.get(key * 100) == key for key in range(10**4)))

    def test_incremental_growth_has_no_long_call(self):
        def largest_put(map_class):
            counter = CountingHash()
            table = map_class(counter)
            largest = 0
            for key in range(5000):
                before = counter.calls
                table.put(key, key)
                largest = max(largest, counter.calls - before)
            return largest

        # With this hash each old bucket holds at most one key, so a call hashes its own key
        # and at most two moved keys.
        self.assertLessEqual(largest_put(IncrementalHashMap), 3)
        self.assertGreater(largest_put(MyHashMap), 1000)

    def test_incremental_calls_at_every_stage_of_a_move(self):
        # Thirteen keys start a move of 16 old buckets, which lasts eight calls.
        for wait in range(10):
            for key in range(32):
                with self.subTest(wait=wait, key=key):
                    table = IncrementalHashMap(identity)
                    for present in range(13):
                        table.put(present, present + 100)
                    for _ in range(wait):
                        table.get(500)
                    table.put(key, 7)
                    self.assertEqual(table.get(key), 7)
                    table.remove(key)
                    expected = [present + 100 if present < 13 and present != key else -1
                                for present in range(32)]
                    self.assertEqual([table.get(k) for k in range(32)], expected)


class ProbingDeletionTests(unittest.TestCase):
    def test_entry_whose_home_is_the_hole_moves(self):
        table = LinearProbingHashMap(identity)
        for key in (3, 19, 35):  # all three have home slot 3 of 16
            table.put(key, key)
        table.remove(3)
        self.assertEqual([table.get(key) for key in (3, 19, 35)], [-1, 19, 35])

    def test_entry_already_at_home_stays(self):
        table = LinearProbingHashMap(identity)
        for key in (3, 4, 19):  # 19 has home 3 and lands in slot 5
            table.put(key, key)
        table.remove(3)
        self.assertEqual([table.get(key) for key in (3, 4, 19)], [-1, 4, 19])

    def test_cluster_wraps_around_the_end(self):
        table = LinearProbingHashMap(identity)
        for key in (14, 15, 31, 30, 0):  # slots 14, 15, 0, 1, 2
            table.put(key, key)
        table.remove(15)
        self.assertEqual([table.get(key) for key in (14, 15, 31, 30, 0)], [14, -1, 31, 30, 0])
        table.remove(14)
        self.assertEqual([table.get(key) for key in (14, 31, 30, 0)], [-1, 31, 30, 0])


class UniversalHashTests(unittest.TestCase):
    def test_same_seed_gives_same_function(self):
        first = make_universal_hash(random.Random(3))
        second = make_universal_hash(random.Random(3))
        self.assertEqual([first(k) for k in range(50)], [second(k) for k in range(50)])

    def test_modulus_is_prime(self):
        # The 1/m bound needs a prime. Lucas-Lehmer test for the Mersenne number 2**61 - 1.
        self.assertEqual(HASH_PRIME, 2**61 - 1)
        term = 4
        for _ in range(61 - 2):
            term = (term * term - 2) % HASH_PRIME
        self.assertEqual(term, 0)

    def test_multiplier_is_never_zero(self):
        class LowestDraw:
            def randrange(self, start, stop=None):
                return 0 if stop is None else start

        function = make_universal_hash(LowestDraw())
        self.assertEqual([function(key) for key in (0, 1, LARGEST)], [0, 1, LARGEST])

    def test_collision_rate_of_a_bad_pair_for_modulo(self):
        # Keys 0 and 16 always collide under key % 16. The bound for a random draw is 1/16.
        draws = 4000
        collisions = 0
        for seed in range(draws):
            function = make_universal_hash(random.Random(seed))
            collisions += function(0) % 16 == function(16) % 16
        self.assertLess(collisions / draws, 0.085)
        self.assertGreater(collisions, 0)


class ConsoleTests(unittest.TestCase):
    def test_no_output(self):
        self.assertEqual(run_commands("0"), "")
        self.assertEqual(run_commands("2\nput 1 2\nremove 1"), "")

    def test_blank_lines_and_spaces(self):
        self.assertEqual(run_commands("\n 2 \n\n put  3   4 \n\nget 3\n\n"), "4")

    def test_bad_input(self):
        bad_inputs = (
            "", "x", "-1", "1 2", "2\nget 1", "1\nget 1\nget 1", "1\nput 1", "1\nput 1 2 3",
            "1\nget", "1\nget 1 2", "1\nremove", "1\nGET 1", "1\nclear", "1\nget -1", "1\nget +1",
            "1\nget 1.0", "1\nget \u0663", "1\nget \u00b2", "\u0661\nget 1", "1\nget 1000001",
            "1\nput 1 1000001",
        )
        for text in bad_inputs:
            with self.subTest(text=text), self.assertRaises(ValueError):
                run_commands(text)


class RandomTests(unittest.TestCase):
    def compare(self, table, rng, keys, steps, put_share):
        brute = PairList()
        for _ in range(steps):
            key = rng.choice(keys)
            roll = rng.random()
            if roll < put_share:
                value = rng.randint(0, LARGEST)
                table.put(key, value)
                brute.put(key, value)
            elif roll < put_share + 0.2:
                self.assertEqual(table.get(key), brute.get(key))
            else:
                table.remove(key)
                brute.remove(key)
            self.assertEqual(len(table), len(brute.pairs))
        for key in keys:
            self.assertEqual(table.get(key), brute.get(key))

    def test_against_brute_force(self):
        rng = random.Random(48)
        hashes = (identity, constant, lambda key: key // 3, None)
        for round_number in range(40):
            keys = rng.sample(range(120), 60) + [LARGEST]
            put_share = rng.choice((0.4, 0.6, 0.75))
            for map_class in HASHED_MAPS:
                for index, function in enumerate(hashes):
                    with self.subTest(round=round_number, map_class=map_class.__name__, hash=index):
                        chosen = function or make_universal_hash(rng)
                        self.compare(map_class(chosen), rng, keys, 150, put_share)

    def test_direct_addressing_and_console_against_brute_force(self):
        rng = random.Random(49)
        table, brute = DirectAddressMap(), PairList()
        lines, expected = [], []
        for _ in range(2000):
            key, value = rng.randint(0, 40), rng.randint(0, LARGEST)
            name = rng.choice(("put", "get", "remove"))
            if name == "put":
                lines.append(f"put {key} {value}")
                table.put(key, value)
                brute.put(key, value)
            elif name == "get":
                lines.append(f"get {key}")
                expected.append(str(brute.get(key)))
                self.assertEqual(table.get(key), brute.get(key))
            else:
                lines.append(f"remove {key}")
                table.remove(key)
                brute.remove(key)
        self.assertEqual(run_commands("\n".join([str(len(lines))] + lines)), "\n".join(expected))


if __name__ == "__main__":
    unittest.main()
