import contextlib
import io
import random
import unittest

from solution import (
    MAX_ROWS,
    MAX_SEATS,
    SEAT_LETTERS,
    create_airplane,
    create_airplane_with_aisle_columns,
    format_airplane,
    free_airplane,
    print_airplane,
    reserve_and_report,
    reserve_nearest_seat,
    reserve_seat,
)


def label(row, column):
    return f"{row + 1}{'ABCDEFGHIJKLMNOPQRSTUVWXYZ'[column]}"


class SourceRules(unittest.TestCase):
    def test_example_one(self):
        plane = create_airplane(5, 8, 2, 6)
        self.assertEqual(reserve_seat(plane, "4B", 0), 0)
        self.assertEqual(reserve_seat(plane, "4B", 0), -1)
        self.assertEqual(reserve_seat(plane, "4B", 1), 0)
        self.assertTrue(plane.is_taken(1, "A"))
        self.assertEqual(reserve_seat(plane, "5H", 0), 0)
        self.assertEqual(reserve_seat(plane, "6A", 1), -1)
        self.assertEqual(reserve_seat(plane, "4I", 1), -1)
        self.assertEqual(plane.free_seats(), 37)

    def test_printed_form(self):
        plane = create_airplane(2, 4, 2, 0)
        reserve_seat(plane, "1B", 0)
        expected = "   A B | C D\n 1 . X | . .\n 2 . . | . .\n"
        self.assertEqual(format_airplane(plane), expected)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            print_airplane(plane)
        self.assertEqual(out.getvalue(), expected)

    def test_two_aisles_either_order_and_equal(self):
        header = "   A | B C | D\n"
        self.assertTrue(format_airplane(create_airplane(1, 4, 1, 3)).startswith(header))
        self.assertTrue(format_airplane(create_airplane(1, 4, 3, 1)).startswith(header))
        self.assertTrue(format_airplane(create_airplane(1, 3, 1, 1)).startswith("   A | B C\n"))
        self.assertTrue(format_airplane(create_airplane(1, 3, 0, 0)).startswith("   A B C\n"))

    def test_full_plane(self):
        plane = create_airplane(1, 2, 1, 0)
        self.assertEqual(reserve_seat(plane, "1A", 0), 0)
        self.assertEqual(reserve_seat(plane, "1A", 1), 0)
        self.assertEqual(reserve_seat(plane, "1A", 1), -1)
        self.assertEqual(reserve_seat(plane, "1B", 1), -1)
        self.assertEqual(plane.free_seats(), 0)

    def test_invalid_labels_change_nothing(self):
        plane = create_airplane(10, 3, 1, 0)
        bad = ["", "A", "1", "0A", "01A", "00A", "11A", "99A", "100A", "-1A", "+1A", " 1A",
               "1A ", "1a", "1D", "1 ", "1@", "A1", "1AB", "1.A", "1A\0", "\u0664B",
               "\u00b2B", "1\u0410", None, 4, b"1A"]
        for seat in bad:
            for can_move in (0, 1):
                with self.subTest(seat=seat, can_move=can_move):
                    self.assertEqual(reserve_seat(plane, seat, can_move), -1)
        self.assertEqual(plane.free_seats(), 30)
        self.assertEqual(reserve_seat(plane, "10C", 0), 0)

    def test_largest_plane(self):
        plane = create_airplane(MAX_ROWS, MAX_SEATS, 0, 0)
        self.assertEqual((MAX_ROWS, MAX_SEATS), (99, 26))
        self.assertEqual(SEAT_LETTERS[-1], "Z")
        self.assertEqual(reserve_seat(plane, "99Z", 0), 0)
        self.assertTrue(plane.is_taken(99, "Z"))

    def test_bad_dimensions(self):
        for args in [(0, 4, 0, 0), (100, 4, 0, 0), (-1, 4, 0, 0), (2, 0, 0, 0), (2, 27, 0, 0),
                     (2, 4, -1, 0), (2, 4, 4, 0), (2, 4, 0, 4), (True, 4, 0, 0), (2, 4.0, 0, 0)]:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    create_airplane(*args)

    def test_bad_read_call(self):
        plane = create_airplane(2, 3, 0, 0)
        for row, letter in [(0, "A"), (-1, "A"), (3, "A"), (1, "D"), (1, ""), (1, "AB")]:
            with self.subTest(row=row, letter=letter):
                with self.assertRaises(ValueError):
                    plane.is_taken(row, letter)

    def test_ownership(self):
        plane = create_airplane(2, 2, 1, 0)
        free_airplane(plane)
        with self.assertRaises(ValueError):
            free_airplane(plane)
        with self.assertRaises(ValueError):
            reserve_seat(plane, "1A", 0)
        with self.assertRaises(ValueError):
            format_airplane(plane)

    def test_no_airplane(self):
        self.assertEqual(reserve_seat(None, "1A", 1), -1)
        self.assertIsNone(reserve_and_report(None, "1A", 1))
        self.assertIsNone(reserve_nearest_seat(None, "1A", 1))
        self.assertEqual(format_airplane(None), "")
        free_airplane(None)

    def test_planes_are_independent(self):
        first, second = create_airplane(1, 2, 0, 0), create_airplane(1, 2, 0, 0)
        reserve_seat(first, "1A", 0)
        self.assertFalse(second.is_taken(1, "A"))


