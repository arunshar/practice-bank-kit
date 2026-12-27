import random
import unittest

from solution import TitleLibrary

TITLES = ["the great gatsby", "war and peace", "now here", "nowhere"]


def brute_same(a, b):
    """Walk two strings together and skip plain spaces."""
    i = j = 0
    while True:
        while i < len(a) and a[i] == " ":
            i += 1
        while j < len(b) and b[j] == " ":
            j += 1
        if i == len(a) or j == len(b):
            return i == len(a) and j == len(b)
        if a[i] != b[j]:
            return False
        i += 1
        j += 1


def brute_find(titles, query):
    found = []
    for title in titles:
        if title not in found and brute_same(title, query):
            found.append(title)
    return found


def brute_split(titles, query):
    """Try every set of cuts and apply the tie rule directly."""
    words = {w for t in titles for w in t.split(" ") if w}
    s = "".join(c for c in query if c != " ")
    if not s:
        return None
    cuts = []
    for mask in range(1 << (len(s) - 1)):
        parts, last = [], 0
        for i in range(1, len(s)):
            if mask >> (i - 1) & 1:
                parts.append(s[last:i])
                last = i
        parts.append(s[last:])
        if all(p in words for p in parts):
            cuts.append(parts)
    return min(cuts, key=lambda p: (len(p), [-len(w) for w in p]), default=None)


class ExampleTests(unittest.TestCase):
    def setUp(self):
        self.lib = TitleLibrary(TITLES)

    def check(self, query, expected):
        self.assertEqual(self.lib.find_titles(query), expected)
        self.assertEqual(self.lib.find_titles_from_intact_entries(query), expected)
        self.assertIs(self.lib.has_title(query), bool(expected))

    def test_exact(self):
        self.check("war and peace", ["war and peace"])

    def test_missing_space(self):
        self.check("thegreat gatsby", ["the great gatsby"])

    def test_extra_spaces(self):
        self.check("  war  and pe ace ", ["war and peace"])

    def test_two_titles_share_letters(self):
        self.check("no where", ["now here", "nowhere"])

    def test_words_from_two_titles(self):
        self.check("the great peace", [])
        self.assertTrue(self.lib.is_made_of_library_words("the great peace"))
        self.assertEqual(
            self.lib.split_into_library_words("thegreatpeace"),
            ["the", "great", "peace"],
        )

    def test_part_of_a_title(self):
        self.check("the great", [])
        self.check("war and peaces", [])
        self.assertFalse(self.lib.is_made_of_library_words("war and peaces"))
        self.assertIsNone(self.lib.split_into_library_words("war and peaces"))


