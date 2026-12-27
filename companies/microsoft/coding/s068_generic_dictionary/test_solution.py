import gc
import math
import random
import struct
import time
import unittest
import weakref

from solution import (
    INITIAL_BUCKETS,
    WASTE_ALLOWANCE,
    ComparerDictionary,
    GenericDictionary,
    from_bytes,
    make_byte_hash,
    to_bytes,
)


def same(left, right):
    """Type-strict equality, the key rule of the base problem. 0.0 equals -0.0, NaN equals NaN."""
    if type(left) is not type(right):
        return False
    if type(left) is float:
        return left == right or (left != left and right != right)
    if type(left) in (tuple, list):
        return len(left) == len(right) and all(same(a, b) for a, b in zip(left, right))
    return left == right


class BruteForce:
    """One unsorted list of pairs."""

    def __init__(self):
        self.pairs = []

    def put(self, key, value):
        self.remove(key)
        self.pairs.append((key, value))

    def get(self, key, default=None):
        for stored, value in self.pairs:
            if same(stored, key):
                return value
        return default

    def remove(self, key):
        for index, (stored, _) in enumerate(self.pairs):
            if same(stored, key):
                del self.pairs[index]
                return True
        return False


def random_key(rng, depth=0):
    kind = rng.randrange(7 if depth < 2 else 6)
    if kind == 0:
        return rng.choice([None, True, False])
    if kind == 1:
        return rng.randint(-3, 3)
    if kind == 2:
        return rng.choice([0.0, -0.0, 1.0, 2.0, -1.0, math.inf, math.nan])
    if kind == 3:
        return "".join(rng.choice("ab") for _ in range(rng.randrange(4)))
    if kind == 4:
        return bytes(rng.choice(b"ab") for _ in range(rng.randrange(4)))
    if kind == 5:
        return rng.choice([2**64, -(2**64), 127, 128, -128, -129])
    return tuple(random_key(rng, depth + 1) for _ in range(rng.randrange(3)))


class Examples(unittest.TestCase):
    def test_example_1_mixed_types(self):
        table = GenericDictionary()
        table.put("name", [1, 2])
        table.put(42, "a longer value")
        table.put((1, "x"), None)
        self.assertEqual(table.get("name"), [1, 2])
        self.assertEqual(table.get(42), "a longer value")
        self.assertIsNone(table.get((1, "x")))
        self.assertTrue(table.contains((1, "x")))
        self.assertFalse(table.contains("other"))
        self.assertEqual(table.get("other", "none"), "none")
        table.put(42, b"\x00")
        self.assertEqual(table.get(42), b"\x00")
        self.assertEqual(len(table), 3)
        self.assertTrue(table.remove("name"))
        self.assertFalse(table.remove("name"))
        self.assertEqual(len(table), 2)

    def test_example_2_types_matter(self):
        table = GenericDictionary()
        keys = [1, 1.0, True, "1", b"1", (1,)]
        for position, key in enumerate(keys):
            table.put(key, position)
        self.assertEqual(len(table), 6)
        for position, key in enumerate(keys):
            self.assertEqual(table.get(key), position)

    def test_example_3_copy(self):
        table = GenericDictionary()
        value = [1, 2]
        table.put("k", value)
        value.append(3)
        self.assertEqual(table.get("k"), [1, 2])
        table.get("k").append(9)
        self.assertEqual(table.get("k"), [1, 2])

    def test_example_4_all_keys_collide(self):
        table = GenericDictionary(lambda data: 7)
        for number in range(1, 4):
            table.put(number, number * 10)
        self.assertTrue(table.remove(2))
        self.assertEqual([table.get(1), table.get(2), table.get(3)], [10, None, 30])

    def test_example_5_custom_rule(self):
        table = ComparerDictionary(lambda s: hash(s.lower()), lambda a, b: a.lower() == b.lower())
        table.put("Seattle", 1)
        table.put("SEATTLE", 2)
        self.assertEqual(table.get("seattle"), 2)
        self.assertEqual(table.items(), [("Seattle", 2)])


