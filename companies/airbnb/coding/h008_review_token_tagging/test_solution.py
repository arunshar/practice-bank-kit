import random
import time
import unittest

from solution import tag_review, tag_review_many_tokens, tag_review_whole_words

BASE = (tag_review, tag_review_many_tokens)
ALL = BASE + (tag_review_whole_words,)


def brute_force(review, tokens, whole_words=False):
    """Try every slice at every start. Only used with ASCII text."""

    def cuts_word(i):
        if not whole_words or i == 0 or i == len(review):
            return False
        a, b = review[i - 1], review[i]
        return (a.isalnum() or a == "_") and (b.isalnum() or b == "_")

    table = {" ".join(t.lower().split()): label for t, label in tokens.items()}
    out = []
    i = 0
    while i < len(review):
        hit = None
        if not review[i].isspace() and not cuts_word(i):
            for j in range(len(review), i, -1):
                piece = review[i:j]
                if piece[-1].isspace() or cuts_word(j):
                    continue
                key = " ".join(piece.lower().split())
                if key in table:
                    hit = (j, "[" + table[key] + "]{" + piece + "}")
                    break
        if hit is None:
            out.append(review[i])
            i += 1
        else:
            i = hit[0]
            out.append(hit[1])
    return "".join(out)


class Shared(unittest.TestCase):
    def check(self, review, tokens, expected, functions=ALL):
        for fn in functions:
            with self.subTest(fn=fn.__name__):
                self.assertEqual(fn(review, tokens), expected)


class ExampleTests(Shared):
    def test_source_example(self):
        self.check(
            "I booked a house on Airbnb for my trip to San Francisco. "
            "It was a lovely experience.",
            {"Airbnb": "business", "san francisco": "city"},
            "I booked a house on [business]{Airbnb} for my trip to "
            "[city]{San Francisco}. It was a lovely experience.",
        )

    def test_longest_at_same_start(self):
        tokens = {"Airbnb": "business", "Airbnb Inc": "company"}
        expected = "[company]{AIRBNB inc} runs [business]{airbnb}."
        self.check("AIRBNB inc runs airbnb.", tokens, expected)
        reordered = {"Airbnb Inc": "company", "Airbnb": "business"}
        self.check("AIRBNB inc runs airbnb.", reordered, expected)

    def test_overlap_goes_to_the_earlier_start(self):
        self.check(
            "San Francisco Bay Area",
            {"san francisco bay": "water", "bay area": "region"},
            "[water]{San Francisco Bay} Area",
        )

    def test_earlier_start_beats_longer_token(self):
        self.check(
            "old town square market",
            {"old town": "a", "town square market": "b"},
            "[a]{old town} square market",
        )

    def test_whitespace_run_is_kept(self):
        self.check(
            "Loved San \n Francisco!",
            {"san francisco": "city"},
            "Loved [city]{San \n Francisco}!",
        )

    def test_inside_a_word(self):
        self.check("Scathing cat", {"cat": "pet"}, "S[pet]{cat}hing [pet]{cat}", BASE)
        self.check(
            "Scathing cat", {"cat": "pet"}, "Scathing [pet]{cat}",
            (tag_review_whole_words,),
        )


class EdgeTests(Shared):
    def test_empty_inputs(self):
        self.check("", {"a": "x"}, "")
        self.check("", {}, "")
        self.check("Nice  stay ", {}, "Nice  stay ")
        self.check(" \t\n", {"a": "x"}, " \t\n")

    def test_whole_review_start_and_end(self):
        self.check("Pool", {"pool": "x"}, "[x]{Pool}")
        self.check("pool and spa", {"pool": "x", "spa": "y"},
                   "[x]{pool} and [y]{spa}")

    def test_partial_token_at_the_end(self):
        self.check("in San Fran", {"san francisco": "city"}, "in San Fran")
        self.check("in San ", {"san francisco": "city"}, "in San ")

    def test_failed_long_token_falls_back_to_short_one(self):
        self.check(
            "new york citadel",
            {"new york": "a", "new york city": "b"},
            "[a]{new york} citadel",
        )

    def test_short_token_found_after_failed_long_token(self):
        self.check(
            "hot tub time", {"hot tub party": "a", "tub": "b"},
            "hot [b]{tub} time",
        )

    def test_repeats_and_touching_matches(self):
        self.check("aaa", {"aa": "x"}, "[x]{aa}a", BASE)
        self.check("aaaa", {"aa": "x"}, "[x]{aa}[x]{aa}", BASE)
        self.check("wifi,WIFI", {"wifi": "x"}, "[x]{wifi},[x]{WIFI}")

    def test_punctuation(self):
        self.check("(Airbnb)'s", {"airbnb": "b"}, "([b]{Airbnb})'s")
        self.check("St. Paul, MN", {"st. paul, mn": "city"}, "[city]{St. Paul, MN}")
        self.check("San-Francisco", {"san francisco": "city"}, "San-Francisco")
        self.check("SanFrancisco", {"san francisco": "city"}, "SanFrancisco")
        self.check("I like C++, yes", {"c++": "lang"}, "I like [lang]{C++}, yes")

    def test_token_spacing_is_cleaned(self):
        self.check("San Francisco", {"  san \t francisco ": "city"},
                   "[city]{San Francisco}")
        self.check("a san b", {" san ": "x"}, "a [x]{san} b")

    def test_labels_and_outputs_are_not_rescanned(self):
        self.check("cat dog", {"cat": "dog", "dog": "cat"},
                   "[dog]{cat} [cat]{dog}")

    def test_brackets_are_plain_text(self):
        self.check("[x]{y} cat", {"cat": "a]{b"}, "[x]{y} [a]{b]{cat}")

    def test_characters_that_change_length_when_folded(self):
        self.check("\u0130\u0130 Spa \u00df pool", {"spa": "x", "POOL": "y"},
                   "\u0130\u0130 [x]{Spa} \u00df [y]{pool}")
        self.check("\u00c9T\u00c9 \u00e9t\u00e9", {"\u00e9t\u00e9": "s"},
                   "[s]{\u00c9T\u00c9} [s]{\u00e9t\u00e9}")
        self.check("in \u0130zmir, not izmir", {"\u0130ZMIR": "city"},
                   "in [city]{\u0130zmir}, not izmir")
        # The last sigma of a Greek word has its own lowercase form.
        self.check("\u039f\u03a3", {"\u03bf\u03c2": "g"}, "[g]{\u039f\u03a3}")

    def test_unicode_whitespace_and_digits(self):
        self.check("San\u00a0\u2003Francisco", {"san francisco": "city"},
                   "[city]{San\u00a0\u2003Francisco}")
        # The Arabic-Indic digit one is a different character from "1".
        self.check("suite \u0661 suite 1", {"suite 1": "room"},
                   "suite \u0661 [room]{suite 1}")
        self.check("STRA\u1e9eE", {"stra\u00dfe": "s"}, "[s]{STRA\u1e9eE}")

    def test_nested_tokens_that_share_ends(self):
        # The long token fails at its last letter, and an inner one still wins.
        self.check("abcdx", {"abcde": "a", "bcd": "b", "cd": "c", "d": "d"},
                   "a[b]{bcd}x", BASE)
        self.check("aabaab", {"aabaaa": "x", "abaab": "y", "b": "z"},
                   "a[y]{abaab}", BASE)

    def test_input_map_is_not_changed(self):
        tokens = {" San  Francisco": "city"}
        for fn in ALL:
            fn("san francisco", tokens)
        self.assertEqual(tokens, {" San  Francisco": "city"})


