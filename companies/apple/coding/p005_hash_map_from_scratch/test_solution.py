import random
import unittest

from solution import (MAX_MOVED_PER_CALL, FlatHashMap, MyHashMap, MyIntMap,
                      SteadyHashMap, bucket_index)

GENERIC_MAPS = (MyHashMap, SteadyHashMap, FlatHashMap)


class PairList:
    """Brute force: an unsorted list of [key, value] pairs."""

    def __init__(self):
        self.pairs = []

    def put(self, key, value):
        for pair in self.pairs:
            if pair[0] == key:
                pair[1] = value
                return
        self.pairs.append([key, value])

    def get(self, key):
        for k, v in self.pairs:
            if k == key:
                return v
        return None

    def remove(self, key):
        self.pairs = [p for p in self.pairs if p[0] != key]

    def contains_key(self, key):
        return any(k == key for k, _ in self.pairs)

    def size(self):
        return len(self.pairs)


class Key:
    """A key with a hash chosen by the test. It counts equality checks."""

    checks = 0

    def __init__(self, name, hash_value):
        self.name = name
        self.hash_value = hash_value

    def __hash__(self):
        return self.hash_value

    def __eq__(self, other):
        Key.checks += 1
        return isinstance(other, Key) and self.name == other.name


class GenericMapTests(unittest.TestCase):
    def each(self):
        for cls in GENERIC_MAPS:
            with self.subTest(cls=cls.__name__):
                yield cls

    def test_example_1_basic_calls(self):
        for cls in self.each():
            m = cls()
            m.put("apple", 3)
            m.put("pear", 5)
            self.assertEqual(m.get("apple"), 3)
            m.put("apple", 7)
            self.assertEqual(m.get("apple"), 7)
            self.assertEqual(m.size(), 2)
            m.remove("pear")
            self.assertFalse(m.contains_key("pear"))
            self.assertIsNone(m.get("pear"))
            m.remove("pear")
            self.assertEqual(m.size(), 1)

    def test_example_2_none_key_and_value(self):
        for cls in self.each():
            m = cls()
            self.assertFalse(m.contains_key(None))
            m.put(None, "x")
            m.put("k", None)
            self.assertEqual(m.get(None), "x")
            self.assertIsNone(m.get("k"))
            self.assertTrue(m.contains_key("k"))
            self.assertFalse(m.contains_key("other"))
            self.assertEqual(m.size(), 2)
            m.remove("k")
            self.assertFalse(m.contains_key("k"))

    def test_empty_map(self):
        for cls in self.each():
            m = cls()
            self.assertEqual(m.size(), 0)
            self.assertIsNone(m.get(1))
            m.remove(1)
            self.assertEqual(m.size(), 0)
            self.assertEqual(m.capacity(), 16)

    def test_equal_keys_that_are_different_objects(self):
        for cls in self.each():
            m = cls()
            m.put(("a", 1), "first")
            m.put(tuple(["a", 1]), "second")
            m.put(1, "int")
            m.put(1.0, "float")
            self.assertEqual(m.get(("a", 1)), "second")
            self.assertEqual(m.get(1), "float")
            self.assertEqual(m.size(), 2)

    def test_nan_key_finds_itself(self):
        for cls in self.each():
            m = cls()
            nan = float("nan")
            m.put(nan, 1)
            m.put(nan, 2)
            self.assertEqual(m.get(nan), 2)
            self.assertEqual(m.size(), 1)

    def test_unhashable_key_changes_nothing(self):
        for cls in self.each():
            m = cls()
            for call in (lambda: m.put([], 1), lambda: m.get([]),
                         lambda: m.remove([]), lambda: m.contains_key([])):
                with self.assertRaises(TypeError):
                    call()
            self.assertEqual(m.size(), 0)

    def test_negative_hashes_and_natural_collision(self):
        # In CPython hash(-1) == hash(-2) == -2.
        for cls in self.each():
            m = cls()
            for k in range(-50, 50):
                m.put(k, k * k)
            m.remove(-1)
            self.assertFalse(m.contains_key(-1))
            for k in range(-50, 50):
                if k != -1:
                    self.assertEqual(m.get(k), k * k)

    def test_all_keys_collide_and_removal_at_each_position(self):
        for cls in self.each():
            for gone in range(5):
                m = cls(16)
                keys = [Key(i, 7) for i in range(5)]
                for k in keys:
                    m.put(k, k.name)
                m.remove(Key(gone, 7))
                self.assertEqual(m.size(), 4)
                for k in keys:
                    expected = None if k.name == gone else k.name
                    self.assertEqual(m.get(k), expected)
                # Overwriting a key past the gap must not create a second copy.
                m.put(Key((gone + 1) % 5, 7), "new")
                self.assertEqual(m.size(), 4)
                m.remove(Key((gone + 1) % 5, 7))
                self.assertFalse(m.contains_key(Key((gone + 1) % 5, 7)))

    def test_collisions_at_the_last_position_wrap(self):
        for cls in self.each():
            m = cls(16)
            keys = [Key(i, 15) for i in range(6)]
            for k in keys:
                m.put(k, k.name)
            self.assertEqual([m.get(k) for k in keys], list(range(6)))

    def test_capacity_validation(self):
        for cls in self.each():
            for bad in (0, -1, -16, 3, 12, 16.0, "16", None, True):
                with self.assertRaises(ValueError):
                    cls(bad)

    def test_capacity_one_grows(self):
        for cls in self.each():
            m = cls(1)
            self.assertIsNone(m.get("a"))
            for i in range(100):
                m.put(i, -i)
                self.assertEqual(m.size(), i + 1)
                self.assertEqual([m.get(j) for j in range(i + 1)], [-j for j in range(i + 1)])

    def test_overwrites_never_grow(self):
        for cls, count in ((MyHashMap, 12), (SteadyHashMap, 12), (FlatHashMap, 8)):
            with self.subTest(cls=cls.__name__):
                m = cls()
                for i in range(count):
                    m.put(i, i)
                for _ in range(20):
                    for i in range(count):
                        m.put(i, i + 1)
                self.assertEqual(m.capacity(), 16)
                m.put(count, 0)
                self.assertEqual(m.capacity(), 32)

    def test_load_limit_holds_after_each_put(self):
        for cls, top, bottom in ((MyHashMap, 3, 4), (SteadyHashMap, 3, 4), (FlatHashMap, 1, 2)):
            with self.subTest(cls=cls.__name__):
                m = cls()
                for i in range(3000):
                    m.put(i, i)
                    self.assertLessEqual(bottom * m.size(), top * m.capacity())
                self.assertLessEqual(m.capacity(), 8192)

    def test_lookups_stay_cheap_when_high_bits_differ(self):
        for cls in self.each():
            m = cls()
            keys = [Key(i, i << 16) for i in range(1000)]
            for k in keys:
                m.put(k, k.name)
            Key.checks = 0
            for k in keys:
                self.assertEqual(m.get(Key(k.name, k.hash_value)), k.name)
            self.assertLessEqual(Key.checks, 20_000)

    def test_random_against_brute_force(self):
        rng = random.Random(5)
        for cls in self.each():
            for trial in range(60):
                m, brute = cls(rng.choice([1, 2, 4, 16])), PairList()
                span = rng.choice([5, 40, 150])
                spread = rng.choice([1, 3, 1000])
                put_share = rng.choice([0.35, 0.6, 0.9])
                for _ in range(400):
                    name = rng.randrange(span)
                    key = Key(name, (name % spread) - 2)
                    roll = rng.random()
                    if roll < put_share:
                        value = rng.choice([None, rng.randrange(100)])
                        m.put(key, value)
                        brute.put(key, value)
                    else:
                        m.remove(key)
                        brute.remove(key)
                    probe = rng.randrange(span)
                    look = Key(probe, (probe % spread) - 2)
                    self.assertEqual(m.get(look), brute.get(look))
                    self.assertEqual(m.contains_key(look), brute.contains_key(look))
                    self.assertEqual(m.size(), brute.size())
                for name in range(span):
                    key = Key(name, (name % spread) - 2)
                    self.assertEqual(m.get(key), brute.get(key))


