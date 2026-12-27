"""Tests for m051. Every list is built by helpers inside this file."""
import random
import unittest

from solution import (Node, delete_value, insert, insert_and_return_min,
                      is_sorted_circular)


class GuardedNode(Node):
    """A node that stops a test when its links are read too many times.

    A loop that never ends then fails with a message and does not hang.
    """

    reads_left = 0

    @property
    def next(self):
        GuardedNode.reads_left -= 1
        if GuardedNode.reads_left < 0:
            raise AssertionError("the code followed far too many links")
        return self._link

    @next.setter
    def next(self, node):
        self._link = node


def allow_reads(count):
    GuardedNode.reads_left = 20 * count + 200


def ring(values):
    """Return the nodes of a circular list that holds the values in this order."""
    nodes = [GuardedNode(v) for v in values]
    for i, node in enumerate(nodes):
        node.next = nodes[(i + 1) % len(nodes)]
    allow_reads(len(nodes))
    return nodes


def trip(start, size):
    """Return the nodes of one trip from start, which must close after size nodes."""
    allow_reads(size)
    out, cur = [], start
    for _ in range(size):
        if not isinstance(cur, Node):
            raise AssertionError("the links reach something that is not a node")
        out.append(cur)
        cur = cur.next
    if len({id(x) for x in out}) != size or cur is not start:
        raise AssertionError(f"the list is not one loop of {size} nodes")
    return out


def rotations(values):
    return [values[i:] + values[:i] for i in range(len(values))]


class Base(unittest.TestCase):
    def check_insert(self, values, insert_val, fn=insert):
        """Insert, compare with a sorted array, and return the result node."""
        old = ring(values)
        result = fn(old[0] if old else None, insert_val)
        self.assertIsInstance(result, Node)
        nodes = trip(result, len(values) + 1)
        got = [x.val for x in nodes]
        # Brute force: some rotation must equal the sorted array.
        low = sorted(values + [insert_val])
        self.assertTrue(any(low == r for r in rotations(got))
                        if len(got) <= 40 else self.one_drop(got, low),
                        f"insert {insert_val} into {values} gave {got}")
        # Without the new node, the old nodes follow each other as before.
        old_ids = [id(x) for x in old]
        old_set = set(old_ids)
        kept = [id(x) for x in nodes if id(x) in old_set]
        self.assertEqual(len(kept), len(old_ids))
        if old:
            at = kept.index(old_ids[0])
            self.assertEqual(kept[at:] + kept[:at], old_ids)
            self.assertEqual([x.val for x in old], values)
        return result

    @staticmethod
    def one_drop(got, low):
        cut = [i for i in range(len(got)) if got[i - 1] > got[i]]
        at = cut[0] if cut else 0
        return got[at:] + got[:at] == low


class InsertTests(Base):
    def test_source_example_middle(self):
        self.check_insert([3, 4, 1], 2)

    def test_source_example_empty(self):
        node = insert(None, 1)
        self.assertEqual(node.val, 1)
        self.assertIs(node.next, node)

    def test_my_examples(self):
        for values, v in [([3, 4, 1], 9), ([3, 4, 1], 0), ([5], 2),
                          ([1, 2, 2, 3], 2), ([3, 3, 3], 5)]:
            with self.subTest(values=values, v=v):
                self.check_insert(values, v)

    def test_single_node(self):
        for v in (4, 5, 6):
            with self.subTest(v=v):
                self.check_insert([5], v)

    def test_all_equal_keeps_every_node(self):
        for size in (2, 3, 7):
            for v in (2, 3, 4):
                with self.subTest(size=size, v=v):
                    self.check_insert([3] * size, v)

    def test_new_extremes_and_ties_from_every_head(self):
        for start in rotations([1, 1, 4, 6, 6]):
            for v in range(0, 8):
                with self.subTest(start=start, v=v):
                    self.check_insert(start, v)

    def test_interior_tie_from_every_head(self):
        for start in rotations([1, 2, 2, 3]):
            with self.subTest(start=start):
                self.check_insert(start, 2)

    def test_equal_value_elsewhere_is_not_the_start(self):
        # Another node repeats the value of head, so a check by value stops too early.
        self.check_insert([2, 2, 2, 5, 1], 3)
        self.check_insert([2, 5, 1, 2, 2], 4)

    def test_range_limits(self):
        for start in rotations([-10**6, 0, 10**6]):
            for v in (-10**6, -1, 0, 1, 10**6):
                with self.subTest(start=start, v=v):
                    self.check_insert(start, v)

    def test_bad_value_leaves_list_alone(self):
        for bad in (None, "2", 2.0, True):
            with self.subTest(bad=bad):
                nodes = ring([3, 4, 1])
                with self.assertRaises(ValueError):
                    insert(nodes[0], bad)
                self.assertEqual([x.val for x in trip(nodes[0], 3)], [3, 4, 1])
                with self.assertRaises(ValueError):
                    insert(None, bad)

    def test_largest_size(self):
        values = list(range(0, 20_000, 2))
        for shift in (0, 1, 5_000):
            start = values[shift:] + values[:shift]
            for v in (-1, 1, 9_999, 19_997, 19_999):
                self.check_insert(start, v)
        self.check_insert([7] * 10_000, 8)

    def test_repeated_inserts(self):
        rng = random.Random(51)
        # A guarded first node stops the test if a later insert never ends.
        head, seen = ring([0])[0], [0]
        for _ in range(200):
            allow_reads(len(seen))
            v = rng.randint(-20, 20)
            head = insert(head, v)
            seen.append(v)
            got = [x.val for x in trip(head, len(seen))]
            self.assertTrue(self.one_drop(got, sorted(seen)))

    def test_random_against_sorted_array(self):
        rng = random.Random(510)
        for _ in range(4_000):
            values = sorted(rng.randint(-4, 4) for _ in range(rng.randint(0, 8)))
            if values:
                values = rng.choice(rotations(values))
            self.check_insert(values, rng.randint(-6, 6))


