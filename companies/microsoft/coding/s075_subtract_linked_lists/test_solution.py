import random
import unittest

from solution import (
    ListNode,
    add_lists,
    subtract_lists,
    subtract_lists_low_memory,
    subtract_lists_signed,
    subtract_strings,
)


def make(digits):
    """Build a list from a string of digits or a sequence of node values."""
    head = None
    for d in reversed(digits):
        head = ListNode(int(d) if isinstance(d, str) else d, head)
    return head


def text(head):
    out = []
    while head is not None:
        out.append(str(head.val))
        head = head.next
    return "".join(out)


def nodes(head):
    out = []
    while head is not None:
        out.append(head)
        head = head.next
    return out


SUBTRACTORS = (subtract_lists, subtract_lists_low_memory)

CASES = [
    ("1000", "1", "999"),  # source example
    ("7243", "564", "6679"),
    ("987", "123", "864"),
    ("5", "5", "0"),
    ("0", "0", "0"),
    ("1234", "1229", "5"),
    ("1000", "999", "1"),
    ("7", "0", "7"),
    ("10", "1", "9"),
    ("10", "9", "1"),
    ("100", "10", "90"),
    ("2000", "1", "1999"),
    ("1100", "101", "999"),
    ("10101", "9192", "909"),
    ("500", "500", "0"),
]


