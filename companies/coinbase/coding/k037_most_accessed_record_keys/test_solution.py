import random
import unittest

from solution import Database, FrequentQueryDatabase, StoredKeyDatabase, run_commands


def rank(counts, n):
    """Brute force: pick the best remaining key, n times."""
    left = dict(counts)
    picked = []
    while left and len(picked) < n:
        best = None
        for key, count in left.items():
            if best is None or count > left[best] or (count == left[best] and key < best):
                best = key
        picked.append(best)
        del left[best]
    return picked


class BothDesigns(unittest.TestCase):
    def designs(self):
        return (Database, FrequentQueryDatabase)

    def test_example_one(self):
        for cls in self.designs():
            db = cls()
            self.assertIsNone(db.set("a", "x", "1"))
            self.assertIsNone(db.set("b", "x", "2"))
            self.assertEqual(db.get("b", "x"), "2")
            self.assertEqual(db.top_n(2), ["b", "a"])

    def test_example_two(self):
        for cls in self.designs():
            db = cls()
            db.set("b", "x", "1")
            self.assertIsNone(db.get("a", "x"))
            self.assertEqual(db.top_n(5), ["a", "b"])
            self.assertIs(db.delete("b", "x"), True)
            self.assertIs(db.delete("b", "x"), False)
            self.assertEqual(db.top_n(1), ["b"])
            self.assertEqual(db.operation_count("b"), 3)
            self.assertEqual(db.operation_count("a"), 1)

    def test_empty_and_queries_are_not_counted(self):
        for cls in self.designs():
            db = cls()
            self.assertEqual(db.top_n(1), [])
            self.assertEqual(db.operation_count("a"), 0)
            self.assertEqual(db.top_n(10), [])
            db.set("a", "f", "")
            db.top_n(1)
            db.operation_count("a")
            self.assertEqual(db.operation_count("a"), 1)
            self.assertEqual(db.get("a", "f"), "")

    def test_counts_belong_to_the_key_not_the_field(self):
        for cls in self.designs():
            db = cls()
            db.set("b", "f", "1")
            db.set("b", "g", "2")
            db.set("a", "f", "3")
            self.assertEqual(db.operation_count("b"), 2)
            self.assertEqual(db.top_n(2), ["b", "a"])
            self.assertTrue(db.delete("b", "f"))
            self.assertEqual(db.get("b", "g"), "2")

    def test_tie_order_is_string_order(self):
        for cls in self.designs():
            db = cls()
            for key in ["b", "a2", "a10", "Z", "\u00e9"]:
                db.get(key, "f")
            self.assertEqual(db.top_n(9), ["Z", "a10", "a2", "b", "\u00e9"])
            self.assertEqual(db.top_n(2), ["Z", "a10"])

    def test_invalid_arguments_change_nothing(self):
        for cls in self.designs():
            db = cls()
            db.set("a", "f", "1")
            for bad in (0, -1, True, 1.0, "1", None):
                with self.assertRaises(ValueError):
                    db.top_n(bad)
            bad_calls = [
                lambda: db.set("", "f", "1"), lambda: db.set("a", "", "1"),
                lambda: db.set("a", "f", 2), lambda: db.set("a", "f", None),
                lambda: db.get("a", ""), lambda: db.get(1, "f"),
                lambda: db.delete("a", None), lambda: db.delete("", "f"),
                lambda: db.operation_count(""),
            ]
            for call in bad_calls:
                with self.assertRaises(ValueError):
                    call()
            self.assertEqual(db.operation_count("a"), 1)
            self.assertEqual(db.top_n(9), ["a"])
            self.assertEqual(db.get("a", "f"), "1")

    def test_random_against_brute_force(self):
        for cls in self.designs():
            rng = random.Random(37)
            for _ in range(200):
                db, records, counts = cls(), {}, {}
                for _ in range(80):
                    op = rng.choice(["set", "get", "delete", "top"])
                    key, field = rng.choice("abcde"), rng.choice("fg")
                    if op == "top":
                        n = rng.randint(1, 7)
                        self.assertEqual(db.top_n(n), rank(counts, n))
                        continue
                    counts[key] = counts.get(key, 0) + 1
                    if op == "set":
                        value = str(rng.randint(0, 9))
                        db.set(key, field, value)
                        records[key, field] = value
                    elif op == "get":
                        self.assertEqual(db.get(key, field), records.get((key, field)))
                    else:
                        existed = records.pop((key, field), None) is not None
                        self.assertEqual(db.delete(key, field), existed)
                    self.assertEqual(db.operation_count(key), counts[key])