class Variants(unittest.TestCase):
    def test_aisle_columns(self):
        plane = create_airplane_with_aisle_columns(1, 5, 3, 0)
        self.assertEqual(format_airplane(plane), "   A B | D E\n 1 . . | . .\n")
        self.assertEqual(plane.free_seats(), 4)
        self.assertEqual(reserve_seat(plane, "1C", 1), -1)
        with self.assertRaises(ValueError):
            plane.is_taken(1, "C")
        got = [reserve_and_report(plane, "1A", 1) for _ in range(5)]
        self.assertEqual(got, ["1A", "1B", "1D", "1E", None])

    def test_aisle_column_at_the_edge_and_no_seats(self):
        plane = create_airplane_with_aisle_columns(1, 2, 2, 2)
        self.assertEqual(plane.free_seats(), 1)
        for args in [(1, 1, 1, 0), (1, 2, 1, 2), (1, 2, 3, 0)]:
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    create_airplane_with_aisle_columns(*args)

    def test_report_without_move(self):
        plane = create_airplane(2, 2, 0, 0)
        self.assertEqual(reserve_and_report(plane, "2B", 0), "2B")
        self.assertIsNone(reserve_and_report(plane, "2B", 0))
        self.assertEqual(reserve_and_report(plane, "2B", -1), "1A")  # non-zero is true

    def test_nearest_tie_rules(self):
        plane = create_airplane(3, 3, 0, 0)
        reserve_seat(plane, "2B", 0)
        got = [reserve_nearest_seat(plane, "2B", 1) for _ in range(9)]
        self.assertEqual(got, ["2A", "2C", "1B", "3B", "1A", "1C", "3A", "3C", None])

    def test_nearest_at_the_corner_does_not_wrap(self):
        plane = create_airplane(4, 4, 0, 0)
        reserve_seat(plane, "1A", 0)
        self.assertEqual(reserve_nearest_seat(plane, "1A", 1), "1B")
        self.assertIsNone(reserve_nearest_seat(plane, "1A", 0))


class Randomized(unittest.TestCase):
    """A set of free seats and a plain minimum serve as the brute force."""

    def run_trials(self, nearest):
        rng = random.Random(95 + nearest)
        for _ in range(400):
            rows, columns = rng.randint(1, 5), rng.randint(1, 6)
            aisle = rng.randint(0, columns) if columns > 1 else 0
            plane = create_airplane_with_aisle_columns(rows, columns, aisle, 0)
            free = {(r, c) for r in range(rows) for c in range(columns) if c != aisle - 1}
            for _ in range(rows * columns + 5):
                r, c = rng.randrange(rows + 1), rng.randrange(columns + 1)
                can_move = rng.randrange(2)
                expected = None
                is_seat = r < rows and c < columns and c != aisle - 1
                if is_seat and free:
                    if (r, c) in free:
                        pick = (r, c)
                    elif not can_move:
                        pick = None
                    elif nearest:
                        pick = min(free, key=lambda s: (abs(s[0] - r), abs(s[1] - c), s[0], s[1]))
                    else:
                        pick = min(free)
                    if pick is not None:
                        free.remove(pick)
                        expected = label(*pick)
                call = reserve_nearest_seat if nearest else reserve_and_report
                self.assertEqual(call(plane, label(r, c), can_move), expected)
                self.assertEqual(plane.free_seats(), len(free))

    def test_base_rule(self):
        self.run_trials(False)

    def test_nearest_rule(self):
        self.run_trials(True)


class Adversarial(unittest.TestCase):
    def test_move_skips_seats_that_were_taken_directly(self):
        plane = create_airplane(2, 3, 0, 0)
        for seat in ("1A", "1B", "1C", "2A"):
            self.assertEqual(reserve_seat(plane, seat, 0), 0)
        self.assertEqual(reserve_and_report(plane, "1A", 1), "2B")
        self.assertEqual(reserve_and_report(plane, "2C", 0), "2C")
        self.assertIsNone(reserve_and_report(plane, "1A", 1))

    def test_trailing_newline_and_fullwidth_digit(self):
        plane = create_airplane(9, 2, 0, 0)
        for seat in ("1A\n", "\uff11A", "1\uff21", "10A"):
            with self.subTest(seat=seat):
                self.assertEqual(reserve_seat(plane, seat, 1), -1)
        self.assertEqual(plane.free_seats(), 18)


if __name__ == "__main__":
    unittest.main()
