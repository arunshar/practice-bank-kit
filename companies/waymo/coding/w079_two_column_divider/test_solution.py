import random
import time
import unittest

from solution import best_divider, best_divider_sum, column_widths, wrap

FOX = "the quick brown fox jumps over the lazy dog".split()
BIRD = ["a", "bird", "sings"]


def slow_lines(words, width):
    """Build the lines as text and return them, or None if a word does not fit."""
    lines = []
    for word in words:
        if len(word) > width:
            return None
        if lines and len(lines[-1] + " " + word) <= width:
            lines[-1] += " " + word
        else:
            lines.append(word)
    return lines


def spaced_lines(words, width):
    """Count lines when every word, also the last one on a line, is followed by a space."""
    count, used = 0, width
    for word in words:
        need = len(word) + 1
        if need > width:
            return None
        if used + need <= width:
            used += need
        else:
            count, used = count + 1, need
    return count


def slow_table(left, right, total):
    """Return (position, left height, right height) for every legal position."""
    rows = []
    for w in range(total + 1):
        a, b = slow_lines(left, w), slow_lines(right, total - w)
        if a is not None and b is not None:
            rows.append((w, len(a), len(b)))
    return rows


def slow_best(left, right, total, combine):
    rows = slow_table(left, right, total)
    if not rows:
        return None
    return min((combine(a, b), w) for w, a, b in rows)[1]


def slow_sum(a, b):
    return a + b


def slow_columns(columns, total):
    """Return the smallest height of the tallest column over all splits, or None."""
    best = {0: 0}  # width used so far -> smallest possible tallest column
    for words in columns:
        following = {}
        for used, tall in best.items():
            for w in range(total - used + 1):
                lines = slow_lines(words, w)
                if lines is not None:
                    value = max(tall, len(lines))
                    if value < following.get(used + w, value + 1):
                        following[used + w] = value
        best = following
    return min(best.values()) if best else None


def random_words(rng, most, longest):
    return ["w" * rng.randint(1, longest) for _ in range(rng.randint(0, most))]


class Wrap(unittest.TestCase):
    def test_no_trailing_space(self):
        self.assertEqual(wrap(["ab", "cd"], 5), 1)
        self.assertEqual(wrap(["ab", "cd"], 4), 2)
        self.assertEqual(wrap(["ab", "cd", "ef"], 5), 2)
        self.assertEqual(wrap(["ab"], 2), 1)

    def test_empty_column(self):
        self.assertEqual(wrap([], 0), 0)
        self.assertEqual(wrap([], 7), 0)

    def test_fox(self):
        self.assertEqual([wrap(FOX, w) for w in (5, 8, 9, 12, 15, 43, 100)], [9, 7, 5, 4, 3, 1, 1])
        self.assertEqual(wrap(FOX, 42), 2)

    def test_bad_input(self):
        for words, width in ((["abc"], 2), (["a", ""], 5), (["a", 3], 5), ("abc", 5),
                             (["a"], -1), (["a"], 2.0), (["a"], True), ([], -1)):
            with self.subTest(words=words, width=width), self.assertRaises(ValueError):
                wrap(words, width)

    def test_random(self):
        rng = random.Random(7)
        for _ in range(500):
            words = random_words(rng, 9, 5)
            width = rng.randint(max(map(len, words), default=0), 20)
            self.assertEqual(wrap(words, width), len(slow_lines(words, width)))


