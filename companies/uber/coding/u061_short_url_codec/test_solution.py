"""Tests for u061. Run with: practicebank test u061 --target solution"""

import random
import string
import unittest

from solution import (
    CODE_CHARACTERS,
    MAX_ALIAS_LENGTH,
    SHORT_PREFIX,
    AliasCodec,
    Codec,
    FreshCodec,
    HardToGuessCodec,
)

ALL_CLASSES = (Codec, FreshCodec, HardToGuessCodec, AliasCodec)
STABLE_CLASSES = (Codec, HardToGuessCodec, AliasCodec)
SOURCE_URL = "https://example.com/a/b?c=1"


def page(number):
    return "https://example.com/page/" + str(number)


def code_of(short_url):
    """Check the prefix and return the rest."""
    if not short_url.startswith(SHORT_PREFIX):
        raise AssertionError("missing prefix: " + repr(short_url))
    return short_url[len(SHORT_PREFIX):]


class ListModel:
    """Slow reference: a list of (short, long) pairs that is searched in full."""

    def __init__(self):
        self.pairs = []

    def add(self, short_url, long_url):
        self.pairs.append((short_url, long_url))

    def decode(self, short_url):
        for short, long_url in self.pairs:
            if short == short_url:
                return long_url
        return ""

    def shorts_for(self, long_url):
        return {short for short, stored in self.pairs if stored == long_url}


