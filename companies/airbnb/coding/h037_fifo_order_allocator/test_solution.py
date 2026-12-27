"""Tests for h037. Run with: practicebank test h037 --target solution"""

import random
import unittest

from solution import OrderAllocator, allocate_order, allocate_unordered, run_order

ABC = [("A", 5), ("B", 10), ("C", 8)]


def brute_force(quantity, batches):
    """Hand out one unit at a time, always from the first batch with stock."""
    stock = [available for _, available in batches]
    given = [0] * len(batches)
    missing = 0
    for _ in range(quantity):
        for i in range(len(stock)):
            if stock[i] > 0:
                stock[i] -= 1
                given[i] += 1
                break
        else:
            missing += 1
    used = [(batches[i][0], given[i]) for i in range(len(batches)) if given[i]]
    left = [(batches[i][0], stock[i]) for i in range(len(batches)) if stock[i]]
    return (used, missing), left


class AllocateOrderTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(allocate_order(12, ABC), ([("A", 5), ("B", 7)], 0))

    def test_bank_examples(self):
        self.assertEqual(allocate_order(30, ABC), (ABC, 7))
        self.assertEqual(allocate_order(5, [("A", 5), ("B", 10)]), ([("A", 5)], 0))
        self.assertEqual(allocate_order(4, [("A", 0), ("B", 10)]), ([("B", 4)], 0))
        self.assertEqual(allocate_order(0, [("A", 5)]), ([], 0))
        self.assertEqual(allocate_order(3, []), ([], 3))

    def test_exact_total_and_one_more(self):
        self.assertEqual(allocate_order(23, ABC), (ABC, 0))
        self.assertEqual(allocate_order(24, ABC), (ABC, 1))

    def test_zero_batches_never_appear(self):
        batches = [("A", 0), ("B", 2), ("C", 0), ("D", 1), ("E", 0)]
        self.assertEqual(allocate_order(9, batches), ([("B", 2), ("D", 1)], 6))

    def test_large_values_stay_exact(self):
        big = 10**18
        self.assertEqual(
            allocate_order(big, [("A", 1), ("B", big)]), ([("A", 1), ("B", big - 1)], 0)
        )

    def test_all_or_nothing(self):
        self.assertEqual(allocate_order(30, ABC, all_or_nothing=True), ([], 30))
        self.assertEqual(allocate_order(24, ABC, all_or_nothing=True), ([], 24))
        self.assertEqual(allocate_order(23, ABC, all_or_nothing=True), (ABC, 0))
        self.assertEqual(allocate_order(0, [], all_or_nothing=True), ([], 0))

    def test_input_is_not_changed(self):
        batches = [("A", 5), ("B", 10)]
        allocate_order(7, batches)
        self.assertEqual(batches, [("A", 5), ("B", 10)])

    def test_invalid_values(self):
        for quantity in (-1, 1.0, "3", None, True):
            with self.subTest(quantity=quantity), self.assertRaises(ValueError):
                allocate_order(quantity, ABC)
        bad_batches = [
            [("A", -1)],
            [("A", 1.5)],
            [("A", True)],
            [("", 1)],
            [("A B", 1)],
            [(7, 1)],
            [("A", 1), ("A", 2)],
        ]
        for batches in bad_batches:
            for quantity in (0, 1, 5):
                with self.subTest(batches=batches, quantity=quantity):
                    with self.assertRaises(ValueError):
                        allocate_order(quantity, batches)

    def test_bad_batch_after_a_full_order(self):
        with self.assertRaises(ValueError):
            allocate_order(1, [("A", 1), ("B", -1)])

    def test_random_against_brute_force(self):
        rng = random.Random(37)
        for _ in range(3000):
            batches = [(f"r{i}", rng.randint(0, 5)) for i in range(rng.randint(0, 6))]
            quantity = rng.randint(0, 25)
            expected, _ = brute_force(quantity, batches)
            self.assertEqual(allocate_order(quantity, batches), expected)

    def test_largest_input(self):
        batches = [(f"r{i}", 1) for i in range(200_000)]
        allocations, missing = allocate_order(200_001, batches)
        self.assertEqual(allocations, batches)
        self.assertEqual(missing, 1)


class RunOrderTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(run_order("12\n3\nA 5\nB 10\nC 8\n"), "A 5\nB 7")

    def test_unfulfilled_line(self):
        self.assertEqual(
            run_order("30\n3\nA 5\nB 10\nC 8"), "A 5\nB 10\nC 8\nUNFULFILLED 7"
        )
        self.assertEqual(run_order("3\n0\n"), "UNFULFILLED 3")

    def test_nothing_to_print(self):
        self.assertEqual(run_order("0\n1\nA 5\n"), "")
        self.assertEqual(run_order("0\n0\n"), "")
        self.assertEqual(run_order(""), "")
        self.assertEqual(run_order(" \n\n"), "")

    def test_windows_line_ends_and_trailing_blank_lines(self):
        self.assertEqual(run_order("6\r\n2\r\nA 5\r\nB 10\r\n\r\n"), "A 5\nB 1")

    def test_id_may_look_like_a_number_or_the_marker(self):
        self.assertEqual(run_order("3\n2\n10 2\nUNFULFILLED 9"), "10 2\nUNFULFILLED 1")

    def test_limits_of_the_source_in_text(self):
        big = 10**18
        text = f"{big}\n3\nA 0\nB {big - 1}\nC {big}\n"
        self.assertEqual(run_order(text), f"B {big - 1}\nC 1")

    def test_bad_text(self):
        bad = [
            "5",
            "x\n0",
            "-1\n0",
            "+1\n0",
            "1.0\n0",
            "\u0665\n0",  # An Arabic-Indic digit five.
            "5\n1\nA \uff15",  # A full-width digit five.
            "\u00b2\n0",  # A superscript two.
            "5\n2\nA 5",
            "5\n1\nA 5\nB 5",
            "5\n1\nA",
            "5\n1\nA 5 6",
            "5\n1\nA -5",
            "5\n2\nA 5\nA 6",
            "5\n2\nA 5\n\nB 6",
        ]
        for text in bad:
            with self.subTest(text=text), self.assertRaises(ValueError):
                run_order(text)


class AllocateUnorderedTests(unittest.TestCase):
    def test_example(self):
        batches = [("C", 8, 30), ("A", 5, 10), ("B", 10, 20)]
        self.assertEqual(allocate_unordered(12, batches), ([("A", 5), ("B", 7)], 0))
        self.assertEqual(batches, [("C", 8, 30), ("A", 5, 10), ("B", 10, 20)])

    def test_equal_times_keep_input_order(self):
        batches = [("Z", 2, 5), ("A", 9, 5), ("M", 1, -4)]
        self.assertEqual(
            allocate_unordered(5, batches), ([("M", 1), ("Z", 2), ("A", 2)], 0)
        )

    def test_shortage_and_empty(self):
        self.assertEqual(allocate_unordered(5, [("A", 2, 1)]), ([("A", 2)], 3))
        self.assertEqual(allocate_unordered(5, []), ([], 5))

    def test_invalid_values(self):
        for batches in (
            [("A", 1, "x")],
            [("A", 1, True)],
            [("A", 1, None)],
            [("A", -1, 0)],
            [("A", 1, 0), ("A", 1, 1)],
        ):
            with self.subTest(batches=batches), self.assertRaises(ValueError):
                allocate_unordered(1, batches)

    def test_batches_may_come_from_a_generator(self):
        batches = [("C", 8, 30), ("A", 5, 10), ("B", 10, 20)]
        self.assertEqual(
            allocate_unordered(12, (batch for batch in batches)),
            ([("A", 5), ("B", 7)], 0),
        )

    def test_random_order_does_not_matter(self):
        rng = random.Random(370)
        for _ in range(500):
            size = rng.randint(0, 7)
            ordered = [(f"r{i}", rng.randint(0, 5)) for i in range(size)]
            shuffled = [(ref, qty, i) for i, (ref, qty) in enumerate(ordered)]
            rng.shuffle(shuffled)
            quantity = rng.randint(0, 25)
            expected, _ = brute_force(quantity, ordered)
            self.assertEqual(allocate_unordered(quantity, shuffled), expected)