class BytesForm(unittest.TestCase):
    ITEMS = [
        None, True, False, 0, 1, -1, 127, 128, -128, -129, 255, 256, 2**200, -(2**200),
        0.0, 1.5, math.inf, -math.inf, "", "a", "\x00", "h\u00e9", "\U0001f600", "\ud800",
        b"", b"a", b"\x00", b"x" * 127, b"x" * 128, b"x" * 20000, (), ((),), ((), ()), (1, 2), ((1,), 2),
        (1, (2,)), [], [[]], [1, [2, (3,)]], ("ab", "c"), ("a", "bc"), {}, {"a": [1], (2, 3): {}},
    ]

    def test_round_trip_keeps_type(self):
        for item in self.ITEMS:
            back = from_bytes(to_bytes(item))
            self.assertIs(type(back), type(item))
            self.assertEqual(back, item)

    def test_different_items_have_different_bytes(self):
        self.assertEqual(len({to_bytes(item) for item in self.ITEMS}), len(self.ITEMS))

    def test_special_floats(self):
        self.assertEqual(math.copysign(1, from_bytes(to_bytes(-0.0))), -1)
        self.assertTrue(math.isnan(from_bytes(to_bytes(math.nan))))

    def test_deep_nesting(self):
        item = ()
        for _ in range(50000):
            item = (item,)
        back = from_bytes(to_bytes(item))
        depth = 0
        while back:
            back = back[0]
            depth += 1
        self.assertEqual(depth, 50000)
        table = GenericDictionary()
        table.put(item, "deep")
        self.assertEqual(table.get(item), "deep")

    def test_cycle_is_refused_and_sharing_is_not(self):
        loop = [1]
        loop.append(loop)
        with self.assertRaises(ValueError):
            to_bytes(loop)
        shared = [1]
        self.assertEqual(from_bytes(to_bytes([shared, shared])), [[1], [1]])

    def test_malformed_bytes(self):
        whole = to_bytes([1, "abc", {2: 1.5}])
        for end in range(len(whole)):
            with self.assertRaises(ValueError):
                from_bytes(whole[:end])
        for bad in (whole + b"N", b"?", b"{\x01[\x00N", b"S\x01\xff", b"{\x02NTNF"):
            with self.assertRaises(ValueError):
                from_bytes(bad)


class ByteHash(unittest.TestCase):
    def test_seeded_and_in_range(self):
        first, second = make_byte_hash(random.Random(5)), make_byte_hash(random.Random(5))
        for data in (b"", b"a", b"\xff" * 100):
            self.assertEqual(first(data), second(data))
            self.assertTrue(0 <= first(data) < 2**61 - 1)

    def test_length_and_order_count(self):
        hashed = make_byte_hash(random.Random(6))
        data = [b"\x00" * n for n in range(30)] + [b"abcdefgABCDEFG", b"ABCDEFGabcdefg"]
        self.assertEqual(len({hashed(item) for item in data}), len(data))

    def test_spread(self):
        hashed = make_byte_hash(random.Random(7))
        counts = [0] * 64
        for number in range(6400):
            counts[hashed(to_bytes(number * 64)) % 64] += 1
        self.assertLess(max(counts), 200)  # the average is 100