class WholeWordTests(Shared):
    def check_words(self, review, tokens, expected):
        self.check(review, tokens, expected, (tag_review_whole_words,))

    def test_word_edges(self):
        self.check_words("spa spas aspa spa_1 spa2 spa's spa",
                         {"spa": "x"},
                         "[x]{spa} spas aspa spa_1 spa2 [x]{spa}'s [x]{spa}")

    def test_shorter_token_when_longer_one_cuts_a_word(self):
        self.check_words(
            "San Francisco Bayview",
            {"san francisco": "city", "san francisco bay": "water"},
            "[city]{San Francisco} Bayview",
        )

    def test_token_that_ends_in_punctuation(self):
        self.check_words("C++11", {"c++": "lang"}, "[lang]{C++}11")
        self.check_words("I like C++, yes", {"c++": "lang"}, "I like [lang]{C++}, yes")


class ValidationTests(unittest.TestCase):
    def test_bad_maps(self):
        bad = [
            {"": "x"},
            {" \t": "x"},
            {"spa": ""},
            {"Spa": "x", "spa": "y"},
            {"hot tub": "x", "hot  tub": "y"},
            {3: "x"},
            {"spa": None},
        ]
        for fn in ALL:
            for tokens in bad:
                with self.subTest(fn=fn.__name__, tokens=tokens):
                    with self.assertRaises(ValueError):
                        fn("a spa", tokens)

    def test_same_token_twice_with_one_label(self):
        for fn in ALL:
            self.assertEqual(fn("SPA", {"Spa": "x", "spa": "x"}), "[x]{SPA}")


class RandomTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(8)
        for _ in range(4000):
            letters = rng.choice(["ab ", "abA B", "ab. \n", "a b_c"])
            review = "".join(rng.choice(letters) for _ in range(rng.randint(0, 18)))
            tokens = {}
            for _ in range(rng.randint(0, 6)):
                token = "".join(rng.choice(letters) for _ in range(rng.randint(1, 5)))
                key = " ".join(token.lower().split())
                if key:
                    # The label depends only on the key, so labels never clash.
                    tokens[token] = "L" + key.replace(" ", "_")
            with self.subTest(review=review, tokens=tokens):
                expected = brute_force(review, tokens)
                self.assertEqual(tag_review(review, tokens), expected)
                self.assertEqual(tag_review_many_tokens(review, tokens), expected)
                self.assertEqual(
                    tag_review_whole_words(review, tokens),
                    brute_force(review, tokens, whole_words=True),
                )


class ScaleTests(unittest.TestCase):
    def test_tens_of_thousands_of_tokens(self):
        rng = random.Random(80)
        tokens = {}
        while len(tokens) < 20000:
            word = "".join(rng.choice("abcdefgh") for _ in range(rng.randint(4, 9)))
            tokens[word] = "t" + word
        words = rng.sample(sorted(tokens), 3000)
        review = " - ".join(words).upper()
        self.assertEqual(tag_review_many_tokens(review, tokens),
                         tag_review(review, tokens))

    def test_long_tokens_that_almost_match(self):
        # Checking every start separately needs about 450 million steps here.
        review = "a" * 150000
        tokens = {"a" * 3000 + "b": "x", "b" + "a" * 3000: "y"}
        start = time.perf_counter()
        self.assertEqual(tag_review_many_tokens(review, tokens), review)
        self.assertLess(time.perf_counter() - start, 5.0)

    def test_very_long_token(self):
        text = "Ab" * 5000
        for fn in ALL:
            self.assertEqual(fn(text, {text.lower(): "x"}), "[x]{" + text + "}")


if __name__ == "__main__":
    unittest.main()