class EdgeTests(unittest.TestCase):
    def test_blank_query(self):
        for lib in (TitleLibrary(), TitleLibrary(TITLES)):
            for query in ("", "   "):
                self.assertFalse(lib.has_title(query))
                self.assertEqual(lib.find_titles(query), [])
                self.assertEqual(lib.find_titles_from_intact_entries(query), [])
                self.assertFalse(lib.is_made_of_library_words(query))
                self.assertIsNone(lib.split_into_library_words(query))

    def test_empty_library(self):
        lib = TitleLibrary([])
        self.assertFalse(lib.has_title("a"))
        self.assertEqual(lib.find_titles_from_intact_entries("a"), [])
        self.assertFalse(lib.is_made_of_library_words("a"))
        self.assertIsNone(lib.split_into_library_words("a"))

    def test_invalid_titles(self):
        for bad in ("", "   ", None, 7):
            with self.assertRaises(ValueError):
                TitleLibrary(["ok", bad])
            with self.assertRaises(ValueError):
                TitleLibrary().add_title(bad)
        with self.assertRaises(ValueError):
            TitleLibrary("war and peace")

    def test_messy_library_title_is_returned_unchanged(self):
        lib = TitleLibrary([" war  andpeace "])
        self.assertEqual(lib.find_titles("war and peace"), [" war  andpeace "])
        self.assertEqual(
            lib.find_titles_from_intact_entries("war and peace"), [" war  andpeace "]
        )
        self.assertEqual(
            lib.split_into_library_words("war and peace"), ["war", "andpeace"]
        )

    def test_duplicates_and_later_additions(self):
        lib = TitleLibrary(["a b", "a b"])
        self.assertFalse(lib.has_title("a bcd"))
        lib.add_title("a bcd")
        lib.add_title("ab")
        lib.add_title("a b")
        self.assertEqual(lib.find_titles("ab"), ["a b", "ab"])
        self.assertEqual(lib.find_titles_from_intact_entries("ab"), ["a b", "ab"])
        self.assertTrue(lib.has_title("abcd"))
        self.assertTrue(lib.is_made_of_library_words("bcd a"))

    def test_insertion_order_when_first_words_differ(self):
        lib = TitleLibrary(["abc", "a bc", "ab c"])
        want = ["abc", "a bc", "ab c"]
        self.assertEqual(lib.find_titles("abc"), want)
        self.assertEqual(lib.find_titles_from_intact_entries("abc"), want)

    def test_returned_list_is_a_copy(self):
        lib = TitleLibrary(["a b"])
        lib.find_titles("ab").clear()
        self.assertEqual(lib.find_titles("ab"), ["a b"])

    def test_case_tabs_and_punctuation_are_significant(self):
        lib = TitleLibrary(["War and Peace", "a\tb", "Émile: 2"])
        self.assertFalse(lib.has_title("war and peace"))
        self.assertFalse(lib.has_title("ab"))
        self.assertTrue(lib.has_title("a \t b"))
        self.assertTrue(lib.has_title("Émile:2"))
        self.assertFalse(lib.has_title("Émile 2"))
        self.assertEqual(lib.split_into_library_words("a\tb2"), ["a\tb", "2"])

    def test_greedy_longest_word_fails(self):
        lib = TitleLibrary(["cat cats", "sand and dog"])
        self.assertEqual(
            lib.split_into_library_words("catsandog"), None
        )
        self.assertEqual(
            lib.split_into_library_words("catsanddog"), ["cats", "and", "dog"]
        )
        lib = TitleLibrary(["ab abc", "cd"])
        self.assertEqual(lib.split_into_library_words("abcd"), ["ab", "cd"])
        self.assertTrue(lib.is_made_of_library_words("abcd"))

    def test_long_queries_with_many_cuts(self):
        lib = TitleLibrary(["a aa aaa"])
        self.assertFalse(lib.is_made_of_library_words("a" * 20000 + "b"))
        self.assertIsNone(lib.split_into_library_words("a" * 20000 + "b"))
        self.assertEqual(
            lib.split_into_library_words("a" * 6002), ["aaa"] * 2000 + ["aa"]
        )


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(81)
        hits = words_only = 0
        for _ in range(3000):
            titles = []
            while len(titles) < rng.randint(1, 5):
                t = "".join(rng.choice("aab  ") for _ in range(rng.randint(1, 7)))
                if t.strip(" "):
                    titles.append(t)
            lib = TitleLibrary(titles)
            if rng.random() < 0.5:
                query = "".join(rng.choice("aab  ") for _ in range(rng.randint(0, 10)))
            else:
                base = rng.choice(titles).replace(" ", "")
                query = "".join(c + " " * rng.choice((0, 0, 1, 2)) for c in base)
            want = brute_find(titles, query)
            split = brute_split(titles, query)
            hits += bool(want)
            words_only += split is not None and not want
            with self.subTest(titles=titles, query=query):
                self.assertEqual(lib.find_titles(query), want)
                self.assertEqual(lib.find_titles_from_intact_entries(query), want)
                self.assertEqual(lib.has_title(query), bool(want))
                self.assertEqual(lib.is_made_of_library_words(query), split is not None)
                self.assertEqual(lib.split_into_library_words(query), split)
                if want:  # The title rule implies the word rule.
                    self.assertIsNotNone(split)
        self.assertGreater(hits, 300)
        self.assertGreater(words_only, 100)


class AdversarialTests(unittest.TestCase):
    def test_other_space_characters_are_not_spacing(self):
        for char in ("\u00a0", "\u3000", "\n"):
            with self.subTest(char=char):
                lib = TitleLibrary([f"a{char}b c"])
                self.assertFalse(lib.has_title("abc"))
                self.assertEqual(lib.find_titles(f"a {char}bc"), [f"a{char}b c"])
                self.assertEqual(
                    lib.find_titles_from_intact_entries(f"a {char}bc"), [f"a{char}b c"]
                )
                self.assertEqual(lib.split_into_library_words(f"a{char}b"), [f"a{char}b"])
                self.assertFalse(lib.has_title(char))

    def test_non_ascii_digits_are_different_characters(self):
        lib = TitleLibrary(["catch 22"])
        self.assertTrue(lib.has_title("catch2 2"))
        self.assertFalse(lib.has_title("catch \u0662\u0662"))

    def test_first_word_is_the_whole_title_and_the_longest_word(self):
        lib = TitleLibrary(["x" * 200, "x " * 200])
        want = ["x" * 200, "x " * 200]
        self.assertEqual(lib.find_titles_from_intact_entries("xx " * 100), want)
        self.assertEqual(lib.split_into_library_words("x" * 201), ["x" * 200, "x"])

    def test_title_with_thousands_of_words(self):
        title = " ".join("ab"[i % 2] for i in range(5000))
        lib = TitleLibrary([title])
        self.assertEqual(lib.find_titles_from_intact_entries("ab" * 2500), [title])
        self.assertEqual(lib.find_titles_from_intact_entries("ab" * 2499 + "aa"), [])
        self.assertEqual(len(lib.split_into_library_words("ba" * 2500)), 5000)


if __name__ == "__main__":
    unittest.main()