class StoredKeys(unittest.TestCase):
    def test_misses_are_not_counted(self):
        db = StoredKeyDatabase()
        self.assertIsNone(db.get("a", "f"))
        self.assertFalse(db.delete("a", "f"))
        self.assertEqual(db.top_n(3), [])
        db.set("a", "f", "")
        self.assertIsNone(db.get("a", "g"))
        self.assertFalse(db.delete("a", "g"))
        self.assertEqual(db.operation_count("a"), 1)
        self.assertEqual(db.get("a", "f"), "")
        self.assertEqual(db.operation_count("a"), 2)

    def test_emptied_record_loses_its_count(self):
        db = StoredKeyDatabase()
        db.set("a", "f", "1")
        db.set("a", "g", "2")
        self.assertTrue(db.delete("a", "f"))
        self.assertEqual(db.operation_count("a"), 3)
        self.assertTrue(db.delete("a", "g"))
        self.assertEqual(db.operation_count("a"), 0)
        self.assertEqual(db.top_n(3), [])
        db.set("a", "f", "3")
        self.assertEqual(db.operation_count("a"), 1)

    def test_invalid_arguments(self):
        db = StoredKeyDatabase()
        for call in (lambda: db.get("", "f"), lambda: db.delete("a", ""), lambda: db.top_n(0)):
            with self.assertRaises(ValueError):
                call()

    def test_random_against_brute_force(self):
        rng = random.Random(3737)
        for _ in range(200):
            db, records, counts = StoredKeyDatabase(), {}, {}
            for _ in range(80):
                op = rng.choice(["set", "get", "delete"])
                key, field = rng.choice("abc"), rng.choice("fg")
                if op == "set":
                    db.set(key, field, "v")
                    records.setdefault(key, set()).add(field)
                    counts[key] = counts.get(key, 0) + 1
                else:
                    hit = field in records.get(key, set())
                    if op == "get":
                        self.assertEqual(db.get(key, field), "v" if hit else None)
                    else:
                        self.assertEqual(db.delete(key, field), hit)
                    if hit:
                        counts[key] += 1
                        if op == "delete":
                            records[key].remove(field)
                            if not records[key]:
                                del counts[key]
                n = rng.randint(1, 4)
                self.assertEqual(db.top_n(n), rank(counts, n))


class Commands(unittest.TestCase):
    def test_commands(self):
        results = run_commands([
            ["SET", "a", "x", "1"], ["SET", "b", "x", "2"], ["GET", "b", "x"],
            ["TOP", "2"], ["DELETE", "a", "x"], ["DELETE", "a", "x"], ["TOP", "01"],
        ])
        self.assertEqual(results, [None, None, "2", ["b", "a"], True, False, ["a"]])
        self.assertEqual(run_commands([]), [])
        self.assertEqual(run_commands([["TOP", "10"]]), [[]])

    def test_each_run_starts_empty(self):
        run_commands([["SET", "a", "x", "1"]])
        self.assertEqual(run_commands([["TOP", "1"]]), [[]])

    def test_bad_commands(self):
        bad = [
            [], ["PUT", "a"], ["set", "a", "x", "1"], ["SET", "a", "x"], ["GET", "a"],
            ["DELETE", "a", "x", "y"], ["TOP"], ["TOP", "1", "2"], ["TOP", "0"], ["TOP", "-1"],
            ["TOP", "+1"], ["TOP", " 1"], ["TOP", "1.5"], ["TOP", ""],
            ["TOP", "\u0663"], ["TOP", "\u00b2"], ["TOP", "1_0"], ["TOP", 1],
        ]
        for command in bad:
            with self.subTest(command=command), self.assertRaises(ValueError):
                run_commands([command])


class Adversarial(unittest.TestCase):
    def test_huge_n_and_look_alike_keys(self):
        for cls in (Database, FrequentQueryDatabase):
            db = cls()
            db.get("\u00e9", "f")
            db.get("e\u0301", "f")
            db.get("e\u0301", "f")
            self.assertEqual(db.top_n(10**30), ["e\u0301", "\u00e9"])
        self.assertEqual(
            run_commands([["GET", "a", "x"], ["TOP", "9" * 30]]), [None, ["a"]])

    def test_overtaking_and_new_ties(self):
        for cls in (Database, FrequentQueryDatabase):
            db = cls()
            for key in "bbbaa":
                db.get(key, "f")
            self.assertEqual(db.top_n(1), ["b"])
            db.get("a", "f")
            self.assertEqual(db.top_n(2), ["a", "b"])
            db.get("b", "f")
            self.assertEqual(db.top_n(1), ["b"])


if __name__ == "__main__":
    unittest.main()