class BucketIndexTests(unittest.TestCase):
    def test_example_3_high_bits_matter(self):
        hashes = [0x00010000, 0x00020000, 0x00030000]
        self.assertEqual([h % 16 for h in hashes], [0, 0, 0])
        self.assertEqual(len({bucket_index(h, 16) for h in hashes}), 3)

    def test_range_and_determinism(self):
        for capacity in (1, 2, 16, 1024):
            for h in (0, 1, -1, -2, 2**31, -2**31, 2**63 - 1, -2**63):
                i = bucket_index(h, capacity)
                self.assertTrue(0 <= i < capacity)
                self.assertEqual(i, bucket_index(h, capacity))

    def test_bad_capacity(self):
        for bad in (0, -8, 6, True, 8.0):
            with self.assertRaises(ValueError):
                bucket_index(5, bad)


class SteadyTests(unittest.TestCase):
    def test_example_4_growth_is_spread_out(self):
        m = SteadyHashMap(16)
        for i in range(13):
            m.put(i, i)
            self.assertEqual(m.last_moved(), 0)
        self.assertEqual(m.capacity(), 32)
        moved = []
        for i in range(13, 25):
            m.put(i, i)
            moved.append(m.last_moved())
            self.assertEqual([m.get(j) for j in range(i + 1)], list(range(i + 1)))
        self.assertLessEqual(max(moved), MAX_MOVED_PER_CALL)
        self.assertEqual(sum(moved), 13)
        self.assertEqual(m.capacity(), 64)

    def test_every_move_ends_before_the_next_growth(self):
        for start in (1, 2, 4, 16):
            m = SteadyHashMap(start)
            capacity, waiting = m.capacity(), 0
            for i in range(20_000):
                m.put(i, i)
                self.assertLessEqual(m.last_moved(), MAX_MOVED_PER_CALL)
                waiting -= m.last_moved()
                if m.capacity() != capacity:
                    self.assertEqual(waiting, 0)
                    self.assertEqual(m.capacity(), 2 * capacity)
                    capacity, waiting = m.capacity(), m.size()

    def test_limit_holds_when_every_key_collides(self):
        m = SteadyHashMap(16)
        moved = 0
        for i in range(100):
            m.put(Key(i, 3), i)
            self.assertLessEqual(m.last_moved(), MAX_MOVED_PER_CALL)
            moved += m.last_moved()
        # Growth starts at 13, 25, 49 and 97 keys. Only the last may be unfinished.
        self.assertGreaterEqual(moved, 13 + 25 + 49)
        for i in range(100):
            self.assertEqual(m.get(Key(i, 3)), i)

    def test_overwrite_and_remove_during_growth(self):
        for target in range(13):
            m = SteadyHashMap(16)
            for i in range(13):
                m.put(i, i)
            m.put(target, "new")
            self.assertEqual(m.size(), 13)
            m.remove(target)
            self.assertEqual(m.size(), 12)
            for i in range(100, 130):
                m.put(i, i)
                self.assertFalse(m.contains_key(target))
            self.assertEqual(m.size(), 42)

    def test_removes_at_the_growth_edge(self):
        # Size swings around the limit while a move is still running.
        for start in (1, 2, 4, 16):
            m, brute = SteadyHashMap(start), PairList()
            for i in range(120):
                m.put(i, i)
                brute.put(i, i)
                if i % 3 == 2:
                    m.remove(i - 2)
                    brute.remove(i - 2)
                self.assertLessEqual(m.last_moved(), MAX_MOVED_PER_CALL)
                self.assertEqual(m.size(), brute.size())
                self.assertLessEqual(4 * m.size(), 3 * m.capacity())
                self.assertEqual([m.get(j) for j in range(i + 1)],
                                 [brute.get(j) for j in range(i + 1)])

    def test_reads_do_not_move_entries(self):
        m = SteadyHashMap(16)
        for i in range(13):
            m.put(i, i)
        m.put(0, 0)
        before = m.last_moved()
        for i in range(13):
            m.get(i)
            m.contains_key(i)
        self.assertEqual(m.last_moved(), before)
        total = before
        for _ in range(12):
            m.remove("absent")
            total += m.last_moved()
        self.assertEqual(total, 13)
        m.remove("absent")
        self.assertEqual(m.last_moved(), 0)


