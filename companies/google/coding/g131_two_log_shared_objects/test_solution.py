import os
import random
import tempfile
import tracemalloc
import unittest

from solution import (
    shared_objects,
    shared_objects_by_parts,
    shared_objects_from_files,
    shared_objects_with_clients,
)

LOG_A = [("t1", "X", "c1"), ("t2", "X", "c2"), ("t3", "Y", "c1")]
LOG_B = [("t4", "X", "c1"), ("t5", "Z", "c2")]


def brute(log_a, log_b, min_clients=2):
    """Collect all clients of every object, object by object."""
    found = []
    for obj in sorted({row[1] for row in log_a}):
        in_b = any(row[1] == obj for row in log_b)
        clients = {row[2] for row in log_a + log_b if row[1] == obj}
        if in_b and len(clients) >= min_clients:
            found.append(obj)
    return found


def random_logs(rng, rows=14, objects=5, clients=4):
    def log():
        return [(rng.randrange(100), "o%d" % rng.randrange(objects), "c%d" % rng.randrange(clients))
                for _ in range(rng.randint(0, rows))]
    return log(), log()


class MemoryCases:
    """Cases that every version with the threshold of two clients must pass."""

    rounds = 300

    def solve(self, log_a, log_b):
        raise NotImplementedError

    def test_source_example(self):
        self.assertEqual(self.solve(LOG_A, LOG_B), ["X"])

    def test_clients_are_counted_over_both_logs(self):
        # Each log alone shows only one client for the object.
        self.assertEqual(self.solve([(1, "X", "c1")], [(2, "X", "c2")]), ["X"])

    def test_same_client_in_both_logs(self):
        self.assertEqual(self.solve([(1, "X", "c1")] * 3, [(2, "X", "c1")] * 2), [])

    def test_second_client_only_in_one_log(self):
        two, one = [(1, "X", "c1"), (1, "X", "c2")], [(1, "X", "c2")]
        self.assertEqual(self.solve(two, one), ["X"])
        self.assertEqual(self.solve(one, two), ["X"])

    def test_object_in_one_log_only(self):
        rows = [(1, "X", "c1"), (2, "X", "c2")]
        self.assertEqual(self.solve(rows, [(1, "Y", "c1")]), [])
        self.assertEqual(self.solve([(1, "Y", "c1")], rows), [])

    def test_empty_logs(self):
        self.assertEqual(self.solve([], []), [])
        self.assertEqual(self.solve(LOG_A, []), [])
        self.assertEqual(self.solve([], LOG_A), [])

    def test_ascending_order_and_last_objects(self):
        log_a = [(1, obj, "c1") for obj in "dbzac"]
        log_b = [(1, obj, "c2") for obj in "zcdb"]
        self.assertEqual(self.solve(log_a, log_b), ["b", "c", "d", "z"])

    def test_ids_are_exact(self):
        self.assertEqual(self.solve([(1, "x", "c1")], [(1, "X", "c2")]), [])
        self.assertEqual(self.solve([(1, "x", "C1")], [(1, "x", "c1")]), ["x"])
        self.assertEqual(self.solve([(1, "o1", "c")], [(1, "o", "1c")]), [])

    def test_ids_that_sort_around_the_comma(self):
        # "!" comes before the comma and "-" comes after it. So whole lines such as
        # "a!,c" and "a,c" sort in another order than the pairs of object and client.
        objects = ["a", "a!", "a-", "a!b", "b"]
        log_a = [(1, obj, "c1") for obj in objects]
        log_b = [(1, obj, "c2") for obj in reversed(objects) if obj != "a!"]
        self.assertEqual(self.solve(log_a, log_b), ["a", "a!b", "a-", "b"])

    def test_random_against_brute_force(self):
        rng = random.Random(131)
        for _ in range(self.rounds):
            log_a, log_b = random_logs(rng)
            self.assertEqual(self.solve(log_a, log_b), brute(log_a, log_b), (log_a, log_b))


class BaseTests(MemoryCases, unittest.TestCase):
    def solve(self, log_a, log_b):
        return shared_objects(iter(log_a), iter(log_b))


class ThresholdTwoTests(MemoryCases, unittest.TestCase):
    def solve(self, log_a, log_b):
        return shared_objects_with_clients(iter(log_a), iter(log_b), 2)


class FileCases(MemoryCases):
    """The same cases with the two logs written to files."""

    rounds = 20

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.paths = [os.path.join(folder.name, name) for name in ("a.log", "b.log")]
        self.work = os.path.join(folder.name, "work")
        os.mkdir(self.work)

    def write(self, *logs):
        for path, log in zip(self.paths, logs):
            with open(path, "w", encoding="utf-8") as file:
                file.writelines(",".join(map(str, row)) + "\n" for row in log)

    def write_text(self, text_a, text_b="1,X,c2\n"):
        for path, text in zip(self.paths, (text_a, text_b)):
            with open(path, "w", encoding="utf-8", newline="") as file:
                file.write(text)

    def run_files(self):
        raise NotImplementedError

    def solve(self, log_a, log_b):
        self.write(log_a, log_b)
        result = self.run_files()
        self.assertEqual(os.listdir(self.work), [])
        return result

    def test_line_ends(self):
        for text in ("1,X,c1", "1,X,c1\n", "1,X,c1\r\n"):
            with self.subTest(text=text):
                self.write_text(text)
                self.assertEqual(self.run_files(), ["X"])
        self.write_text("1,X,c2\r\n")
        self.assertEqual(self.run_files(), [])

    def test_non_ascii_ids(self):
        rows = [(1, "\u5ba2", "\u00e9"), (1, "\U0001f600", "c"), (1, "\uffee", "c")]
        other = [(1, obj, "d") for _, obj, _ in rows]
        self.assertEqual(self.solve(rows, other), sorted(obj for _, obj, _ in rows))

    def test_malformed_lines(self):
        for bad in ("1,X\n", "1,X,c1,9\n", "1,,c1\n", "1,X,\n", "\n"):
            with self.subTest(bad=bad):
                self.write_text("1,X,c1\n" + bad)
                with self.assertRaises(ValueError):
                    self.run_files()
                self.write_text("1,X,c1\n", bad)
                with self.assertRaises(ValueError):
                    self.run_files()
                self.assertEqual(os.listdir(self.work), [])


