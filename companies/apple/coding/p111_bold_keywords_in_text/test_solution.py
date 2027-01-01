"""Tests for p111: bold tags around keywords."""

import html
import itertools
import random
import unittest

from solution import (
    add_bold_tags,
    add_bold_tags_html,
    add_bold_tags_ignore_case,
    add_bold_tags_many_words,
    add_bold_tags_split_touching,
    bold_ranges,
)

EXAMPLES = [
    ("aabcd", ["ab", "bc"], [(1, 4)], "a<b>abc</b>d"),
    ("aabcd", ["ab", "cb"], [(1, 3)], "a<b>ab</b>cd"),
    ("sunny beach house", ["sun", "beach"], [(0, 3), (6, 11)],
     "<b>sun</b>ny <b>beach</b> house"),
    ("cabana", ["cab", "ban"], [(0, 5)], "<b>caban</b>a"),
    ("lakeside", ["lake", "side"], [(0, 8)], "<b>lakeside</b>"),
    ("banana", ["ana"], [(1, 6)], "b<b>anana</b>"),
    ("loft", ["villa"], [], "loft"),
]

ALL_TAGGERS = [
    add_bold_tags,
    add_bold_tags_many_words,
    add_bold_tags_ignore_case,
    add_bold_tags_split_touching,
    add_bold_tags_html,
]


def brute_ranges(text, words, join_touching=True):
    """Mark characters, and mark each cut between neighbors that is covered."""
    n = len(text)
    bold = [False] * n
    linked = [False] * (n + 1)  # linked[i]: one match covers i - 1 and i.
    for word in words:
        for i in range(n - len(word) + 1):
            if text[i:i + len(word)] == word:
                for k in range(i, i + len(word)):
                    bold[k] = True
                    if k > i:
                        linked[k] = True
    ranges = []
    for i in range(n):
        if not bold[i]:
            continue
        glued = i > 0 and bold[i - 1] and (join_touching or linked[i])
        if glued:
            ranges[-1][1] = i + 1
        else:
            ranges.append([i, i + 1])
    return [tuple(r) for r in ranges]


def brute_render(text, ranges):
    for start, end in reversed(ranges):
        text = text[:start] + "<b>" + text[start:end] + "</b>" + text[end:]
    return text


def random_case(rng, alphabet):
    text = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 14)))
    words = [
        "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 5)))
        for _ in range(rng.randint(0, 5))
    ]
    return text, words


class BaseTests(unittest.TestCase):
    def test_examples(self):
        for text, words, ranges, tagged in EXAMPLES:
            with self.subTest(text=text):
                self.assertEqual(bold_ranges(text, words), ranges)
                self.assertEqual(add_bold_tags(text, words), tagged)

    def test_empty_text_and_empty_word_list(self):
        for tagger in ALL_TAGGERS:
            with self.subTest(tagger=tagger.__name__):
                self.assertEqual(tagger("", ["a"]), "")
                self.assertEqual(tagger("", []), "")
                self.assertEqual(tagger("room", []), "room")
        self.assertEqual(bold_ranges("", ["a"]), [])

    def test_bad_words_raise(self):
        for tagger in ALL_TAGGERS + [bold_ranges]:
            for words in ([""], ["a", ""], "abc", "", [None], [3], [["a"]], None, 5):
                with self.subTest(tagger=tagger.__name__, words=words):
                    with self.assertRaises(ValueError):
                        tagger("abc", words)

    def test_whole_text_and_word_longer_than_text(self):
        self.assertEqual(add_bold_tags("abc", ["abc"]), "<b>abc</b>")
        self.assertEqual(add_bold_tags("abc", ["abcd"]), "abc")

    def test_gap_of_one_character_keeps_two_pairs(self):
        self.assertEqual(add_bold_tags("a-a", ["a"]), "<b>a</b>-<b>a</b>")

    def test_short_match_inside_long_match(self):
        self.assertEqual(add_bold_tags("abcdef", ["abcde", "bc"]), "<b>abcde</b>f")

    def test_same_start_uses_the_longer_word(self):
        for words in (["ab", "abcd"], ["abcd", "ab"]):
            self.assertEqual(add_bold_tags("abcde", words), "<b>abcd</b>e")

    def test_duplicates_have_no_effect(self):
        self.assertEqual(add_bold_tags("abab", ["b", "b"]), "a<b>b</b>a<b>b</b>")

    def test_case_matters(self):
        self.assertEqual(add_bold_tags("Sun sun", ["sun"]), "Sun <b>sun</b>")

    def test_existing_tags_are_plain_text(self):
        self.assertEqual(add_bold_tags("<b>x</b>", ["b"]),
                         "<<b>b</b>>x</<b>b</b>>")

    def test_tuple_of_words(self):
        for tagger in ALL_TAGGERS:
            self.assertEqual(tagger("a-b", ("a", "b")), "<b>a</b>-<b>b</b>")

    def test_long_first_match_covers_later_short_ones(self):
        # The later match ends before the range does, so the end must not move.
        for tagger in ALL_TAGGERS:
            with self.subTest(tagger=tagger.__name__):
                self.assertEqual(tagger("abcabx", ["abcab", "b", "ca"]),
                                 "<b>abcab</b>x")

    def test_digits_that_are_not_ascii(self):
        for tagger in ALL_TAGGERS:
            self.assertEqual(tagger("1\u0661", ["1"]), "<b>1</b>\u0661")

    def test_words_are_not_changed(self):
        words = ["b", "a", "b"]
        add_bold_tags("ab", words)
        self.assertEqual(words, ["b", "a", "b"])

    def test_random_against_brute_force(self):
        rng = random.Random(47)
        for _ in range(3000):
            text, words = random_case(rng, "abc"[:rng.randint(1, 3)])
            ranges = brute_ranges(text, words)
            self.assertEqual(bold_ranges(text, words), ranges, (text, words))
            self.assertEqual(add_bold_tags(text, words),
                             brute_render(text, ranges), (text, words))


