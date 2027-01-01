"""Tests for g146. Run: practicebank test g146 --target solution"""

import random
import unittest
from itertools import product

from solution import (
    HuffmanNode,
    build_huffman_tree,
    canonical_codes,
    code_table,
    decode,
    encode,
    huffman_codes,
    min_total_bits_sorted,
)

SOURCE = {"a": 5, "b": 9, "c": 12, "d": 13, "e": 16, "f": 45}


def hand_made_tree():
    """x is 0, y is 10 and z is 11."""
    pair = HuffmanNode(3, left=HuffmanNode(1, "y"), right=HuffmanNode(2, "z"))
    return HuffmanNode(7, left=HuffmanNode(4, "x"), right=pair)


def leaf_depths(root):
    """Check every inner node, and return {symbol: (depth, weight)}."""
    found = {}
    todo = [(root, 0)]
    while todo:
        node, depth = todo.pop()
        if node.left is None:
            assert node.right is None and node.symbol not in found
            found[node.symbol] = (depth, node.weight)
        else:
            assert node.symbol is None
            assert node.weight == node.left.weight + node.right.weight
            todo += [(node.left, depth + 1), (node.right, depth + 1)]
    return found


def brute_fewest_bits(counts):
    """Try every set of code lengths that the Kraft inequality allows."""
    longest = max(1, len(counts) - 1)
    return min(
        sum(c * size for c, size in zip(counts, sizes))
        for sizes in product(range(1, longest + 1), repeat=len(counts))
        if sum(2 ** (longest - size) for size in sizes) <= 2**longest
    )


def text_bits(frequencies, codes):
    return sum(count * len(codes[symbol]) for symbol, count in frequencies.items())


def is_prefix_free(codes):
    words = list(codes.values())
    return not any(
        i != j and words[j].startswith(words[i])
        for i in range(len(words))
        for j in range(len(words))
    )


def random_counts(rng, most, top=12):
    return {chr(97 + i): rng.randint(1, top) for i in range(rng.randint(1, most))}