class Generic(unittest.TestCase):
    def test_empty(self):
        table = GenericDictionary()
        self.assertEqual((len(table), table.items(), table.get(1)), (0, [], None))
        self.assertFalse(table.remove(1))
        self.assertEqual((table.live_bytes(), table.storage_bytes()), (0, 0))

    def test_float_keys(self):
        table = GenericDictionary()
        table.put(-0.0, "zero")
        table.put((math.nan,), "nan")
        self.assertEqual(table.get(0.0), "zero")
        other_nan = struct.unpack(">d", b"\xff\xf8\x00\x00\x00\x00\x00\x07")[0]
        self.assertEqual(table.get((other_nan,)), "nan")
        self.assertEqual(len(table), 2)
        self.assertEqual(math.copysign(1, table.items()[0][0]), 1)

    def test_negative_zero_value_is_kept(self):
        table = GenericDictionary()
        table.put(1, -0.0)
        self.assertEqual(math.copysign(1, table.get(1)), -1)

    def test_refused_calls_change_nothing(self):
        class Text(str):
            pass

        table = GenericDictionary()
        table.put("k", 1)
        before = table.storage_bytes()
        for key in ([1], {}, {1}, (1, [2]), object(), Text("k")):
            for call in (lambda: table.put(key, 1), lambda: table.get(key),
                         lambda: table.contains(key), lambda: table.remove(key)):
                with self.assertRaises(TypeError):
                    call()
        for value in ({1}, object(), [object()]):
            with self.assertRaises(TypeError):
                table.put("k", value)
        loop = []
        loop.append(loop)
        with self.assertRaises(ValueError):
            table.put("k", loop)
        self.assertEqual(table.items(), [("k", 1)])
        self.assertEqual(table.storage_bytes(), before)

    def test_growth_boundary(self):
        for table in (GenericDictionary(), ComparerDictionary()):
            for number in range(12):
                table.put(number, number)
                table.put(number, number)  # a replacement adds no key
            self.assertEqual(table.bucket_count(), INITIAL_BUCKETS)
            table.put(12, 12)
            self.assertEqual(table.bucket_count(), 2 * INITIAL_BUCKETS)
            self.assertEqual([table.get(number) for number in range(13)], list(range(13)))

    def test_items_follow_the_latest_put(self):
        table = GenericDictionary()
        for key in "abc":
            table.put(key, 1)
        table.put("a", 2)
        table.remove("b")
        self.assertEqual(table.items(), [("c", 1), ("a", 2)])

    def test_storage_limit(self):
        table = GenericDictionary()
        table.put("other", b"z" * 50)
        for number in range(2000):
            table.put("k", bytes([number % 256]) * (number % 300))
            self.assertLessEqual(table.storage_bytes(), 2 * table.live_bytes() + WASTE_ALLOWANCE)
        self.assertEqual(table.get("k"), bytes([1999 % 256]) * (1999 % 300))
        self.assertEqual(table.get("other"), b"z" * 50)
        for number in range(500):
            table.put(number, b"y" * 100)
        for number in range(500):
            self.assertTrue(table.remove(number))
            self.assertLessEqual(table.storage_bytes(), 2 * table.live_bytes() + WASTE_ALLOWANCE)
        self.assertEqual(len(table), 2)

    def test_storage_limit_is_exact(self):
        # The sweep makes the wasted space pass the limit by a single byte.
        for size in range(1200, 1260):
            table = GenericDictionary()
            table.put("k", b"x" * size)
            table.put("k", b"y" * 200)
            self.assertLessEqual(table.storage_bytes(), 2 * table.live_bytes() + WASTE_ALLOWANCE)
            self.assertEqual(table.get("k"), b"y" * 200)

    def test_few_keys_left_in_a_large_slot_table(self):
        table = GenericDictionary()
        for number in range(50000):
            table.put(number, None)
        for number in range(50000):
            table.remove(number)
        table.put("kept", 7)

        def fastest(target):
            best = math.inf
            for _ in range(5):
                started = time.process_time()
                for number in range(3000):
                    target.put("k", number)
                best = min(best, time.process_time() - started)
            return best

        # These puts cause many copies. Their cost must not follow the old size.
        self.assertLess(fastest(table), 3 * fastest(GenericDictionary()))
        self.assertEqual(table.items(), [("kept", 7), ("k", 2999)])

    def test_copy_keeps_chains_when_keys_share_buckets(self):
        table = GenericDictionary(lambda data: len(data) % 3)
        for number in range(40):
            table.put(b"k" * number, number)
        for step in range(400):
            table.put(b"k" * (step % 7), b"x" * (step % 90))
            table.remove(b"k" * 39)
        for number in range(7, 39):
            self.assertEqual(table.get(b"k" * number), number)
        self.assertEqual(len(table), 39)

    def test_live_bytes(self):
        table = GenericDictionary()
        payload = 0
        for size in (0, 1, 127, 128, 5000):
            table.put(b"k" * size, b"v" * (2 * size))
            payload += 3 * size
        self.assertGreaterEqual(table.live_bytes(), payload)
        self.assertLessEqual(table.live_bytes(), payload + 64 * 5)
        full = table.live_bytes()
        table.put(b"", 1)
        table.remove(b"")
        self.assertLess(table.live_bytes(), full)

    def test_unusual_hash_results(self):
        for code in (0, -1, -5, 2**64, 2**70 + 3):
            table = GenericDictionary(lambda data, code=code: code)
            for number in range(20):
                table.put(number, str(number))
            self.assertEqual([table.get(n) for n in range(20)], [str(n) for n in range(20)])

    def test_random_against_brute_force(self):
        rng = random.Random(68)
        hashes = [None, lambda data: 3, lambda data: len(data), lambda data: sum(data)]
        for round_number in range(60):
            table = GenericDictionary(hashes[round_number % 4])
            brute = BruteForce()
            for _ in range(250):
                key = random_key(rng)
                action = rng.random()
                if action < 0.5:
                    value = [random_key(rng), "v" * rng.randrange(60)]
                    table.put(key, value)
                    brute.put(key, value)
                elif action < 0.75:
                    self.assertEqual(table.remove(key), brute.remove(key))
                else:
                    self.assertTrue(same(table.get(key, "no"), brute.get(key, "no")))
                    self.assertEqual(table.contains(key), brute.get(key, self) is not self)
                self.assertEqual(len(table), len(brute.pairs))
                self.assertLessEqual(table.storage_bytes(), 2 * table.live_bytes() + WASTE_ALLOWANCE)
            self.assertTrue(same(table.items(), brute.pairs))