class TallestColumn(unittest.TestCase):
    def test_fox_and_bird(self):
        self.assertEqual(best_divider(FOX, BIRD, 20), 15)

    def test_tie_takes_the_smallest_position(self):
        left, right = "aa bb cc dd ee ff".split(), "ggg hhh iii jjj".split()
        self.assertEqual(slow_table(left, right, 14)[3:6], [(5, 3, 2), (6, 3, 2), (7, 3, 2)])
        self.assertEqual(best_divider(left, right, 14), 5)

    def test_single_word_column(self):
        self.assertEqual(best_divider(["header"], "one two six ten".split(), 20), 6)
        self.assertEqual(best_divider("one two six ten".split(), ["header"], 20), 7)

    def test_equal_width_words(self):
        self.assertEqual(best_divider(["ab"] * 4, ["cd"] * 4, 10), 5)
        self.assertEqual(best_divider(["ab"] * 4, ["cd"] * 4, 9), 2)

    def test_one_column_dominates(self):
        self.assertEqual(best_divider(["a"] * 50, ["bbb"], 20), 17)
        self.assertEqual(best_divider(["bbb"], ["a"] * 50, 20), 3)

    def test_legal_range(self):
        self.assertIsNone(best_divider(["alphabet"], ["soup"], 11))
        self.assertEqual(best_divider(["alphabet"], ["soup"], 12), 8)

    def test_empty_columns(self):
        self.assertEqual(best_divider([], [], 0), 0)
        self.assertEqual(best_divider([], ["ab", "cd"], 9), 0)
        self.assertEqual(best_divider(["ab", "cd"], [], 9), 5)
        self.assertEqual(best_divider(["ab", "cd"], [], 4), 2)

    def test_bad_input(self):
        for args in ((["a", ""], ["b"], 9), (["a"], [None], 9), ("ab", ["b"], 9),
                     (["a"], ["b"], -1), (["a"], ["b"], 9.5), (["a"], ["b"], False)):
            with self.subTest(args=args):
                with self.assertRaises(ValueError):
                    best_divider(*args)
                with self.assertRaises(ValueError):
                    best_divider_sum(*args)

    def test_random(self):
        rng = random.Random(79)
        for _ in range(3000):
            left, right = random_words(rng, 7, 5), random_words(rng, 7, 5)
            total = rng.randint(0, 24)
            self.assertEqual(best_divider(left, right, total),
                             slow_best(left, right, total, max), (left, right, total))

    def test_same_height_on_both_sides_of_the_crossover(self):
        """Positions 3 to 7 all give height 2, and the two columns change places at position 6."""
        left, right = ["bb", "b", "b"], ["z", "z"]
        self.assertEqual(slow_table(left, right, 8),
                         [(2, 3, 1), (3, 2, 1), (4, 2, 1), (5, 2, 1), (6, 1, 2), (7, 1, 2)])
        self.assertEqual(best_divider(left, right, 8), 3)
        self.assertEqual(best_divider_sum(left, right, 8), 3)

    def test_longer_texts_against_every_position(self):
        """Many lines and many flat parts, checked at each legal position for both goals."""
        rng = random.Random(790)
        for _ in range(25):
            left = ["a" * rng.choice((1, 2, 3, 9)) for _ in range(rng.randint(20, 60))]
            right = ["b" * rng.choice((1, 4, 5, 12)) for _ in range(rng.randint(1, 60))]
            total = rng.randint(18, 160)
            rows = slow_table(left, right, total)
            if not rows:
                self.assertIsNone(best_divider(left, right, total))
                continue
            self.assertEqual(best_divider(left, right, total), min((max(a, b), w) for w, a, b in rows)[1])
            self.assertEqual(best_divider_sum(left, right, total), min((a + b, w) for w, a, b in rows)[1])

    def test_space_after_every_word(self):
        """If a space also follows the last word of a line, each column loses one unit of width."""
        rng = random.Random(5)
        for _ in range(400):
            left = random_words(rng, 6, 4) or ["a"]
            right = random_words(rng, 6, 4) or ["b"]
            total = rng.randint(2, 20)
            rows = []
            for w in range(1, total):
                heights = [spaced_lines(left, w), spaced_lines(right, total - w)]
                if None not in heights:
                    rows.append((max(heights), w))
            inner = best_divider(left, right, total - 2)
            self.assertEqual(None if inner is None else inner + 1, min(rows)[1] if rows else None)

    def test_large(self):
        rng = random.Random(3)
        left = ["w" * rng.randint(1, 10) for _ in range(40_000)]
        right = ["w" * rng.randint(1, 10) for _ in range(10_000)]
        total = 10**9
        start = time.perf_counter()
        at = best_divider(left, right, total)
        self.assertLess(time.perf_counter() - start, 4.0)
        # Everything fits on one line, so the answer is the full length of the left text.
        self.assertEqual(at, sum(map(len, left)) + len(left) - 1)


