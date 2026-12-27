"""Tests for h017. Both stores must pass the same checks."""
import random
import unittest

from solution import CycleError, FastWriteKeyStore, KeyStore

STORES = (KeyStore, FastWriteKeyStore)


class SlowStore:
    """Brute force: keep the raw entries and expand every reference on each read."""

    def __init__(self):
        self.entries = {}

    def _depends(self, key, target):
        entry = self.entries.get(key)
        if not isinstance(entry, list):
            return False
        return any(ref == target or self._depends(ref, target) for ref in entry)

    def set_value(self, key, value):
        self.entries[key] = value

    def set_sum(self, key, refs):
        if any(ref != key and ref not in self.entries for ref in refs):
            raise KeyError(key)
        if any(ref == key or self._depends(ref, key) for ref in refs):
            raise CycleError(key)
        self.entries[key] = list(refs)

    def get_value(self, key):
        entry = self.entries[key]
        if isinstance(entry, list):
            return sum(self.get_value(ref) for ref in entry)
        return entry

    def delete_key(self, key):
        if key not in self.entries:
            raise KeyError(key)
        if any(isinstance(e, list) and key in e for k, e in self.entries.items() if k != key):
            raise ValueError(key)
        del self.entries[key]


def outcome(store, name, *args):
    """Run one call and return its result, or the type of the error it raised."""
    try:
        return getattr(store, name)(*args)
    except (KeyError, ValueError) as error:
        return type(error)