class Point:
    def __init__(self, x):
        self.x = x


class Comparer(unittest.TestCase):
    def test_default_rule_is_python_equality(self):
        table = ComparerDictionary()
        table.put(1, "int")
        table.put(1.0, "float")
        table.put(True, "bool")
        self.assertEqual((len(table), table.get(1)), (1, "bool"))
        self.assertIs(type(table.items()[0][0]), int)
        table.put(math.nan, "nan")
        self.assertEqual(table.get(math.nan), "nan")
        with self.assertRaises(TypeError):
            table.put([1], 1)

    def test_user_type_and_references(self):
        table = ComparerDictionary(lambda p: hash(p.x), lambda a, b: a.x == b.x)
        value = [1]
        table.put(Point(3), value)
        self.assertIs(table.get(Point(3)), value)
        self.assertIsNone(table.get(Point(4)))

    def test_removed_objects_are_released(self):
        table = ComparerDictionary()
        key, value = Point(1), Point(2)
        watchers = [weakref.ref(key), weakref.ref(value)]
        table.put(key, value)
        table.remove(key)
        del key, value
        gc.collect()
        self.assertEqual([watcher() for watcher in watchers], [None, None])

    def test_random_against_brute_force(self):
        rng = random.Random(680)
        for hash_function in (hash, lambda key: 5, lambda key: -key, lambda key: key % 4):
            table, pairs = ComparerDictionary(hash_function), []
            for step in range(3000):
                key = rng.randrange(80)
                found = next((pair for pair in pairs if pair[0] == key), None)
                action = rng.random()
                if action < 0.5:
                    table.put(key, step)
                    if found:
                        found[1] = step
                    else:
                        pairs.append([key, step])
                elif action < 0.8:
                    self.assertEqual(table.remove(key), found is not None)
                    if found:
                        pairs.remove(found)
                else:
                    self.assertEqual(table.get(key, -1), found[1] if found else -1)
                    self.assertEqual(table.contains(key), found is not None)
                self.assertEqual(len(table), len(pairs))
            self.assertEqual(sorted(table.items()), sorted(map(tuple, pairs)))

    def test_many_keys(self):
        for table in (ComparerDictionary(), GenericDictionary()):
            for number in range(5000):
                table.put(number * 1024, number)
            self.assertTrue(all(table.get(n * 1024) == n for n in range(5000)))
            self.assertFalse(table.contains(1))


if __name__ == "__main__":
    unittest.main()