class TestSubtract(unittest.TestCase):
    def test_examples_and_edges(self):
        for a, b, want in CASES:
            for f in SUBTRACTORS:
                with self.subTest(f=f.__name__, a=a, b=b):
                    self.assertEqual(text(f(make(a), make(b))), want)
            self.assertEqual(subtract_strings(a, b), want)

    def test_exhaustive_small(self):
        for a in range(130):
            for b in range(a + 1):
                want = str(a - b)
                for f in SUBTRACTORS:
                    self.assertEqual(text(f(make(str(a)), make(str(b)))), want)

    def test_random_against_big_integers(self):
        rng = random.Random(75)
        for _ in range(4000):
            # A small alphabet creates many zeros and long borrow runs.
            alphabet = rng.choice(["01", "09", "019", "0123456789"])
            x, y = (
                int("".join(rng.choice(alphabet) for _ in range(rng.randint(1, 12))))
                for _ in range(2)
            )
            a, b = max(x, y), min(x, y)
            for f in SUBTRACTORS:
                self.assertEqual(text(f(make(str(a)), make(str(b)))), str(a - b))
            self.assertEqual(subtract_strings(str(a), str(b)), str(a - b))
            self.assertEqual(text(add_lists(make(str(x)), make(str(y)))), str(x + y))
            negative, head = subtract_lists_signed(make(str(x)), make(str(y)))
            self.assertIs(negative, x < y)
            self.assertEqual(text(head), str(abs(x - y)))

    def test_around_round_numbers(self):
        # These answers lose digits at the front and borrow across zeros.
        for power in (10**4, 10**7, 2 * 10**5):
            for a in range(power - 3, power + 4):
                for b in [*range(12), *range(a - 12, a + 1), power // 10, power // 10 + 1]:
                    for f in SUBTRACTORS:
                        self.assertEqual(text(f(make(str(a)), make(str(b)))), str(a - b))

    def test_very_uneven_leading_zeros(self):
        zeros = "0" * 10**5
        for f in SUBTRACTORS:
            self.assertEqual(text(f(make("10"), make(zeros + "1"))), "9")
            self.assertEqual(text(f(make(zeros + "10"), make("10"))), "0")
            with self.assertRaises(ValueError):
                f(make(zeros + "1"), make("2"))

    def test_leading_zeros_in_inputs(self):
        for f in SUBTRACTORS:
            self.assertEqual(text(f(make("0012"), make("3"))), "9")
            self.assertEqual(text(f(make("12"), make("00003"))), "9")
            self.assertEqual(text(f(make("000"), make("0"))), "0")
        self.assertEqual(subtract_strings("12", "00003"), "9")
        self.assertEqual(text(add_lists(make("00"), make("007"))), "7")
        negative, head = subtract_lists_signed(make("5"), make("0004"))
        self.assertEqual((negative, text(head)), (False, "1"))

    def test_first_number_smaller(self):
        for a, b in [("0", "1"), ("1", "2"), ("99", "100"), ("120", "121"), ("5", "0010")]:
            for f in SUBTRACTORS:
                with self.assertRaises(ValueError):
                    f(make(a), make(b))
            with self.assertRaises(ValueError):
                subtract_strings(a, b)

    def test_maximum_length(self):
        n = 10**5
        big = "1" + "0" * (n - 1)
        for f in SUBTRACTORS:
            self.assertEqual(text(f(make(big), make("1"))), "9" * (n - 1))
            self.assertEqual(text(f(make(big), make(big))), "0")
            # Each 10 minus 01 pair needs its own borrow and leaves 09.
            got = text(f(make("10" * (n // 2)), make("01" * (n // 2))))
            self.assertEqual(got, ("09" * (n // 2))[1:])
        self.assertEqual(subtract_strings(big, "1"), "9" * (n - 1))
        self.assertEqual(text(add_lists(make("9" * n), make("1"))), "1" + "0" * n)
        negative, head = subtract_lists_signed(make("1"), make(big))
        self.assertTrue(negative)
        self.assertEqual(text(head), "9" * (n - 1))


class TestInputs(unittest.TestCase):
    LIST_FUNCTIONS = SUBTRACTORS + (add_lists, subtract_lists_signed)

    def test_inputs_unchanged_and_result_is_new(self):
        for f in self.LIST_FUNCTIONS:
            a, b = make("1000"), make("1")
            before_a, before_b = nodes(a), nodes(b)
            result = f(a, b)
            head = result[1] if isinstance(result, tuple) else result
            self.assertEqual(nodes(a), before_a)
            self.assertEqual(nodes(b), before_b)
            self.assertEqual((text(a), text(b)), ("1000", "1"))
            old = {id(n) for n in before_a + before_b}
            self.assertFalse(old & {id(n) for n in nodes(head)})

    def test_same_list_and_shared_tail(self):
        for f in SUBTRACTORS:
            a = make("4070")
            self.assertEqual(text(f(a, a)), "0")
            self.assertEqual(text(f(a, a.next)), "4000")

    def test_empty(self):
        for f in self.LIST_FUNCTIONS:
            for a, b in [(None, make("1")), (make("1"), None), (None, None)]:
                with self.assertRaises(ValueError):
                    f(a, b)
        for a, b in [("", "1"), ("1", ""), ("", "")]:
            with self.assertRaises(ValueError):
                subtract_strings(a, b)

    def test_bad_digits(self):
        for f in self.LIST_FUNCTIONS:
            for bad in (-1, 10, True, "3", 2.0, None):
                with self.assertRaises(ValueError):
                    f(make([9, 9]), ListNode(0, ListNode(bad)))
                with self.assertRaises(ValueError):
                    f(ListNode(9, ListNode(bad)), make([1]))
        for bad in ("-1", "+1", " 1", "1.0", "\u0663", "\u00b2", "1\n"):
            with self.assertRaises(ValueError):
                subtract_strings("99", bad)
            with self.assertRaises(ValueError):
                subtract_strings(bad, "0")


class TestVariants(unittest.TestCase):
    def test_add(self):
        for a, b, want in [("7243", "564", "7807"), ("0", "0", "0"), ("5", "5", "10"),
                           ("999", "1", "1000"), ("1", "999", "1000")]:
            self.assertEqual(text(add_lists(make(a), make(b))), want)

    def test_signed(self):
        for a, b, want in [("1", "1000", (True, "999")), ("1000", "1", (False, "999")),
                           ("42", "42", (False, "0")), ("0", "0", (False, "0")),
                           ("0", "7", (True, "7")), ("12", "13", (True, "1"))]:
            negative, head = subtract_lists_signed(make(a), make(b))
            self.assertEqual((negative, text(head)), want)


if __name__ == "__main__":
    unittest.main()
