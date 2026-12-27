import random
import unittest

from solution import RunLengthString, find


def pack(runs):
    """Join (character, count) pairs into the encoded form."""
    return "".join(f"{char}{count}" for char, count in runs)


def brute(text, target, left, right):
    """Answer a range query on a fully decoded text."""
    found = [c for c in text[left : right + 1] if c > target]
    return max(found) if found else None


class SourceExamples(unittest.TestCase):
    def test_find(self):
        for p, char in [(0, "B"), (2, "A"), (4, "E"), (6, "C")]:
            self.assertEqual(find("B1A2E3C1", p), char)
            self.assertEqual(RunLengthString("B1A2E3C1").find(p), char)

    def test_every_position(self):
        stored = RunLengthString("B1A2E3C1")
        self.assertEqual("".join(stored.find(p) for p in range(7)), "BAAEEEC")
        self.assertEqual("".join(find("B1A2E3C1", p) for p in range(7)), "BAAEEEC")


class SortedQueries(unittest.TestCase):
    def test_bank_examples(self):
        s = RunLengthString("A2B3D1")
        self.assertEqual(s.find_by_value("A", 0, 4), "B")
        self.assertIsNone(s.find_by_value("B", 0, 4))
        self.assertEqual(s.find_by_value("C", 2, 5), "D")
        self.assertIsNone(s.find_by_value("A", 3, 1))

    def test_strictly_greater_and_both_ends_included(self):
        s = RunLengthString("A2B3D1")
        self.assertIsNone(s.find_by_value("D", 0, 5))
        self.assertEqual(s.find_by_value("A", 2, 2), "B")
        self.assertIsNone(s.find_by_value("A", 1, 1))
        self.assertEqual(s.find_by_value("0", 0, 0), "A")

    def test_unsorted_text_is_refused(self):
        with self.assertRaises(ValueError):
            RunLengthString("B1A2E3C1").find_by_value("A", 0, 1)

    def test_empty_run_does_not_break_the_order(self):
        s = RunLengthString("Z0A1C0B2")
        self.assertEqual(s.find_by_value("A", 0, 2), "B")


class AnyOrderQueries(unittest.TestCase):
    def test_bank_examples(self):
        s = RunLengthString("B1A2E3C1")
        self.assertEqual(s.find_by_value_any_order("A", 0, 2), "B")
        self.assertIsNone(s.find_by_value_any_order("C", 6, 6))
        self.assertEqual(s.find_by_value_any_order("C", 0, 6), "E")
        self.assertIsNone(s.find_by_value_any_order("E", 0, 6))
        self.assertIsNone(s.find_by_value_any_order("A", 4, 3))

    def test_single_run(self):
        s = RunLengthString("Q5")
        self.assertEqual(s.find_by_value_any_order("A", 0, 4), "Q")
        self.assertIsNone(s.find_by_value_any_order("Q", 0, 4))


