import random
import sys
import threading
import unittest

from solution import FastWaitlist, RestaurantWaitlist


class SlowModel:
    """Restates the rules with one list and full scans."""

    def __init__(self):
        self.line = []  # (group_id, size) in the order of joining

    def join(self, group_id, size):
        if any(g == group_id for g, _ in self.line):
            return False
        self.line.append((group_id, size))
        return True

    def leave(self, group_id):
        before = len(self.line)
        self.line = [entry for entry in self.line if entry[0] != group_id]
        return len(self.line) < before

    def find_first_match(self, table_size):
        return next((g for g, size in self.line if size <= table_size), None)

    def serve(self, table_size):
        group_id = self.find_first_match(table_size)
        self.leave(group_id)
        return group_id

    def waiting(self):
        return [g for g, _ in self.line]


class Cases:
    """Cases that both classes must pass."""

    def new(self):
        raise NotImplementedError

    def new_with(self, *parties):
        w = self.new()
        for group_id, size in parties:
            self.assertIs(w.join(group_id, size), True)
        return w

    def test_source_example_lookup_only(self):
        w = self.new_with(("Alice", 2), ("Bob", 4), ("Carol", 6))
        self.assertEqual(w.find_first_match(3), "Alice")
        self.assertEqual(w.find_first_match(5), "Alice")
        self.assertIs(w.leave("Alice"), True)
        self.assertEqual(w.find_first_match(5), "Bob")
        self.assertIsNone(w.find_first_match(2))

    def test_source_example_serve(self):
        w = self.new_with(("A", 2), ("B", 4), ("C", 3), ("D", 2))
        self.assertIs(w.leave("B"), True)
        self.assertEqual(w.serve(4), "A")
        self.assertEqual(w.serve(3), "C")
        self.assertIsNone(w.serve(1))
        self.assertEqual(w.waiting(), ["D"])

    def test_own_example_join_order_beats_size(self):
        w = self.new_with(("A", 6), ("B", 1), ("C", 4))
        self.assertEqual(w.serve(4), "B")
        self.assertEqual(w.serve(6), "A")
        self.assertEqual(w.serve(6), "C")
        self.assertIsNone(w.serve(6))

    def test_exact_fit_and_one_seat_too_few(self):
        w = self.new_with(("A", 4))
        self.assertIsNone(w.find_first_match(3))
        self.assertEqual(w.find_first_match(4), "A")
        self.assertEqual(w.find_first_match(5), "A")

    def test_lookup_does_not_remove(self):
        w = self.new_with(("A", 2), ("B", 2))
        self.assertEqual([w.find_first_match(2) for _ in range(3)], ["A"] * 3)
        self.assertEqual(w.waiting(), ["A", "B"])

    def test_table_much_larger_than_any_party(self):
        w = self.new_with(("A", 3), ("B", 1))
        self.assertEqual(w.find_first_match(10**12), "A")
        self.assertEqual(w.serve(10**12), "A")
        self.assertEqual(w.serve(10**12), "B")

    def test_repeated_id(self):
        w = self.new_with(("A", 2), ("B", 2))
        self.assertIs(w.join("A", 5), False)  # the first entry stays as it was
        self.assertEqual(w.waiting(), ["A", "B"])
        self.assertEqual(w.find_first_match(2), "A")

    def test_a_party_can_join_again_at_the_end(self):
        w = self.new_with(("A", 2), ("B", 2))
        w.leave("A")
        self.assertIs(w.join("A", 2), True)
        self.assertEqual(w.serve(2), "B")
        self.assertEqual(w.serve(2), "A")
        self.assertIs(w.join("A", 3), True)
        self.assertIsNone(w.find_first_match(2))
        self.assertEqual(w.find_first_match(3), "A")

    def test_leave_from_the_front_middle_and_end(self):
        for gone, first in (("A", "B"), ("B", "A"), ("C", "A")):
            with self.subTest(gone=gone):
                w = self.new_with(("A", 2), ("B", 2), ("C", 2))
                w.leave(gone)
                self.assertEqual(w.find_first_match(2), first)
                self.assertEqual(w.waiting(), [g for g in "ABC" if g != gone])

    def test_each_change_at_the_front_moves_the_answer(self):
        w = self.new_with(("A", 2), ("B", 3), ("C", 2), ("D", 3), ("E", 1))
        for gone in "ABCD":  # the next party has another size each time
            self.assertEqual(w.find_first_match(3), gone)
            self.assertIs(w.leave(gone), True)
        self.assertEqual(w.find_first_match(3), "E")

    def test_refused_join_leaves_no_trace(self):
        w = self.new_with(("A", 2))
        self.assertIs(w.join("A", 5), False)
        self.assertIs(w.leave("A"), True)
        self.assertIsNone(w.find_first_match(9))
        self.assertIs(w.join("A", 5), True)
        self.assertIsNone(w.find_first_match(4))
        self.assertEqual(w.serve(5), "A")
        self.assertEqual(w.waiting(), [])

    def test_leave_of_an_absent_party(self):
        w = self.new_with(("A", 2))
        self.assertIs(w.leave("B"), False)
        w.serve(2)
        self.assertIs(w.leave("A"), False)

    def test_empty_list(self):
        w = self.new()
        self.assertIsNone(w.find_first_match(4))
        self.assertIsNone(w.serve(4))
        self.assertEqual(w.waiting(), [])

    def test_bad_arguments_change_nothing(self):
        w = self.new_with(("A", 2))
        for size in (0, -1, True, 2.0, "2", None):
            with self.subTest(size=size):
                for call in (lambda: w.join("B", size), lambda: w.serve(size),
                             lambda: w.find_first_match(size)):
                    with self.assertRaises(ValueError):
                        call()
        for group_id in ("", None, 7):
            with self.subTest(group_id=group_id):
                with self.assertRaises(ValueError):
                    w.join(group_id, 2)
                with self.assertRaises(ValueError):
                    w.leave(group_id)
        self.assertEqual(w.waiting(), ["A"])

    def test_returned_list_is_a_copy(self):
        w = self.new_with(("A", 2))
        w.waiting().clear()
        self.assertEqual(w.waiting(), ["A"])

    def test_random_against_slow_model(self):
        rng = random.Random(132)
        for _ in range(150):
            fast, slow = self.new(), SlowModel()
            for _ in range(60):
                name = rng.choice(["join", "join", "leave", "serve", "find_first_match"])
                args = [f"p{rng.randrange(12)}"] if name in ("join", "leave") else []
                args += [] if name == "leave" else [rng.randint(1, 9)]
                self.assertEqual(getattr(fast, name)(*args), getattr(slow, name)(*args))
                self.assertEqual(fast.waiting(), slow.waiting())

    def run_threads(self, target, count):
        interval = sys.getswitchinterval()
        self.addCleanup(sys.setswitchinterval, interval)
        sys.setswitchinterval(1e-6)  # switch threads often, to expose races
        errors, start = [], threading.Barrier(count)

        def body(index):
            try:
                start.wait()
                target(index)
            except Exception as error:  # reported in the main thread
                errors.append(error)

        threads = [threading.Thread(target=body, args=(i,)) for i in range(count)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(errors, [])

    def test_no_party_is_served_twice(self):
        w = self.new_with(*((f"p{i}", i % 8 + 1) for i in range(400)))
        served = [[] for _ in range(4)]

        def host(index):
            for _ in range(401):  # a fixed limit, so that a bug cannot loop forever
                group_id = w.serve(8)
                if group_id is not None:
                    served[index].append(group_id)

        self.run_threads(host, 4)
        self.assertEqual(sorted(sum(served, [])), sorted(f"p{i}" for i in range(400)))
        for group in served:  # each host sees the parties in the order of joining
            self.assertEqual(group, sorted(group, key=lambda g: int(g[1:])))

    def test_one_side_wins_when_a_party_leaves_during_serve(self):
        for _ in range(60):
            w = self.new_with(("A", 2))
            out = {}

            def act(index, w=w, out=out):
                if index:
                    out["left"] = w.leave("A")
                else:
                    out["served"] = w.serve(2)

            self.run_threads(act, 2)
            self.assertEqual(out["served"], None if out["left"] else "A")
            self.assertEqual(w.waiting(), [])


class RestaurantWaitlistTests(Cases, unittest.TestCase):
    def new(self):
        return RestaurantWaitlist()

    def test_huge_party(self):
        w = self.new_with(("A", 10**15), ("B", 1))
        self.assertEqual(w.find_first_match(10), "B")
        self.assertEqual(w.find_first_match(10**15), "A")

    def test_long_line(self):
        w = self.new()
        n = 30_000
        for i in range(n):
            w.join(f"p{i}", 2)
        for i in range(n - 1, n // 2, -1):
            w.leave(f"p{i}")
        for i in range(n // 2 + 1):
            self.assertEqual(w.serve(2), f"p{i}")
        self.assertEqual(w.waiting(), [])


class FastWaitlistTests(Cases, unittest.TestCase):
    def new(self):
        return FastWaitlist(9)

    def test_largest_table(self):
        for largest in (1, 2, 3, 4, 7, 8):
            with self.subTest(largest=largest):
                w = FastWaitlist(largest)
                self.assertIs(w.join("A", largest), True)
                with self.assertRaises(ValueError):
                    w.join("B", largest + 1)
                self.assertEqual(w.find_first_match(largest), "A")
                self.assertEqual(w.find_first_match(largest + 1), "A")
                if largest > 1:
                    self.assertIsNone(w.find_first_match(largest - 1))
                self.assertEqual(w.waiting(), ["A"])

    def test_bad_largest_table(self):
        for bad in (0, -1, True, 3.0, "3", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                FastWaitlist(bad)

    def test_many_sizes(self):
        n = 4000
        fast = FastWaitlist(n)
        for size in range(n, 0, -1):  # the largest party comes first
            fast.join(f"p{size}", size)
        for table in range(1, n + 1):
            self.assertEqual(fast.find_first_match(table), f"p{table}")


if __name__ == "__main__":
    unittest.main()