class OrderAllocatorTests(unittest.TestCase):
    def test_two_orders(self):
        allocator = OrderAllocator(ABC)
        self.assertEqual(allocator.total_available(), 23)
        self.assertEqual(allocator.allocate(12), ([("A", 5), ("B", 7)], 0))
        self.assertEqual(allocator.remaining_batches(), [("B", 3), ("C", 8)])
        self.assertEqual(allocator.allocate(12), ([("B", 3), ("C", 8)], 1))
        self.assertEqual(allocator.total_available(), 0)
        self.assertEqual(allocator.remaining_batches(), [])

    def test_exact_fit_removes_the_batch(self):
        allocator = OrderAllocator(ABC)
        self.assertEqual(allocator.allocate(5), ([("A", 5)], 0))
        self.assertEqual(allocator.remaining_batches(), [("B", 10), ("C", 8)])

    def test_new_stock_goes_last(self):
        allocator = OrderAllocator([("A", 2)])
        allocator.receive("B", 3)
        self.assertEqual(allocator.allocate(4), ([("A", 2), ("B", 2)], 0))
        allocator.receive("C", 1)
        self.assertEqual(allocator.allocate(2), ([("B", 1), ("C", 1)], 0))

    def test_all_or_nothing_keeps_the_stock(self):
        allocator = OrderAllocator(ABC)
        self.assertEqual(allocator.allocate(24, all_or_nothing=True), ([], 24))
        self.assertEqual(allocator.remaining_batches(), ABC)
        self.assertEqual(allocator.total_available(), 23)
        self.assertEqual(allocator.allocate(23, all_or_nothing=True), (ABC, 0))

    def test_empty_stock_and_zero_order(self):
        allocator = OrderAllocator()
        self.assertEqual(allocator.allocate(0), ([], 0))
        self.assertEqual(allocator.allocate(4), ([], 4))
        allocator.receive("A", 0)
        self.assertEqual(allocator.remaining_batches(), [])

    def test_failed_calls_change_nothing(self):
        allocator = OrderAllocator([("A", 2)])
        with self.assertRaises(ValueError):
            allocator.receive("B", -1)
        with self.assertRaises(ValueError):
            allocator.receive("A", 5)
        with self.assertRaises(ValueError):
            allocator.allocate(-1)
        self.assertEqual(allocator.remaining_batches(), [("A", 2)])
        self.assertEqual(allocator.total_available(), 2)
        allocator.receive("B", 1)  # The rejected call did not reserve this id.
        self.assertEqual(allocator.total_available(), 3)

    def test_used_up_id_stays_taken(self):
        allocator = OrderAllocator([("A", 2), ("Z", 0)])
        allocator.allocate(2)
        for reference_id in ("A", "Z"):
            with self.assertRaises(ValueError):
                allocator.receive(reference_id, 1)

    def test_returned_list_is_a_copy(self):
        allocator = OrderAllocator([("A", 2)])
        allocator.remaining_batches().clear()
        self.assertEqual(allocator.remaining_batches(), [("A", 2)])

    def test_random_sequences_against_brute_force(self):
        rng = random.Random(3700)
        for _ in range(300):
            allocator = OrderAllocator()
            model = []
            for step in range(25):
                if rng.random() < 0.5:
                    batch = (f"r{step}", rng.randint(0, 6))
                    allocator.receive(*batch)
                    model.append(batch)
                else:
                    quantity = rng.randint(0, 9)
                    strict = rng.random() < 0.3
                    expected, left = brute_force(quantity, model)
                    if strict and expected[1]:
                        expected = ([], quantity)
                    else:
                        model = left
                    self.assertEqual(allocator.allocate(quantity, strict), expected)
                left_now = [(ref, qty) for ref, qty in model if qty]
                self.assertEqual(allocator.remaining_batches(), left_now)
                self.assertEqual(
                    allocator.total_available(), sum(qty for _, qty in left_now)
                )

    def test_many_small_orders(self):
        allocator = OrderAllocator((f"r{i}", 2) for i in range(100_000))
        for _ in range(200_000):
            self.assertEqual(allocator.allocate(1)[1], 0)
        self.assertEqual(allocator.total_available(), 0)


if __name__ == "__main__":
    unittest.main()
