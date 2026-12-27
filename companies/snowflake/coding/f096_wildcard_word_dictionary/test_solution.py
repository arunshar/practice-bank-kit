import io
import random
import unittest
from collections import Counter

from solution import WildcardDictionary, main, run


def build(*words):
    store = WildcardDictionary()
    for word in words:
        store.add(word)
    return store


def brute_match(bag, pattern):
    out = []
    for word in sorted(bag):
        if len(word) == len(pattern) and all(
            p == "?" or p == c for p, c in zip(pattern, word)
        ):
            out.extend([word] * bag[word])
    return out


def brute_prefixes(bag):
    return len({w[:i] for w in +bag for i in range(1, len(w) + 1)})


class ExampleTests(unittest.TestCase):
    def test_source_example(self):
        text = "4\nadd cat\nadd car\nadd cat\nmatch ca?\n"
        self.assertEqual(run(text), "car cat cat\n")

    def test_second_example(self):
        text = (
            "8\nadd cat\nadd cat\nadd cart\ndelete cat\nmatch ca?\n"
            "match ca??\ndelete cat\nmatch ???\n"
        )
        self.assertEqual(run(text), "cat\ncart\nEMPTY\n")

    def test_second_example_prefix_count(self):
        store = build("cat", "cat", "cart")
        store.delete("cat")
        store.delete("cat")
        self.assertEqual(store.prefix_count(), 4)

    def test_main_uses_streams(self):
        sink = io.StringIO()
        main(io.StringIO("2\nadd a\nmatch ?\n\n"), sink)
        self.assertEqual(sink.getvalue(), "a\n")

    def test_program_without_match(self):
        self.assertEqual(run("1\nadd a"), "")
        self.assertEqual(run("0\n"), "")


class DictionaryTests(unittest.TestCase):
    def test_empty_dictionary(self):
        store = WildcardDictionary()
        self.assertEqual(store.match("?"), [])
        self.assertFalse(store.delete("a"))
        self.assertFalse(store.has_match("a"))
        self.assertEqual(store.count("a"), 0)
        self.assertEqual(store.prefix_count(), 0)

    def test_length_must_agree(self):
        store = build("a", "ab", "abc")
        self.assertEqual(store.match("?"), ["a"])
        self.assertEqual(store.match("a?"), ["ab"])
        self.assertEqual(store.match("???"), ["abc"])
        self.assertEqual(store.match("????"), [])
        self.assertEqual(store.match("b?"), [])

    def test_sorted_order(self):
        store = build("cb", "ab", "ba", "aa", "ca")
        self.assertEqual(store.match("??"), ["aa", "ab", "ba", "ca", "cb"])
        self.assertEqual(store.match("?a"), ["aa", "ba", "ca"])

    def test_delete_removes_one_copy(self):
        store = build("go", "go", "go")
        self.assertTrue(store.delete("go"))
        self.assertEqual(store.match("go"), ["go", "go"])
        self.assertTrue(store.delete("go"))
        self.assertTrue(store.delete("go"))
        self.assertFalse(store.delete("go"))
        self.assertEqual(store.match("??"), [])
        self.assertEqual(store.prefix_count(), 0)
        store.add("go")
        self.assertEqual(store.match("g?"), ["go"])

    def test_delete_absent_prefix_and_extension(self):
        store = build("cart")
        self.assertFalse(store.delete("car"))
        self.assertFalse(store.delete("carts"))
        self.assertFalse(store.delete("cab"))
        self.assertEqual(store.match("????"), ["cart"])
        self.assertEqual(store.prefix_count(), 4)

    def test_cleanup_keeps_shared_parts(self):
        store = build("car", "cart", "cat")
        self.assertEqual(store.prefix_count(), 5)  # c ca car cart cat
        store.delete("cart")
        self.assertEqual(store.prefix_count(), 4)
        self.assertEqual(store.match("???"), ["car", "cat"])
        store.delete("car")
        self.assertEqual(store.prefix_count(), 3)
        self.assertEqual(store.match("???"), ["cat"])

    def test_cleanup_stops_at_shorter_word(self):
        store = build("a", "abc")
        store.delete("abc")
        self.assertEqual(store.prefix_count(), 1)
        self.assertEqual(store.match("?"), ["a"])

    def test_delete_inner_word_keeps_longer_word(self):
        store = build("ab", "abc")
        self.assertTrue(store.delete("ab"))
        self.assertEqual(store.match("??"), [])
        self.assertEqual(store.match("???"), ["abc"])
        self.assertEqual(store.prefix_count(), 3)

    def test_variants(self):
        store = build("cat", "car", "cat", "dog")
        self.assertEqual(store.match("ca?", limit=0), [])
        self.assertEqual(store.match("ca?", limit=2), ["car", "cat"])
        self.assertEqual(store.match("ca?", limit=9), ["car", "cat", "cat"])
        self.assertEqual(store.match_counts("ca?"), [("car", 1), ("cat", 2)])
        self.assertEqual(store.count("???"), 4)
        self.assertTrue(store.has_match("?o?"))
        self.assertFalse(store.has_match("?o"))

    def test_word_longer_than_recursion_limit(self):
        word = "ab" * 3000
        store = build(word)
        self.assertEqual(store.match("?" * len(word)), [word])
        self.assertEqual(store.prefix_count(), len(word))
        self.assertTrue(store.delete(word))
        self.assertEqual(store.prefix_count(), 0)