class SharedBehavior(unittest.TestCase):
    def test_constants(self):
        self.assertEqual(len(CODE_CHARACTERS), 62)
        self.assertEqual(set(CODE_CHARACTERS), set(string.ascii_letters + string.digits))

    def test_source_example(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                codec = cls()
                self.assertEqual(codec.decode(codec.encode(SOURCE_URL)), SOURCE_URL)

    def test_many_urls_stay_distinct_short_and_decodable(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                codec = cls()
                shorts = [codec.encode(page(i)) for i in range(4000)]
                self.assertEqual(len(set(shorts)), 4000)
                for i, short in enumerate(shorts):
                    self.assertEqual(codec.decode(short), page(i))
                    self.assertTrue(1 <= len(code_of(short)) <= 7)
                    self.assertTrue(set(code_of(short)) <= set(CODE_CHARACTERS))

    def test_unknown_short_urls_give_empty_string(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                codec = cls()
                self.assertEqual(codec.decode(SHORT_PREFIX + "b"), "")
                short = codec.encode(SOURCE_URL)
                code = code_of(short)
                unknown = [
                    "", SHORT_PREFIX, code, "/" + code, short + "/", short + "?x=1",
                    " " + short, SHORT_PREFIX + "/" + code,
                    "http://other.example/" + code, SHORT_PREFIX + "!",
                    # These wrong prefixes have the right length.
                    SHORT_PREFIX.upper() + code, "x" * len(SHORT_PREFIX) + code,
                    SHORT_PREFIX + "\u0661", SOURCE_URL,
                ]
                for text in unknown:
                    self.assertEqual(codec.decode(text), "", text)

    def test_padded_codes_are_unknown(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                codec = cls()
                short = codec.encode(SOURCE_URL)
                for char in CODE_CHARACTERS:
                    self.assertEqual(codec.decode(SHORT_PREFIX + char + code_of(short)), "")
                    self.assertEqual(codec.decode(short + char), "")

    def test_only_returned_codes_decode(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                codec = cls()
                known = {codec.encode(page(i)): page(i) for i in range(100)}
                candidates = list(CODE_CHARACTERS)
                candidates += [a + b for a in CODE_CHARACTERS for b in CODE_CHARACTERS]
                for code in candidates:
                    short = SHORT_PREFIX + code
                    self.assertEqual(codec.decode(short), known.get(short, ""))

    def test_text_is_kept_exactly(self):
        urls = [
            "x", " ", "https://example.com/a", "https://example.com/a/",
            "https://example.com/A", "HTTPS://example.com/a",
            "https://example.com/\u00fc?q=\u4f60 \U0001f600#part", "no scheme\nline two",
            "https://example.com/" + "long/" * 5000,
        ]
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                codec = cls()
                shorts = [codec.encode(url) for url in urls]
                self.assertEqual(len(set(shorts)), len(urls))
                self.assertEqual([codec.decode(short) for short in shorts], urls)

    def test_a_short_url_can_be_shortened(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                codec = cls()
                first = codec.encode(SOURCE_URL)
                second = codec.encode(first)
                self.assertNotEqual(first, second)
                self.assertEqual(codec.decode(second), first)
                self.assertEqual(codec.decode(first), SOURCE_URL)

    def test_bad_arguments(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                codec = cls()
                for bad in ("", None, 7, b"https://example.com", ["x"]):
                    with self.assertRaises(ValueError):
                        codec.encode(bad)
                for bad in (None, 7, b"abc", ["x"]):
                    with self.assertRaises(ValueError):
                        codec.decode(bad)
                self.assertEqual(codec.decode(codec.encode(SOURCE_URL)), SOURCE_URL)

    def test_objects_are_separate(self):
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                first, second = cls(), cls()
                short = first.encode(SOURCE_URL)
                self.assertEqual(second.decode(short), "")

    def test_repeat_gives_the_same_short_url(self):
        for cls in STABLE_CLASSES:
            with self.subTest(cls=cls.__name__):
                codec = cls()
                first = codec.encode(page(1))
                self.assertNotEqual(codec.encode(page(2)), first)
                self.assertEqual(codec.encode(page(1)), first)

    def test_random_calls_match_the_list_model(self):
        rng = random.Random(61)
        for cls in ALL_CLASSES:
            with self.subTest(cls=cls.__name__):
                for _ in range(40):
                    codec, model = cls(), ListModel()
                    for _ in range(120):
                        if rng.random() < 0.5:
                            url = page(rng.randrange(25))
                            short = codec.encode(url)
                            earlier = model.shorts_for(url)
                            if cls is FreshCodec or not earlier:
                                self.assertEqual(model.decode(short), "")
                                model.add(short, url)
                            else:
                                self.assertEqual({short}, earlier)
                        elif model.pairs and rng.random() < 0.7:
                            short = rng.choice(model.pairs)[0]
                            self.assertEqual(codec.decode(short), model.decode(short))
                        else:
                            short = SHORT_PREFIX + "".join(
                                rng.choices(CODE_CHARACTERS, k=rng.randint(1, 2)))
                            self.assertEqual(codec.decode(short), model.decode(short))


class FreshCodecTests(unittest.TestCase):
    def test_every_call_gives_a_new_short_url(self):
        codec = FreshCodec()
        shorts = [codec.encode(SOURCE_URL) for _ in range(500)]
        self.assertEqual(len(set(shorts)), 500)
        for short in shorts:
            self.assertEqual(codec.decode(short), SOURCE_URL)


class HardToGuessCodecTests(unittest.TestCase):
    def test_code_length_is_exact(self):
        self.assertEqual(len(code_of(HardToGuessCodec().encode(SOURCE_URL))), 7)
        for length in (1, 2, 12):
            codec = HardToGuessCodec(length, random.Random(3))
            for i in range(30):
                self.assertEqual(len(code_of(codec.encode(page(i)))), length)

    def test_every_code_is_usable_and_then_it_reports_full(self):
        codec = HardToGuessCodec(1, random.Random(5))
        shorts = [codec.encode(page(i)) for i in range(62)]
        self.assertEqual({code_of(short) for short in shorts}, set(CODE_CHARACTERS))
        with self.assertRaises(RuntimeError):
            codec.encode(page(62))
        # A known URL still works, and the failed call changed nothing.
        self.assertEqual(codec.encode(page(0)), shorts[0])
        self.assertEqual([codec.decode(short) for short in shorts], [page(i) for i in range(62)])

    def test_default_codes_do_not_repeat_between_objects(self):
        # Two safe random sources agree on 20 codes with negligible probability.
        first, second = HardToGuessCodec(), HardToGuessCodec()
        self.assertNotEqual(
            [first.encode(page(i)) for i in range(20)],
            [second.encode(page(i)) for i in range(20)],
        )

    def test_default_ignores_the_global_seed(self):
        runs = []
        for _ in range(2):
            random.seed(1)
            codec = HardToGuessCodec()
            runs.append([codec.encode(page(i)) for i in range(20)])
        self.assertNotEqual(runs[0], runs[1])

    def test_given_rng_makes_codes_repeatable(self):
        first = HardToGuessCodec(7, random.Random(9))
        second = HardToGuessCodec(7, random.Random(9))
        for i in range(20):
            self.assertEqual(first.encode(page(i)), second.encode(page(i)))

    def test_bad_code_length(self):
        for bad in (0, -1, 1.5, "7", None, True):
            with self.assertRaises(ValueError):
                HardToGuessCodec(bad)


class AliasCodecTests(unittest.TestCase):
    def test_alias_and_automatic_code_both_decode(self):
        codec = AliasCodec()
        named = codec.encode_with_alias(SOURCE_URL, "my-page_1")
        self.assertEqual(named, SHORT_PREFIX + "my-page_1")
        automatic = codec.encode(SOURCE_URL)
        self.assertNotEqual(automatic, named)
        self.assertEqual(codec.decode(named), SOURCE_URL)
        self.assertEqual(codec.decode(automatic), SOURCE_URL)
        self.assertEqual(codec.encode(SOURCE_URL), automatic)

    def test_automatic_codes_skip_aliases(self):
        # Reserve the codes that a fresh object would hand out.
        probe = AliasCodec()
        planned = [code_of(probe.encode(page(i))) for i in range(200)]
        for reserved in (planned[:1], planned[:50], planned[1:200:2], planned):
            codec = AliasCodec()
            for number, alias in enumerate(reserved):
                codec.encode_with_alias("https://alias.example/" + str(number), alias)
            shorts = [codec.encode(page(i)) for i in range(300)]
            self.assertEqual(len(set(shorts)), 300)
            self.assertFalse({code_of(short) for short in shorts} & set(reserved))
            for i, short in enumerate(shorts):
                self.assertEqual(codec.decode(short), page(i))
            for number, alias in enumerate(reserved):
                self.assertEqual(
                    codec.decode(SHORT_PREFIX + alias), "https://alias.example/" + str(number))

    def test_alias_of_the_same_url_is_skipped_too(self):
        planned = code_of(AliasCodec().encode(SOURCE_URL))
        codec = AliasCodec()
        named = codec.encode_with_alias(SOURCE_URL, planned)
        automatic = codec.encode(SOURCE_URL)
        self.assertNotEqual(automatic, named)
        self.assertEqual(codec.decode(automatic), SOURCE_URL)
        self.assertEqual(codec.decode(named), SOURCE_URL)

    def test_all_short_codes_can_be_aliases(self):
        codec = AliasCodec()
        for char in CODE_CHARACTERS:
            codec.encode_with_alias("https://alias.example/" + char, char)
        short = codec.encode(SOURCE_URL)
        self.assertGreater(len(code_of(short)), 1)
        self.assertEqual(codec.decode(short), SOURCE_URL)

    def test_taken_alias(self):
        codec = AliasCodec()
        named = codec.encode_with_alias(page(1), "sale")
        self.assertEqual(codec.encode_with_alias(page(1), "sale"), named)
        with self.assertRaises(ValueError):
            codec.encode_with_alias(page(2), "sale")
        self.assertEqual(codec.decode(named), page(1))
        self.assertNotEqual(codec.encode_with_alias(page(2), "Sale"), named)
        self.assertEqual(codec.decode(named), page(1))

    def test_alias_equal_to_an_automatic_code(self):
        codec = AliasCodec()
        short = codec.encode(page(1))
        with self.assertRaises(ValueError):
            codec.encode_with_alias(page(2), code_of(short))
        self.assertEqual(codec.encode_with_alias(page(1), code_of(short)), short)
        self.assertEqual(codec.decode(short), page(1))
        self.assertEqual(codec.encode(page(1)), short)

    def test_alias_length_limits(self):
        codec = AliasCodec()
        self.assertEqual(MAX_ALIAS_LENGTH, 30)
        for length in (1, 30):
            short = codec.encode_with_alias(page(length), "z" * length)
            self.assertEqual(codec.decode(short), page(length))
        with self.assertRaises(ValueError):
            codec.encode_with_alias(page(31), "z" * 31)
        self.assertEqual(codec.decode(SHORT_PREFIX + "z" * 31), "")

    def test_malformed_alias(self):
        codec = AliasCodec()
        for bad in ("", "a b", "a/b", "a?b", "a.b", "caf\u00e9", "\u0661", "ab\n", None, 5, ["a"]):
            with self.assertRaises(ValueError):
                codec.encode_with_alias(SOURCE_URL, bad)
        for bad in ("", None, 5):
            with self.assertRaises(ValueError):
                codec.encode_with_alias(bad, "good")
        self.assertEqual(codec.decode(SHORT_PREFIX + "good"), "")


class AdversarialTests(unittest.TestCase):
    def test_failed_calls_do_not_use_up_codes(self):
        codec = HardToGuessCodec(1, random.Random(8))
        for i in range(62):
            with self.assertRaises(ValueError):
                codec.encode("")
            codec.encode(page(i))
        with self.assertRaises(RuntimeError):
            codec.encode(page(62))

    def test_failed_alias_is_free_for_later_use(self):
        codec = AliasCodec()
        with self.assertRaises(ValueError):
            codec.encode_with_alias("", "launch")
        self.assertEqual(codec.encode_with_alias(page(1), "launch"), SHORT_PREFIX + "launch")

    def test_mixed_aliases_and_automatic_codes_match_a_dictionary(self):
        rng = random.Random(610)
        probe = AliasCodec()
        likely = [code_of(probe.encode(page(i))) for i in range(80)]
        for _ in range(60):
            codec, known, automatic = AliasCodec(), {}, {}
            for _ in range(80):
                url = page(rng.randrange(30))
                if rng.random() < 0.5:
                    alias = rng.choice(likely)
                    short = SHORT_PREFIX + alias
                    if known.get(short, url) != url:
                        with self.assertRaises(ValueError):
                            codec.encode_with_alias(url, alias)
                    else:
                        self.assertEqual(codec.encode_with_alias(url, alias), short)
                        known[short] = url
                else:
                    short = codec.encode(url)
                    if url in automatic:
                        self.assertEqual(short, automatic[url])
                    else:
                        self.assertNotIn(short, known)
                        automatic[url] = short
                        known[short] = url
                for short, stored in known.items():
                    self.assertEqual(codec.decode(short), stored)


if __name__ == "__main__":
    unittest.main()