class SortedFilesTests(FileCases, unittest.TestCase):
    max_rows = 2

    def run_files(self):
        return list(shared_objects_from_files(*self.paths, self.max_rows, work_dir=self.work))

    def test_many_runs_and_other_thresholds(self):
        rng = random.Random(7)
        for _ in range(4):
            log_a, log_b = random_logs(rng, rows=90, objects=6, clients=7)
            self.write(log_a, log_b)
            for max_rows, min_clients in ((2, 1), (3, 5), (5, 7), (1000, 6)):
                got = list(shared_objects_from_files(*self.paths, max_rows, min_clients, self.work))
                self.assertEqual(got, brute(log_a, log_b, min_clients))
        self.assertEqual(os.listdir(self.work), [])

    def test_clients_that_come_back_are_counted_once(self):
        # The rows change from c1 to c2 and back, also from one log to the other.
        rows = [(i, "X", f"c{i % 2}") for i in range(9)]
        self.write(rows, rows)
        for min_clients, expected in ((2, ["X"]), (3, [])):
            got = list(shared_objects_from_files(*self.paths, 2, min_clients, self.work))
            self.assertEqual(got, expected)

    def test_early_close_removes_the_files(self):
        self.write([(1, obj, "c1") for obj in "abc"], [(1, obj, "c2") for obj in "abc"])
        objects = shared_objects_from_files(*self.paths, 2, work_dir=self.work)
        self.assertEqual(next(objects), "a")
        self.assertNotEqual(os.listdir(self.work), [])
        objects.close()
        self.assertEqual(os.listdir(self.work), [])

    def test_bad_arguments_raise_before_the_iteration(self):
        for max_rows, min_clients in ((1, 2), (0, 2), (True, 2), (2.0, 2), (2, 0), (2, True), (2, "2")):
            with self.subTest(args=(max_rows, min_clients)), self.assertRaises(ValueError):
                shared_objects_from_files(*self.paths, max_rows, min_clients)

    def test_memory_stays_far_below_the_file_size(self):
        rows = 8_000
        self.write([(i, f"object-{i * 7919 % rows:030d}", "c1") for i in range(rows)],
                   [(i, f"object-{i * 104729 % rows:030d}", "c2") for i in range(rows)])
        tracemalloc.start()
        count = sum(1 for _ in shared_objects_from_files(*self.paths, 500, work_dir=self.work))
        peak = tracemalloc.get_traced_memory()[1]
        tracemalloc.stop()
        self.assertEqual(count, rows)
        # Sorting all rows of one log at once takes more than 1.5 million bytes.
        self.assertLess(peak, 750_000)


class PartsTests(FileCases, unittest.TestCase):
    def run_files(self):
        return shared_objects_by_parts(*self.paths, 3, self.work)

    def test_any_number_of_parts(self):
        rng = random.Random(8)
        for parts in (1, 2, 5, 20):
            log_a, log_b = random_logs(rng, rows=60, objects=12, clients=3)
            self.write(log_a, log_b)
            self.assertEqual(shared_objects_by_parts(*self.paths, parts), brute(log_a, log_b))

    def test_bad_arguments(self):
        self.write(LOG_A, LOG_B)
        for parts in (0, -1, True, 2.0, None):
            with self.subTest(parts=parts), self.assertRaises(ValueError):
                shared_objects_by_parts(*self.paths, parts)


class ThresholdTests(unittest.TestCase):
    def test_one_client_is_the_plain_intersection(self):
        self.assertEqual(shared_objects_with_clients(LOG_A, LOG_B, 1), ["X"])
        rows = [(1, "X", "c1"), (1, "Y", "c1")]
        self.assertEqual(shared_objects_with_clients(rows, rows[1:], 1), ["Y"])

    def test_edges_of_the_threshold(self):
        log_a = [(1, "X", "c1"), (1, "X", "c2"), (1, "X", "c1")]
        log_b = [(1, "X", "c2"), (1, "X", "c3")]
        self.assertEqual(shared_objects_with_clients(log_a, log_b, 3), ["X"])
        self.assertEqual(shared_objects_with_clients(log_a, log_b, 4), [])

    def test_bad_threshold(self):
        for bad in (0, -1, True, 2.0, "2", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                shared_objects_with_clients([], [], bad)

    def test_random_against_brute_force(self):
        rng = random.Random(9)
        for _ in range(200):
            log_a, log_b = random_logs(rng, rows=25, objects=4, clients=6)
            for k in range(1, 7):
                self.assertEqual(shared_objects_with_clients(log_a, log_b, k), brute(log_a, log_b, k))


if __name__ == "__main__":
    unittest.main()