class TestStores(unittest.TestCase):
    def each(self):
        for cls in STORES:
            with self.subTest(store=cls.__name__):
                yield cls()

    def source_store(self, store):
        store.set_value("A", 5)
        store.set_value("B", 10)
        store.set_sum("C", ["A", "B"])
        store.set_sum("D", ["C", "C", "A"])
        return store

    def test_example_1_source(self):
        for store in self.each():
            self.source_store(store)
            self.assertEqual(store.get_value("C"), 15)
            self.assertEqual(store.get_value("D"), 35)
            store.set_value("A", 100)
            self.assertEqual(store.get_value("D"), 320)
            self.assertEqual(store.get_value("C"), 110)

    def test_example_2_number_replaces_sum(self):
        for store in self.each():
            self.source_store(store)
            store.set_value("C", 1)
            self.assertEqual(store.get_value("D"), 7)
            store.set_value("B", 999)
            self.assertEqual(store.get_value("C"), 1)
            self.assertEqual(store.get_value("D"), 7)
            store.set_value("A", 6)
            self.assertEqual(store.get_value("D"), 8)

    def test_example_3_cycle_is_refused(self):
        for store in self.each():
            self.source_store(store)
            with self.assertRaises(CycleError):
                store.set_sum("A", ["B", "D"])
            self.assertEqual(store.get_value("A"), 5)
            self.assertEqual(store.get_value("D"), 35)
            store.set_value("A", 100)
            store.set_value("B", 0)
            self.assertEqual(store.get_value("D"), 300)

    def test_example_4_delete(self):
        for store in self.each():
            self.source_store(store)
            with self.assertRaises(ValueError):
                store.delete_key("C")
            store.delete_key("D")
            store.delete_key("C")
            with self.assertRaises(KeyError):
                store.get_value("C")
            self.assertEqual(store.get_value("A"), 5)

    def test_self_reference(self):
        for store in self.each():
            with self.assertRaises(CycleError):
                store.set_sum("X", ["X"])
            with self.assertRaises(KeyError):
                store.get_value("X")
            store.set_value("X", 3)
            with self.assertRaises(CycleError):
                store.set_sum("X", ["X", "X"])
            self.assertEqual(store.get_value("X"), 3)

    def test_unknown_keys(self):
        for store in self.each():
            store.set_value("A", 1)
            store.set_sum("S", ["A"])
            with self.assertRaises(KeyError):
                store.get_value("missing")
            with self.assertRaises(KeyError):
                store.delete_key("missing")
            with self.assertRaises(KeyError):
                store.set_sum("S", ["A", "missing"])
            with self.assertRaises(KeyError):  # an unknown ref is reported before a cycle
                store.set_sum("A", ["S", "missing"])
            self.assertEqual(store.get_value("S"), 1)
            store.set_value("A", 2)
            self.assertEqual(store.get_value("S"), 2)

    def test_empty_sum(self):
        for store in self.each():
            store.set_sum("E", [])
            self.assertEqual(store.get_value("E"), 0)
            store.set_sum("S", ["E", "E"])
            store.set_value("E", 4)
            self.assertEqual(store.get_value("S"), 8)

    def test_redefined_sum_forgets_old_refs(self):
        for store in self.each():
            self.source_store(store)
            store.set_sum("C", ["B", "B"])
            self.assertEqual(store.get_value("D"), 45)
            store.set_value("A", 0)
            self.assertEqual(store.get_value("C"), 20)
            self.assertEqual(store.get_value("D"), 40)
            store.set_sum("A", ["C"])  # allowed now, because C no longer reads A
            self.assertEqual(store.get_value("D"), 60)

    def test_repeat_count_can_change(self):
        for store in self.each():
            store.set_value("A", 3)
            store.set_sum("S", ["A", "A", "A"])
            store.set_sum("S", ["A"])
            store.set_value("A", 10)
            self.assertEqual(store.get_value("S"), 10)

    def test_value_that_crosses_zero_or_stays(self):
        for store in self.each():
            store.set_value("A", 0)
            store.set_sum("S", ["A", "A"])
            self.assertEqual(store.get_value("S"), 0)
            for value in (0, -4, -4, 4, 0):
                store.set_value("A", value)
                self.assertEqual(store.get_value("S"), 2 * value)

    def test_sum_becomes_number_with_equal_value(self):
        for store in self.each():
            self.source_store(store)
            store.set_value("C", 15)  # same value, but C must stop following A and B
            store.set_value("A", 6)
            self.assertEqual(store.get_value("C"), 15)
            self.assertEqual(store.get_value("D"), 36)

    def test_new_formula_with_an_equal_value_switches_refs(self):
        for store in self.each():
            store.set_value("A", -2)
            store.set_value("B", -2)
            store.set_sum("S", ["A"])
            store.set_sum("T", ["S", "S"])
            store.set_sum("S", ("B",))  # the value stays -2, but the refs change
            store.set_value("A", 50)
            self.assertEqual(store.get_value("T"), -4)
            store.set_value("B", 0)
            self.assertEqual(store.get_value("S"), 0)
            self.assertEqual(store.get_value("T"), 0)

    def test_routes_of_different_length(self):
        # END hears from A directly and through a long chain, so it must wait.
        for store in self.each():
            store.set_value("A", 1)
            store.set_sum("m0", ["A"])
            for i in range(1, 50):
                store.set_sum(f"m{i}", [f"m{i - 1}", "A"])
            store.set_sum("END", ["A", "m49", "m0", "m49"])
            store.set_sum("AFTER", ["END", "A"])
            for value in (-3, 0, 10**30):
                store.set_value("A", value)
                self.assertEqual(store.get_value("END"), 102 * value)
                self.assertEqual(store.get_value("AFTER"), 103 * value)

    def test_delete_then_create_again(self):
        for store in self.each():
            store.set_value("A", 5)
            store.set_sum("S", ["A"])
            self.assertEqual(store.get_value("S"), 5)
            store.set_value("S", 1)
            store.delete_key("A")  # nothing uses A any more
            store.set_value("A", 9)
            self.assertEqual(store.get_value("A"), 9)
            self.assertEqual(store.get_value("S"), 1)

    def test_delete_returns_uses(self):
        for store in self.each():
            store.set_value("A", 5)
            store.set_sum("S", ["A", "A"])
            store.set_sum("T", ["A"])
            store.delete_key("S")
            with self.assertRaises(ValueError):
                store.delete_key("A")
            store.delete_key("T")
            store.delete_key("A")
            with self.assertRaises(KeyError):
                store.get_value("A")

    def test_caller_may_change_its_list(self):
        for store in self.each():
            store.set_value("A", 1)
            refs = ["A"]
            store.set_sum("S", refs)
            refs.append("A")
            store.set_value("A", 2)
            self.assertEqual(store.get_value("S"), 2)

    def test_bad_arguments(self):
        for store in self.each():
            store.set_value("A", 1)
            store.set_value("B", 1)
            for key in ("", 7, None):
                for name, args in (("set_value", (key, 1)), ("set_sum", (key, ["A"])),
                                   ("set_sum", ("S", ["A", key])), ("get_value", (key,)),
                                   ("delete_key", (key,))):
                    with self.assertRaises(ValueError):
                        getattr(store, name)(*args)
            for value in (1.5, "1", None, True):
                with self.assertRaises(ValueError):
                    store.set_value("A", value)
            with self.assertRaises(ValueError):
                store.set_sum("S", "AB")
            self.assertEqual(store.get_value("A"), 1)

    def test_long_chain(self):
        size = 20_000
        for store in self.each():
            store.set_value("k0", 1)
            for i in range(1, size):
                store.set_sum(f"k{i}", [f"k{i - 1}"])
            self.assertEqual(store.get_value(f"k{size - 1}"), 1)
            store.set_value("k0", 7)
            self.assertEqual(store.get_value(f"k{size - 1}"), 7)
            with self.assertRaises(CycleError):
                store.set_sum("k0", [f"k{size - 1}"])

    def test_many_paths(self):
        # k300 reaches k0 along 2 ** 300 routes, so walking each route cannot finish.
        for store in self.each():
            store.set_value("k0", 1)
            store.set_value("other", 1)
            for i in range(1, 301):
                store.set_sum(f"k{i}", [f"k{i - 1}", f"k{i - 1}", "other"])
            self.assertEqual(store.get_value("k300"), 2 ** 300 + 2 ** 300 - 1)
            store.set_value("k0", 0)
            self.assertEqual(store.get_value("k300"), 2 ** 300 - 1)

    def test_many_writes_few_reads(self):
        store = FastWriteKeyStore()
        size = 20_000
        store.set_value("base", 0)
        for i in range(size):
            store.set_sum(f"s{i}", ["base", f"s{i - 1}"] if i else ["base"])
        self.assertEqual(store.get_value(f"s{size - 1}"), 0)
        for value in range(1, 50_001):
            store.set_value("base", value)
        self.assertEqual(store.get_value(f"s{size - 1}"), 50_000 * size)

    def test_random_against_brute_force(self):
        rng = random.Random(17)
        names = ["a", "b", "c", "d", "e", "f"]
        seen = set()
        for _ in range(400):
            slow = SlowStore()
            stores = [cls() for cls in STORES]
            for _ in range(40):
                key = rng.choice(names)
                kind = rng.choice(["set_value", "set_value", "set_sum", "set_sum",
                                   "set_sum", "delete_key", "get_value"])
                if kind == "set_value":
                    args = (key, rng.randint(-3, 3))
                elif kind == "set_sum":
                    args = (key, [rng.choice(names) for _ in range(rng.randint(0, 3))])
                else:
                    args = (key,)
                want = outcome(slow, kind, *args)
                seen.add((kind, want if isinstance(want, type) else "ok"))
                for store in stores:
                    self.assertEqual(outcome(store, kind, *args), want, (kind, args))
                if rng.random() < 0.5:  # skip some full reads, so old reads can go stale
                    for name in names:
                        want = outcome(slow, "get_value", name)
                        for store in stores:
                            self.assertEqual(outcome(store, "get_value", name), want)
        # The random calls must reach every kind of refusal.
        for case in (("set_sum", CycleError), ("set_sum", KeyError),
                     ("delete_key", KeyError), ("delete_key", ValueError)):
            self.assertIn(case, seen)


if __name__ == "__main__":
    unittest.main()