class BuildTests(unittest.TestCase):
    def test_source_example(self):
        root = build_huffman_tree(SOURCE)
        self.assertEqual(root.weight, 100)
        found = leaf_depths(root)
        self.assertEqual({s: weight for s, (_, weight) in found.items()}, SOURCE)
        depths = {s: depth for s, (depth, _) in found.items()}
        self.assertEqual(depths, {"a": 4, "b": 4, "c": 3, "d": 3, "e": 3, "f": 1})

    def test_small_inputs(self):
        self.assertIsNone(build_huffman_tree({}))
        one = build_huffman_tree({"a": 3})
        self.assertEqual((one.weight, one.symbol, one.left, one.right), (3, "a", None, None))
        two = build_huffman_tree({"a": 3, "b": 3})
        self.assertEqual(leaf_depths(two), {"a": (1, 3), "b": (1, 3)})

    def test_equal_counts_give_equal_depths(self):
        root = build_huffman_tree({str(i): 7 for i in range(8)})
        self.assertEqual({depth for depth, _ in leaf_depths(root).values()}, {3})

    def test_bad_counts(self):
        for bad in (0, -1, 1.5, "2", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                build_huffman_tree({"a": 1, "b": bad})
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                huffman_codes({"a": bad})

    def test_random_trees_are_optimal(self):
        rng = random.Random(146)
        for _ in range(150):
            counts = random_counts(rng, 6)
            found = leaf_depths(build_huffman_tree(counts))
            self.assertEqual({s: weight for s, (_, weight) in found.items()}, counts)
            bits = sum(max(depth, 1) * weight for depth, weight in found.values())
            self.assertEqual(bits, brute_fewest_bits(list(counts.values())), counts)


class AdversarialTests(unittest.TestCase):
    def test_five_equal_counts(self):
        root = build_huffman_tree(dict.fromkeys("vwxyz", 10))
        depths = sorted(depth for depth, _ in leaf_depths(root).values())
        self.assertEqual(depths, [2, 2, 2, 3, 3])

    def test_the_empty_string_is_a_symbol(self):
        # A leaf must be told from an inner node by its children, and not by its symbol.
        counts = {"": 4, "a": 1, "b": 1}
        root = build_huffman_tree(counts)
        codes = code_table(root)
        self.assertEqual({s: len(code) for s, code in codes.items()}, {"": 1, "a": 2, "b": 2})
        text = ["a", "", "b", ""]
        self.assertEqual(decode(encode(text, codes), root), text)
        self.assertEqual(counts, {"": 4, "a": 1, "b": 1})


class CodeTableTests(unittest.TestCase):
    def test_hand_made_tree(self):
        self.assertEqual(code_table(hand_made_tree()), {"x": "0", "y": "10", "z": "11"})
        self.assertEqual(code_table(HuffmanNode(4, "x")), {"x": "0"})
        self.assertEqual(code_table(None), {})

    def test_source_example(self):
        codes = huffman_codes(SOURCE)
        self.assertEqual(text_bits(SOURCE, codes), 224)
        self.assertEqual(len(codes["f"]), 1)
        self.assertTrue(is_prefix_free(codes))

    def test_random_codes(self):
        rng = random.Random(7)
        for _ in range(150):
            counts = random_counts(rng, 6)
            codes = huffman_codes(counts)
            self.assertEqual(set(codes), set(counts))
            self.assertTrue(is_prefix_free(codes), codes)
            self.assertEqual(
                text_bits(counts, codes), brute_fewest_bits(list(counts.values()))
            )


class EncodeDecodeTests(unittest.TestCase):
    def test_hand_made_tree(self):
        codes = {"x": "0", "y": "10", "z": "11"}
        self.assertEqual(encode("xyzx", codes), "010110")
        self.assertEqual(decode("010110", hand_made_tree()), ["x", "y", "z", "x"])
        self.assertEqual(encode("", codes), "")
        self.assertEqual(decode("", hand_made_tree()), [])

    def test_one_symbol(self):
        leaf = HuffmanNode(4, "x")
        self.assertEqual(encode("xxx", {"x": "0"}), "000")
        self.assertEqual(decode("000", leaf), ["x", "x", "x"])
        with self.assertRaises(ValueError):
            decode("010", leaf)

    def test_no_tree(self):
        self.assertEqual(decode("", None), [])
        with self.assertRaises(ValueError):
            decode("0", None)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            encode("xq", {"x": "0"})
        for bits in ("1", "01", "0102", "0 0"):
            with self.subTest(bits=bits), self.assertRaises(ValueError):
                decode(bits, hand_made_tree())

    def test_symbols_can_be_words(self):
        counts = {"the": 5, "cat": 1, "sat": 2}
        words = ["the", "cat", "sat", "the"]
        bits = encode(words, huffman_codes(counts))
        self.assertEqual(decode(bits, build_huffman_tree(counts)), words)

    def test_random_round_trips(self):
        rng = random.Random(8)
        for _ in range(150):
            counts = random_counts(rng, 20, top=60)
            text = [s for s, count in counts.items() for _ in range(count)]
            rng.shuffle(text)
            root = build_huffman_tree(counts)
            self.assertEqual(decode(encode(text, code_table(root)), root), text)

    def test_very_deep_tree(self):
        counts, a, b = {}, 1, 1
        for i in range(1200):
            counts[str(i)] = a
            a, b = b, a + b
        root = build_huffman_tree(counts)
        codes = code_table(root)
        self.assertEqual(max(map(len, codes.values())), 1199)
        text = ["0", "1199", "600"]
        self.assertEqual(decode(encode(text, codes), root), text)


class CanonicalTests(unittest.TestCase):
    def test_source_lengths(self):
        lengths = {"a": 4, "b": 4, "c": 3, "d": 3, "e": 3, "f": 1}
        self.assertEqual(
            canonical_codes(lengths),
            {"f": "0", "c": "100", "d": "101", "e": "110", "a": "1110", "b": "1111"},
        )

    def test_edges(self):
        self.assertEqual(canonical_codes({}), {})
        self.assertEqual(canonical_codes({"a": 1}), {"a": "0"})
        self.assertEqual(canonical_codes({"b": 2, "a": 2}), {"a": "00", "b": "01"})

    def test_bad_lengths(self):
        for lengths in ({"a": 0}, {"a": 1, "b": 1, "c": 1}, {"a": 1, "b": 1, "c": 5}):
            with self.subTest(lengths=lengths), self.assertRaises(ValueError):
                canonical_codes(lengths)

    def test_random_lengths(self):
        rng = random.Random(9)
        for _ in range(300):
            lengths = {chr(97 + i): rng.randint(1, 4) for i in range(rng.randint(1, 8))}
            fits = sum(2.0**-size for size in lengths.values()) <= 1
            if fits:
                codes = canonical_codes(lengths)
                self.assertEqual({s: len(c) for s, c in codes.items()}, lengths)
                self.assertTrue(is_prefix_free(codes), codes)
            else:
                with self.assertRaises(ValueError):
                    canonical_codes(lengths)


class SortedCountsTests(unittest.TestCase):
    def test_small_cases(self):
        self.assertEqual(min_total_bits_sorted([5, 9, 12, 13, 16, 45]), 224)
        self.assertEqual(min_total_bits_sorted([]), 0)
        self.assertEqual(min_total_bits_sorted([4]), 4)
        self.assertEqual(min_total_bits_sorted([4, 4]), 8)

    def test_bad_input(self):
        for counts in ([2, 1], [0, 1], [-3], [1, 2.5]):
            with self.subTest(counts=counts), self.assertRaises(ValueError):
                min_total_bits_sorted(counts)

    def test_random_against_brute_force_and_tree(self):
        rng = random.Random(10)
        for _ in range(100):
            counts = sorted(rng.randint(1, 9) for _ in range(rng.randint(1, 6)))
            self.assertEqual(min_total_bits_sorted(counts), brute_fewest_bits(counts))
        for _ in range(100):
            counts = {str(i): rng.randint(1, 500) for i in range(rng.randint(1, 60))}
            self.assertEqual(
                min_total_bits_sorted(sorted(counts.values())),
                text_bits(counts, huffman_codes(counts)),
            )


if __name__ == "__main__":
    unittest.main()
