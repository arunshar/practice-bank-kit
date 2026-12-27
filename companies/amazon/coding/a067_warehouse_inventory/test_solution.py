import random
import unittest

from solution import InsufficientStockError, Inventory, Item, Warehouse


def build_example():
    """The state used by examples 2 to 5 in question.md."""
    inv = Inventory()
    inv.add_warehouse("W1", "west")
    inv.add_warehouse("W2", "west")
    inv.add_warehouse("E1", "east")
    inv.add("W1", Item("novel", "book"), 5)
    inv.add("W1", Item("atlas", "book"), 2)
    inv.add("W1", Item("robot", "toy"), 4)
    inv.add("W2", Item("robot", "toy"), 1)
    inv.add("E1", Item("novel", "book"), 1)
    return inv


class TestWarehouse(unittest.TestCase):
    def test_example_1(self):
        w = Warehouse("W1", "west")
        w.add(Item("novel", "book"), 5)
        w.add(Item("atlas", "book"), 2)
        self.assertEqual(w.lookup("novel"), 5)
        self.assertEqual(w.count_type("book"), 7)
        w.remove("novel", 3)
        self.assertEqual(w.lookup("novel"), 2)
        self.assertEqual(w.count_type("book"), 4)
        with self.assertRaises(InsufficientStockError):
            w.remove("novel", 3)
        self.assertEqual(w.lookup("novel"), 2)
        self.assertEqual(w.count_type("book"), 4)

    def test_default_quantity_is_one(self):
        w = Warehouse("W1", "west")
        w.add(Item("novel", "book"))
        w.add(Item("novel", "book"))
        w.remove("novel")
        self.assertEqual(w.lookup("novel"), 1)

    def test_removing_exactly_all_units(self):
        w = Warehouse("W1", "west")
        w.add(Item("novel", "book"), 3)
        w.remove("novel", 3)
        self.assertEqual(w.lookup("novel"), 0)
        self.assertEqual(w.count_type("book"), 0)
        self.assertEqual(w.type_counts(), {})
        with self.assertRaises(InsufficientStockError):
            w.remove("novel")

    def test_unknown_item(self):
        w = Warehouse("W1", "west")
        self.assertEqual(w.lookup("novel"), 0)
        self.assertEqual(w.count_type("book"), 0)
        with self.assertRaises(InsufficientStockError):
            w.remove("novel")

    def test_insufficient_stock_is_a_value_error(self):
        self.assertTrue(issubclass(InsufficientStockError, ValueError))
        w = Warehouse("W1", "west")
        with self.assertRaises(ValueError):
            w.remove("novel")

    def test_bad_quantities_change_nothing(self):
        w = Warehouse("W1", "west")
        w.add(Item("novel", "book"), 3)
        for bad in (0, -1, True, 1.5, "2", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    w.add(Item("novel", "book"), bad)
                with self.assertRaises(ValueError):
                    w.remove("novel", bad)
        self.assertEqual(w.lookup("novel"), 3)
        self.assertEqual(w.type_counts(), {"book": 3})

    def test_item_type_is_fixed_even_after_selling_out(self):
        w = Warehouse("W1", "west")
        w.add(Item("novel", "book"), 1)
        with self.assertRaises(ValueError):
            w.add(Item("novel", "toy"), 1)
        w.remove("novel")
        with self.assertRaises(ValueError):
            w.add(Item("novel", "toy"), 1)
        self.assertEqual(w.type_counts(), {})

    def test_bad_names(self):
        for bad in ("", None, 7):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    Item(bad, "book")
                with self.assertRaises(ValueError):
                    Item("novel", bad)
                with self.assertRaises(ValueError):
                    Warehouse(bad, "west")
                with self.assertRaises(ValueError):
                    Warehouse("W1", bad)

    def test_type_counts_is_a_copy(self):
        w = Warehouse("W1", "west")
        w.add(Item("novel", "book"), 2)
        w.type_counts()["book"] = 99
        self.assertEqual(w.count_type("book"), 2)


class TestInventory(unittest.TestCase):
    def assert_example_state(self, inv):
        self.assertEqual(inv.lookup("W1", "novel"), 5)
        self.assertEqual(inv.lookup("W1", "atlas"), 2)
        self.assertEqual(inv.lookup("W1", "robot"), 4)
        self.assertEqual(inv.lookup("W2", "robot"), 1)
        self.assertEqual(inv.lookup("E1", "novel"), 1)
        self.assertEqual(inv.count_in_region("book", "west"), 7)
        self.assertEqual(inv.count_in_region("toy", "west"), 5)
        self.assertEqual(inv.count_in_region("book", "east"), 1)
        self.assertEqual(inv.count_in_region("toy", "east"), 0)

    def test_example_2_count(self):
        inv = build_example()
        self.assert_example_state(inv)
        self.assertEqual(inv.count("book", "W1", "west"), 7)
        self.assertEqual(inv.count("toy", "W2", "west"), 1)
        self.assertEqual(inv.count("book", "W2", "west"), 0)
        self.assertEqual(inv.count("garden", "W2", "west"), 0)
        with self.assertRaises(ValueError):
            inv.count("book", "W1", "east")

    def test_example_3_lowest(self):
        inv = build_example()
        self.assertEqual(inv.lowest_stock_type("west", ["book", "toy"]), "toy")
        self.assertEqual(inv.lowest_stock_type("east", ["book", "toy"]), "toy")
        self.assertEqual(inv.lowest_stock_type("west", ["book", "garden", "toy"]), "garden")
        inv.remove("W1", "novel", 3)
        self.assertEqual(inv.lowest_stock_type("west", ["toy", "book"]), "book")

    def test_example_4_transfer(self):
        inv = build_example()
        inv.transfer("novel", "W1", "E1", 4)
        self.assertEqual(inv.lookup("W1", "novel"), 1)
        self.assertEqual(inv.lookup("E1", "novel"), 5)
        self.assertEqual(inv.count_in_region("book", "west"), 3)
        self.assertEqual(inv.count_in_region("book", "east"), 5)
        with self.assertRaises(InsufficientStockError):
            inv.transfer("novel", "W1", "E1", 2)
        self.assertEqual(inv.count_in_region("book", "west"), 3)
        self.assertEqual(inv.count_in_region("book", "east"), 5)

    def test_example_5_reassign(self):
        inv = build_example()
        inv.reassign_region("W1", "east")
        self.assertEqual(inv.count("book", "W1", "east"), 7)
        with self.assertRaises(ValueError):
            inv.count("book", "W1", "west")
        self.assertEqual(inv.count_in_region("book", "west"), 0)
        self.assertEqual(inv.count_in_region("toy", "west"), 1)
        self.assertEqual(inv.count_in_region("book", "east"), 8)
        self.assertEqual(inv.count_in_region("toy", "east"), 4)
        inv.remove("W1", "robot", 4)  # later writes follow the new region
        self.assertEqual(inv.count_in_region("toy", "east"), 0)
        self.assertEqual(inv.count_in_region("toy", "west"), 1)

    def test_tie_goes_to_earliest_candidate(self):
        inv = build_example()
        inv.add("W2", Item("robot", "toy"), 2)  # west now has 7 books and 7 toys
        self.assertEqual(inv.lowest_stock_type("west", ["toy", "book"]), "toy")
        self.assertEqual(inv.lowest_stock_type("west", ["book", "toy"]), "book")
        self.assertEqual(inv.lowest_stock_type("west", ["b", "a"]), "b")
        self.assertEqual(inv.lowest_stock_type("west", ["book", "book"]), "book")

    def test_sold_out_type_ties_with_unknown_type(self):
        inv = build_example()
        inv.remove("E1", "novel")
        self.assertEqual(inv.lowest_stock_type("east", ["garden", "book"]), "garden")
        self.assertEqual(inv.lowest_stock_type("east", ["book", "garden"]), "book")

    def test_lowest_errors(self):
        inv = build_example()
        with self.assertRaises(ValueError):
            inv.lowest_stock_type("west", [])
        with self.assertRaises(ValueError):
            inv.lowest_stock_type("north", ["book"])

    def test_queries_do_not_create_regions(self):
        inv = build_example()
        for _ in range(2):
            with self.assertRaises(ValueError):
                inv.count_in_region("book", "north")
            with self.assertRaises(ValueError):
                inv.count("book", "W1", "north")

    def test_new_region_starts_empty_and_old_region_stays_known(self):
        inv = Inventory()
        inv.add_warehouse("W1", "west")
        self.assertEqual(inv.count_in_region("book", "west"), 0)
        inv.reassign_region("W1", "north")
        self.assertEqual(inv.count_in_region("book", "north"), 0)
        self.assertEqual(inv.count_in_region("book", "west"), 0)

    def test_new_warehouse_keeps_existing_region_stock(self):
        inv = build_example()
        inv.add_warehouse("W3", "west")
        self.assert_example_state(inv)
        inv.add("W3", Item("robot", "toy"), 1)
        self.assertEqual(inv.count_in_region("toy", "west"), 6)

    def test_reassign_to_same_region_changes_nothing(self):
        inv = build_example()
        inv.reassign_region("W1", "west")
        self.assert_example_state(inv)

    def test_transfer_inside_one_region(self):
        inv = build_example()
        inv.transfer("robot", "W1", "W2", 4)
        self.assertEqual(inv.lookup("W1", "robot"), 0)
        self.assertEqual(inv.lookup("W2", "robot"), 5)
        self.assertEqual(inv.count_in_region("toy", "west"), 5)

    def test_failed_calls_change_nothing(self):
        inv = build_example()
        calls = [
            lambda: inv.add_warehouse("W1", "east"),
            lambda: inv.add_warehouse("", "east"),
            lambda: inv.add_warehouse("N1", ""),
            lambda: inv.add("nope", Item("novel", "book"), 1),
            lambda: inv.add("W1", Item("novel", "book"), 0),
            lambda: inv.add("W1", Item("novel", "book"), -2),
            lambda: inv.add("E1", Item("robot", "book"), 1),  # the type is set in the west
            lambda: inv.remove("nope", "novel", 1),
            lambda: inv.remove("W1", "novel", 6),
            lambda: inv.remove("W1", "novel", -1),
            lambda: inv.remove("W2", "novel", 1),
            lambda: inv.lookup("nope", "novel"),
            lambda: inv.count("book", "nope", "west"),
            lambda: inv.transfer("novel", "W1", "nope", 1),
            lambda: inv.transfer("novel", "nope", "W1", 1),
            lambda: inv.transfer("novel", "W1", "W1", 1),
            lambda: inv.transfer("novel", "W1", "E1", 6),
            lambda: inv.transfer("novel", "W1", "E1", 0),
            lambda: inv.transfer("nothing", "W1", "E1", 1),
            lambda: inv.reassign_region("nope", "east"),
            lambda: inv.reassign_region("W1", ""),
        ]
        for i, call in enumerate(calls):
            with self.subTest(call=i):
                with self.assertRaises(ValueError):
                    call()
                self.assert_example_state(inv)

    def test_rejected_first_add_does_not_fix_the_type(self):
        inv = Inventory()
        inv.add_warehouse("W1", "west")
        with self.assertRaises(ValueError):
            inv.add("W1", Item("novel", "toy"), 0)
        inv.add("W1", Item("novel", "book"), 1)
        self.assertEqual(inv.count_in_region("book", "west"), 1)

    def test_one_string_is_not_a_candidate_list(self):
        inv = build_example()
        with self.assertRaises(ValueError):
            inv.lowest_stock_type("west", "toy")
        self.assertEqual(inv.lowest_stock_type("west", ("toy",)), "toy")

    def test_type_stays_fixed_after_the_last_unit_leaves_the_system(self):
        inv = Inventory()
        inv.add_warehouse("W1", "west")
        inv.add_warehouse("E1", "east")
        inv.add("W1", Item("novel", "book"), 1)
        inv.remove("W1", "novel")
        with self.assertRaises(ValueError):
            inv.add("E1", Item("novel", "toy"), 1)
        self.assertEqual(inv.count_in_region("toy", "east"), 0)

    def test_move_away_and_back_with_a_sold_out_type(self):
        inv = build_example()
        inv.remove("W1", "robot", 4)
        inv.reassign_region("W1", "east")
        inv.add("W1", Item("robot", "toy"), 2)
        inv.reassign_region("W1", "west")
        self.assertEqual(inv.count_in_region("toy", "west"), 3)
        self.assertEqual(inv.count_in_region("toy", "east"), 0)
        self.assertEqual(inv.count_in_region("book", "east"), 1)


class TestRandomAgainstBruteForce(unittest.TestCase):
    """The brute force stores one number per (warehouse, item) and sums it for every question."""

    def test_random_histories(self):
        rng = random.Random(67)
        type_of = {"i0": "a", "i1": "a", "i2": "b", "i3": "c", "i4": "c"}
        regions = ["r0", "r1", "r2"]
        for _ in range(60):
            inv = Inventory()
            region_of = {}
            units = {}
            for n, region in enumerate(regions + ["r0", "r1"]):
                inv.add_warehouse(f"w{n}", region)
                region_of[f"w{n}"] = region
            names = sorted(region_of)

            def total(item_type, wanted):
                return sum(q for (w, i), q in units.items()
                           if type_of[i] == item_type and w in wanted)

            for _ in range(80):
                action = rng.choice(["add", "add", "remove", "remove", "transfer", "region"])
                w, v = rng.sample(names, 2)
                item = rng.choice(sorted(type_of))
                q = rng.randint(1, 4)
                held = units.get((w, item), 0)
                if action == "add":
                    inv.add(w, Item(item, type_of[item]), q)
                    units[w, item] = held + q
                elif action == "region":
                    region_of[w] = rng.choice(regions)
                    inv.reassign_region(w, region_of[w])
                else:
                    if action == "remove":
                        def call():
                            inv.remove(w, item, q)
                    else:
                        def call():
                            inv.transfer(item, w, v, q)
                    if q > held:
                        with self.assertRaises(InsufficientStockError):
                            call()
                    else:
                        call()
                        units[w, item] = held - q
                        if action == "transfer":
                            units[v, item] = units.get((v, item), 0) + q

                self.assertEqual(inv.lookup(w, item), units.get((w, item), 0))
                for region in regions:
                    inside = {x for x in names if region_of[x] == region}
                    want = {t: total(t, inside) for t in "abcz"}
                    for t in "abcz":
                        self.assertEqual(inv.count_in_region(t, region), want[t])
                    cands = [rng.choice("abcz") for _ in range(rng.randint(1, 4))]
                    low = min(want[t] for t in cands)
                    first = next(t for t in cands if want[t] == low)
                    self.assertEqual(inv.lowest_stock_type(region, cands), first)
                t = rng.choice("abcz")
                self.assertEqual(inv.count(t, w, region_of[w]), total(t, {w}))


if __name__ == "__main__":
    unittest.main()