class SumOfHeights(unittest.TestCase):
    def test_fox_and_bird(self):
        self.assertEqual(best_divider_sum(FOX, BIRD, 20), 12)

    def test_two_separate_dips(self):
        left, right = ["a", "b", "c", "d"], ["y", "z"]
        self.assertEqual([a + b for _, a, b in slow_table(left, right, 4)], [5, 6, 4])
        self.assertEqual(best_divider_sum(left, right, 4), 3)

    def test_deeper_dip_comes_first(self):
        left, right = ["y", "z"], ["a", "b", "c", "d"]
        self.assertEqual([a + b for _, a, b in slow_table(left, right, 4)], [4, 6, 5])
        self.assertEqual(best_divider_sum(left, right, 4), 1)

    def test_edges(self):
        self.assertIsNone(best_divider_sum(["alphabet"], ["soup"], 11))
        self.assertEqual(best_divider_sum(["alphabet"], ["soup"], 12), 8)
        self.assertEqual(best_divider_sum([], [], 3), 0)
        self.assertEqual(best_divider_sum(["ab", "cd"], [], 9), 5)

    def test_random(self):
        rng = random.Random(80)
        for _ in range(3000):
            left, right = random_words(rng, 7, 5), random_words(rng, 7, 5)
            total = rng.randint(0, 24)
            self.assertEqual(best_divider_sum(left, right, total),
                             slow_best(left, right, total, slow_sum), (left, right, total))


class ManyColumns(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(column_widths([FOX, BIRD], 20), [15, 5])
        self.assertEqual(column_widths([FOX, BIRD, ["ok"]], 25), [15, 5, 2])
        self.assertEqual(column_widths([FOX, BIRD, ["ok"]], 31), [23, 6, 2])
        self.assertIsNone(column_widths([FOX, BIRD], 9))

    def test_edges(self):
        self.assertEqual(column_widths([], 0), [])
        self.assertEqual(column_widths([[], []], 0), [0, 0])
        self.assertEqual(column_widths([["ab"], []], 2), [2, 0])
        self.assertIsNone(column_widths([["ab"], []], 1))
        with self.assertRaises(ValueError):
            column_widths([["a"], ["b", ""]], 9)
        with self.assertRaises(ValueError):
            column_widths([["a"]], -1)

    def test_random_two_columns_agree(self):
        rng = random.Random(81)
        for _ in range(1500):
            left, right = random_words(rng, 7, 5), random_words(rng, 7, 5)
            total = rng.randint(0, 24)
            at, widths = best_divider(left, right, total), column_widths([left, right], total)
            self.assertEqual(at is None, widths is None)
            if widths is not None:
                self.assertEqual(widths[0], at)
                self.assertLessEqual(sum(widths), total)

    def test_random_three_columns(self):
        rng = random.Random(82)
        for _ in range(250):
            columns = [random_words(rng, 5, 4) for _ in range(3)]
            total = rng.randint(0, 16)
            widths, best = column_widths(columns, total), slow_columns(columns, total)
            if best is None:
                self.assertIsNone(widths)
                continue
            self.assertLessEqual(sum(widths), total)
            heights = [len(slow_lines(c, w)) for c, w in zip(columns, widths)]
            self.assertEqual(max(heights), best)
            for words, width in zip(columns, widths):
                narrower = slow_lines(words, width - 1) if width else None
                self.assertTrue(narrower is None or len(narrower) > best)


if __name__ == "__main__":
    unittest.main()