class FlatTests(unittest.TestCase):
    def test_churn_does_not_fill_or_grow_the_table(self):
        m = FlatHashMap(16)
        for i in range(5000):
            m.put(i, i)
            self.assertEqual(m.get(i), i)
            m.remove(i)
            self.assertIsNone(m.get(i))
            self.assertEqual(m.capacity(), 16)
        self.assertEqual(m.size(), 0)

    def test_nine_live_keys_grow_but_a_reused_slot_does_not(self):
        m = FlatHashMap(16)
        for i in range(8):
            m.put(Key(i, 5), i)
        m.remove(Key(3, 5))
        m.put(Key(99, 5), 99)  # takes the freed slot
        self.assertEqual((m.capacity(), m.size()), (16, 8))
        m.put(Key(100, 5), 100)
        self.assertEqual((m.capacity(), m.size()), (32, 9))
        for i in (0, 1, 2, 4, 5, 6, 7, 99, 100):
            self.assertEqual(m.get(Key(i, 5)), i)
        self.assertFalse(m.contains_key(Key(3, 5)))

    def test_search_ends_when_every_used_slot_is_a_tombstone(self):
        for start in (1, 2, 16):
            m = FlatHashMap(start)
            for i in range(200):
                m.put(Key(i, 0), i)
                self.assertFalse(m.contains_key(Key(-1, 0)))
                m.remove(Key(i, 0))
            self.assertEqual(m.size(), 0)
            self.assertLessEqual(m.capacity(), 16)

    def test_removed_slot_does_not_hide_an_existing_key(self):
        m = FlatHashMap(16)
        a, b = Key("a", 4), Key("b", 4)
        m.put(a, 1)
        m.put(b, 2)
        m.remove(a)
        m.put(b, 3)
        self.assertEqual(m.size(), 1)
        m.remove(b)
        self.assertFalse(m.contains_key(b))


class IntMapTests(unittest.TestCase):
    def test_example_5(self):
        m = MyIntMap()
        m.put(4, 40)
        m.put(9, 0)
        self.assertEqual(m.get(4), 40)
        self.assertEqual(m.get(9), 0)
        self.assertEqual(m.get(5), -1)
        m.put(4, 41)
        self.assertEqual(m.get(4), 41)
        m.remove(4)
        m.remove(4)
        self.assertEqual(m.get(4), -1)

    def test_limits(self):
        m = MyIntMap()
        m.put(0, 1_000_000)
        m.put(1_000_000, 0)
        self.assertEqual((m.get(0), m.get(1_000_000)), (1_000_000, 0))
        for bad in (-1, 1_000_001, True, 1.0, "1"):
            for call in (lambda: m.put(bad, 1), lambda: m.put(1, bad),
                         lambda: m.get(bad), lambda: m.remove(bad)):
                with self.assertRaises(ValueError):
                    call()
        self.assertEqual(m.get(1), -1)


if __name__ == "__main__":
    unittest.main()