class Format(unittest.TestCase):
    def test_long_and_padded_counts(self):
        self.assertEqual(find("A12b03", 11), "A")
        self.assertEqual(find("A12b03", 12), "b")
        self.assertEqual(find("A12b03", 14), "b")
        with self.assertRaises(ValueError):
            find("A12b03", 15)

    def test_huge_counts(self):
        big = 10**12
        encoded = pack([("a", big), ("b", big)])
        self.assertEqual(find(encoded, big - 1), "a")
        self.assertEqual(find(encoded, big), "b")
        s = RunLengthString(encoded)
        self.assertEqual(s.find(2 * big - 1), "b")
        self.assertEqual(s.find_by_value("a", 0, big), "b")
        self.assertIsNone(s.find_by_value_any_order("a", 0, big - 1))

    def test_zero_runs_are_skipped(self):
        for p, char in [(0, "B"), (1, "D")]:
            self.assertEqual(find("A0B1C0D1E0", p), char)
            self.assertEqual(RunLengthString("A0B1C0D1E0").find(p), char)

    def test_non_ascii_digits_are_characters(self):
        self.assertEqual(find("\u00b22", 1), "\u00b2")
        with self.assertRaises(ValueError):
            find("A\u0663", 0)

    def test_bad_encodings(self):
        for bad in ["A", "1A2", "AB2", "A2B", "12", "A-1", "A1 "]:
            with self.assertRaises(ValueError, msg=bad):
                find(bad, 0)
            with self.assertRaises(ValueError, msg=bad):
                RunLengthString(bad)

    def test_bad_positions(self):
        s = RunLengthString("A2B1")
        for p in [-1, -3, 3, 100]:
            with self.assertRaises(ValueError, msg=p):
                find("A2B1", p)
            with self.assertRaises(ValueError, msg=p):
                s.find(p)
        for left, right in [(-1, 1), (0, 3), (3, 0), (1, -1)]:
            with self.assertRaises(ValueError, msg=(left, right)):
                s.find_by_value("A", left, right)
            with self.assertRaises(ValueError, msg=(left, right)):
                s.find_by_value_any_order("A", left, right)

    def test_bad_target(self):
        s = RunLengthString("A2B1")
        for target in ["", "AB"]:
            with self.assertRaises(ValueError):
                s.find_by_value(target, 0, 1)
            with self.assertRaises(ValueError):
                s.find_by_value_any_order(target, 0, 1)

    def test_empty_text(self):
        for encoded in ["", "A0"]:
            with self.assertRaises(ValueError):
                find(encoded, 0)
            with self.assertRaises(ValueError):
                RunLengthString(encoded).find(0)
            with self.assertRaises(ValueError):
                RunLengthString(encoded).find_by_value_any_order("A", 0, 0)


class Adversarial(unittest.TestCase):
    def test_many_runs_any_order(self):
        rng = random.Random(550)
        for k in (15, 16, 17, 31, 33, 100):
            runs = [(rng.choice("abcdefgh\u00e9\n "), rng.randint(1, 3)) for _ in range(k)]
            text = "".join(char * count for char, count in runs)
            s = RunLengthString(pack(runs))
            for _ in range(300):
                left, right = sorted((rng.randrange(len(text)), rng.randrange(len(text))))
                target = rng.choice("\n abcdefgh\u00e9")
                self.assertEqual(
                    s.find_by_value_any_order(target, left, right),
                    brute(text, target, left, right),
                )

    def test_long_leading_zeros(self):
        self.assertEqual(find("A" + "0" * 50 + "2B1", 1), "A")
        self.assertEqual(RunLengthString("A" + "0" * 50 + "2B1").find(2), "B")

    def test_format_error_after_the_answer_is_still_raised(self):
        with self.assertRaises(ValueError):
            find("A5B", 0)


class AgainstBruteForce(unittest.TestCase):
    def check(self, rng, runs):
        text = "".join(char * count for char, count in runs)
        encoded = pack(runs)
        s = RunLengthString(encoded)
        in_order = list(text) == sorted(text)
        for p, char in enumerate(text):
            self.assertEqual(find(encoded, p), char, (encoded, p))
            self.assertEqual(s.find(p), char, (encoded, p))
        if not text:
            return
        for _ in range(30):
            left, right = rng.randrange(len(text)), rng.randrange(len(text))
            target = rng.choice("@ABCDEFG")
            want = brute(text, target, left, right) if left <= right else None
            case = (encoded, target, left, right)
            self.assertEqual(s.find_by_value_any_order(target, left, right), want, case)
            if in_order:
                self.assertEqual(s.find_by_value(target, left, right), want, case)

    def test_random_runs(self):
        rng = random.Random(55)
        for trial in range(600):
            runs = [
                (rng.choice("ABCDEF"), rng.randint(0, 4))
                for _ in range(rng.randint(0, 9))
            ]
            if trial % 2:
                runs.sort()
            self.check(rng, runs)


if __name__ == "__main__":
    unittest.main()