class ReturnMinTests(Base):
    def check(self, values, v):
        result = self.check_insert(values, v, fn=insert_and_return_min)
        got = [x.val for x in trip(result, len(values) + 1)]
        self.assertEqual(got, sorted(values + [v]))

    def test_small_cases(self):
        for values, v in [([], 1), ([3, 4, 1], 2), ([3, 4, 1], 0),
                          ([3, 4, 1], 9), ([2, 1, 1], 1), ([3, 3], 3),
                          ([3, 3], 5), ([3, 3], 1)]:
            with self.subTest(values=values, v=v):
                self.check(values, v)

    def test_random(self):
        rng = random.Random(511)
        for _ in range(1_500):
            values = sorted(rng.randint(-3, 3) for _ in range(rng.randint(1, 7)))
            self.check(rng.choice(rotations(values)), rng.randint(-5, 5))

    def test_bad_value(self):
        with self.assertRaises(ValueError):
            insert_and_return_min(None, "1")


class DeleteTests(Base):
    def check(self, values, target):
        old = ring(values)
        result = delete_value(old[0] if old else None, target)
        if target not in values:
            self.assertIs(result, old[0] if old else None)
            if old:
                self.assertEqual([id(x) for x in trip(result, len(old))],
                                 [id(x) for x in old])
            return
        left = sorted(values)
        left.remove(target)
        if not left:
            self.assertIsNone(result)
            return
        nodes = trip(result, len(left))
        self.assertTrue(self.one_drop([x.val for x in nodes], left))
        self.assertLessEqual({id(x) for x in nodes}, {id(x) for x in old})

    def test_small_cases(self):
        for values, target in [([], 1), ([1], 1), ([1], 2), ([1, 2], 1),
                               ([1, 2], 2), ([3, 4, 1], 3), ([3, 4, 1], 4),
                               ([3, 4, 1], 1), ([3, 4, 1], 7), ([2, 2, 2], 2)]:
            with self.subTest(values=values, target=target):
                self.check(values, target)

    def test_random(self):
        rng = random.Random(512)
        for _ in range(1_500):
            values = sorted(rng.randint(-3, 3) for _ in range(rng.randint(1, 7)))
            self.check(rng.choice(rotations(values)), rng.randint(-4, 4))

    def test_survivors_keep_their_order(self):
        for shift in range(5):
            old = ring([1, 1, 2, 3, 3])
            values_left = delete_value(old[shift], 2)
            expected = [id(x) for x in old if x.val != 2]
            got = [id(x) for x in trip(values_left, 4)]
            at = got.index(expected[0])
            self.assertEqual(got[at:] + got[:at], expected)

    def test_bad_target(self):
        for bad in (None, 1.0, False):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                delete_value(ring([0, 1])[0], bad)


class ValidityTests(Base):
    def test_valid_lists(self):
        self.assertIs(is_sorted_circular(None), True)
        for values in ([1], [1, 1], [1, 2], [2, 1], [3, 4, 1], [1, 1, 2, 2]):
            for start in rotations(values):
                with self.subTest(start=start):
                    self.assertIs(is_sorted_circular(ring(start)[0]), True)

    def test_unsorted_loops(self):
        for values in ([1, 3, 2], [1, 2, 1, 2], [4, 3, 2, 1]):
            for start in rotations(values):
                with self.subTest(start=start):
                    self.assertIs(is_sorted_circular(ring(start)[0]), False)

    def test_links_that_end(self):
        for size in range(1, 7):
            nodes = ring(list(range(size)))
            nodes[-1].next = None
            with self.subTest(size=size):
                self.assertIs(is_sorted_circular(nodes[0]), False)

    def test_loop_that_misses_head(self):
        # The last node links back to nodes[entry], so nodes before it are a tail.
        for size in range(2, 8):
            for entry in range(1, size):
                nodes = ring(list(range(size)))
                nodes[-1].next = nodes[entry]
                with self.subTest(size=size, entry=entry):
                    self.assertIs(is_sorted_circular(nodes[0]), False)

    def test_random_order(self):
        rng = random.Random(513)
        for _ in range(1_500):
            values = [rng.randint(0, 3) for _ in range(rng.randint(1, 6))]
            expected = any(r == sorted(values) for r in rotations(values))
            self.assertIs(is_sorted_circular(ring(values)[0]), expected)


if __name__ == "__main__":
    unittest.main()