class ManyWordsTests(unittest.TestCase):
    def test_examples(self):
        for text, words, _, tagged in EXAMPLES:
            with self.subTest(text=text):
                self.assertEqual(add_bold_tags_many_words(text, words), tagged)

    def test_word_that_ends_inside_a_longer_failed_word(self):
        self.assertEqual(add_bold_tags_many_words("abcd", ["abcx", "bc"]),
                         "a<b>bc</b>d")

    def test_long_match_swallows_earlier_ranges(self):
        self.assertEqual(add_bold_tags_many_words("a-a-a!", ["a", "a-a-a!"]),
                         "<b>a-a-a!</b>")

    def test_random_against_brute_force(self):
        rng = random.Random(470)
        for _ in range(4000):
            text, words = random_case(rng, "abc"[:rng.randint(1, 3)])
            expected = brute_render(text, brute_ranges(text, words))
            self.assertEqual(add_bold_tags_many_words(text, words), expected,
                             (text, words))

    def test_large_input(self):
        words = ["a" * k + "b" for k in range(1, 440)]  # 97,019 characters
        text = "a" * 199_999 + "b"
        cut = len(text) - 440
        self.assertEqual(add_bold_tags_many_words(text, words),
                         text[:cut] + "<b>" + text[cut:] + "</b>")

    def test_one_very_long_word(self):
        word = "ab" * 50_000
        self.assertEqual(add_bold_tags_many_words("x" + word + "x", [word]),
                         "x<b>" + word + "</b>x")


class IgnoreCaseTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            add_bold_tags_ignore_case("Beach by the BEACH", ["beach"]),
            "<b>Beach</b> by the <b>BEACH</b>")

    def test_word_may_hold_capitals(self):
        self.assertEqual(add_bold_tags_ignore_case("my loft", ["LoFt"]),
                         "my <b>loft</b>")

    def test_characters_that_grow_when_folded_keep_positions(self):
        self.assertEqual(add_bold_tags_ignore_case("ß İ SUN", ["sun"]),
                         "ß İ <b>SUN</b>")
        self.assertEqual(add_bold_tags_ignore_case("ß", ["ss"]), "ß")

    def test_random_against_brute_force(self):
        rng = random.Random(4700)
        for _ in range(1500):
            text, words = random_case(rng, "abAB")
            ranges = brute_ranges(text.lower(), [w.lower() for w in words])
            self.assertEqual(add_bold_tags_ignore_case(text, words),
                             brute_render(text, ranges), (text, words))


class SplitTouchingTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(
            add_bold_tags_split_touching("lakeside", ["lake", "side"]),
            "<b>lake</b><b>side</b>")
        self.assertEqual(
            add_bold_tags_split_touching("lakeside", ["lake", "side", "kesi"]),
            "<b>lakeside</b>")

    def test_single_letters_stay_apart(self):
        self.assertEqual(add_bold_tags_split_touching("aa", ["a"]),
                         "<b>a</b><b>a</b>")

    def test_overlap_of_one_character_joins(self):
        self.assertEqual(add_bold_tags_split_touching("cabana", ["cab", "ban"]),
                         "<b>caban</b>a")

    def test_random_against_brute_force(self):
        rng = random.Random(47000)
        for _ in range(3000):
            text, words = random_case(rng, "abc"[:rng.randint(1, 3)])
            ranges = brute_ranges(text, words, join_touching=False)
            self.assertEqual(add_bold_tags_split_touching(text, words),
                             brute_render(text, ranges), (text, words))


class HtmlTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(add_bold_tags_html("a<b & c", ["b", "amp"]),
                         "a&lt;<b>b</b> &amp; c")

    def test_all_five_characters_are_escaped(self):
        self.assertEqual(add_bold_tags_html("&<>\"'", []),
                         "&amp;&lt;&gt;&quot;&#x27;")

    def test_word_with_special_characters(self):
        self.assertEqual(add_bold_tags_html("x <i> y", ["<i>"]),
                         "x <b>&lt;i&gt;</b> y")

    def test_random_text_survives(self):
        rng = random.Random(470000)
        for _ in range(1000):
            text, words = random_case(rng, "ab&<")
            tagged = add_bold_tags_html(text, words)
            bare = tagged.replace("<b>", "").replace("</b>", "")
            self.assertNotIn("<", bare)
            self.assertEqual(html.unescape(bare), text)
            self.assertEqual(tagged.count("<b>"), len(brute_ranges(text, words)))


class AdversarialTests(unittest.TestCase):
    def test_every_short_text_with_every_pair_of_words(self):
        pool = ["".join(p) for size in (1, 2, 3) for p in itertools.product("ab", repeat=size)]
        texts = ["".join(p) for size in range(7) for p in itertools.product("ab", repeat=size)]
        for words in itertools.combinations(pool, 2):
            for text in texts:
                tagged = brute_render(text, brute_ranges(text, words))
                self.assertEqual(add_bold_tags(text, words), tagged, (text, words))
                self.assertEqual(add_bold_tags_many_words(text, words), tagged, (text, words))

    def test_words_that_look_like_tags(self):
        for tagger in (add_bold_tags, add_bold_tags_many_words):
            self.assertEqual(tagger("a<b>c</b>", ["<b>", "b>c"]), "a<b><b>c</b></b>")
        self.assertEqual(add_bold_tags_html("&amp;", ["&a", "p;"]),
                         "<b>&amp;a</b>m<b>p;</b>")


if __name__ == "__main__":
    unittest.main()