class BadInputTests(unittest.TestCase):
    def test_bad_words(self):
        store = build("ab")
        for bad in ("", " ", "a b", "a?", " ab", None, 3):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    store.add(bad)
                with self.assertRaises(ValueError):
                    store.delete(bad)
        self.assertEqual(store.match("??"), ["ab"])

    def test_bad_patterns(self):
        store = build("ab")
        for bad in ("", " ", "a ?", None):
            for method in (store.match, store.match_counts,
                           store.count, store.has_match):
                with self.subTest(bad=bad, method=method.__name__):
                    with self.assertRaises(ValueError):
                        method(bad)

    def test_bad_limits(self):
        for bad in (-1, 1.5, True, "2"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                build("ab").match("ab", limit=bad)

    def test_bad_programs(self):
        for text in (
            "", "x\nadd a", "-1\n", "\u0661\nadd a", "2\nadd a",
            "0\nadd a", "1\nadd", "1\nadd a b", "1\nfind a",
        ):
            with self.subTest(text=text), self.assertRaises(ValueError):
                run(text)


class AdversarialTests(unittest.TestCase):
    def test_non_ascii_words_sort_by_code_point(self):
        store = build("\u00e9", "z", "Z", "0")
        self.assertEqual(store.match("?"), ["0", "Z", "z", "\u00e9"])

    def test_superscript_count_and_blank_line_inside(self):
        for text in ("\u00b9\nadd a", "2\nadd a\n\nmatch a"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                run(text)

    def test_delete_one_branch_then_readd(self):
        store = build("abcd", "abef", "abef")
        store.delete("abcd")
        self.assertEqual(store.match("ab??"), ["abef", "abef"])
        self.assertEqual(store.prefix_count(), 4)
        store.add("abcd")
        self.assertEqual(store.match("????", limit=1), ["abcd"])


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(96)
        for _ in range(300):
            store, bag = WildcardDictionary(), Counter()
            for _ in range(80):
                word = "".join(
                    rng.choice("abc") for _ in range(rng.randint(1, 4))
                )
                action = rng.random()
                if action < 0.4:
                    store.add(word)
                    bag[word] += 1
                elif action < 0.7:
                    if bag[word] == 0 and +bag and rng.random() < 0.7:
                        word = rng.choice(sorted(+bag))
                    self.assertEqual(store.delete(word), bag[word] > 0)
                    if bag[word]:
                        bag[word] -= 1
                else:
                    pattern = "".join(
                        "?" if rng.random() < 0.5 else c for c in word
                    )
                    expected = brute_match(bag, pattern)
                    limit = rng.randint(0, 4)
                    self.assertEqual(store.match(pattern), expected)
                    self.assertEqual(
                        store.match(pattern, limit=limit), expected[:limit]
                    )
                    self.assertEqual(
                        store.match_counts(pattern),
                        list(Counter(expected).items()),
                    )
                    self.assertEqual(store.count(pattern), len(expected))
                    self.assertEqual(store.has_match(pattern), bool(expected))
                self.assertEqual(store.prefix_count(), brute_prefixes(bag))


if __name__ == "__main__":
    unittest.main()
