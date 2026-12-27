"""Tests for j045. They use only the public names of the module solution."""

import random
import unittest

from solution import (
    Preference,
    best_language,
    lookup_language,
    match_exact,
    match_prefix,
    match_quality,
    match_wildcard,
    parse_header,
)

SERVER = ["en-US", "fr-CA", "fr-FR", "de"]
ALL_PARTS = (match_exact, match_prefix, match_wildcard, match_quality)


class ParseHeaderTests(unittest.TestCase):
    def test_values_and_defaults(self):
        self.assertEqual(
            parse_header("fr-CH, fr;q=0.9, *;q=0.05"),
            [Preference("fr-ch", 1000), Preference("fr", 900), Preference("*", 50)],
        )

    def test_quality_forms(self):
        forms = {"0": 0, "0.": 0, "0.000": 0, "0.001": 1, "0.25": 250, "0.999": 999,
                 "1": 1000, "1.": 1000, "1.0": 1000, "1.000": 1000}
        for text, value in forms.items():
            with self.subTest(text=text):
                self.assertEqual(parse_header("en;q=" + text), [Preference("en", value)])

    def test_spaces_empty_entries_and_case(self):
        self.assertEqual(
            parse_header(" ,EN-us\t;  Q=0.5,, de ,"), [Preference("en-us", 500), Preference("de", 1000)]
        )
        self.assertEqual(parse_header(""), [])
        self.assertEqual(parse_header(" , "), [])

    def test_malformed(self):
        for text in ("en_US", "-en", "en-", "en--US", "abcdefghi", "en-abcdefghi", "1en", "*-US",
                     "en fr", "\u00e9n", "en-\u0661", "en\n", ";q=1",
                     "en;", "en;q", "en;q=", "en;q=-1", "en;q=1.1", "en;q=1.001", "en;q=2",
                     "en;q=.5", "en;q=0.1234", "en;q=0.\u0665", "en;q= 0.5", "en;q =0.5",
                     "en;q=nan", "en;q=1e0", "en;v=1", "en;q=1;q=1", "en;q=0.5;"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_header(text)


class PartTests(unittest.TestCase):
    def check(self, function, cases, server=SERVER):
        for header, expected in cases:
            with self.subTest(header=header):
                self.assertEqual(function(header, server), expected)

    def test_part_1(self):
        self.check(match_exact, [
            ("fr-FR, en-US", ["fr-FR", "en-US"]),
            ("es, de", ["de"]),
            ("fr", []),
            ("*", []),
            ("de, fr-FR, DE", ["de", "fr-FR"]),
        ])

    def test_part_2(self):
        self.check(match_prefix, [
            ("fr", ["fr-CA", "fr-FR"]),
            ("fr-FR, fr", ["fr-FR", "fr-CA"]),
            ("fr, fr-FR", ["fr-CA", "fr-FR"]),
            ("de-AT", []),
            ("e, f, fr-F", []),
            ("*", []),
        ])

    def test_part_2_keeps_an_early_general_entry_first(self):
        # fr comes first in the header, so it places both languages in server order.
        self.assertEqual(match_prefix("fr, fr-FR", ["fr-FR", "fr-CA"]), ["fr-FR", "fr-CA"])

    def test_prefix_ends_at_a_hyphen(self):
        server = ["eng", "en-US", "en", "zh-Hant-TW", "zh-Hans-CN", "zh-Ha"]
        self.check(match_prefix, [
            ("en", ["en-US", "en"]),
            ("zh-Hant", ["zh-Hant-TW"]),
            ("zh", ["zh-Hant-TW", "zh-Hans-CN", "zh-Ha"]),
            ("TW", []),
        ], server)

    def test_part_3(self):
        self.check(match_wildcard, [
            ("fr-FR, *", ["fr-FR", "en-US", "fr-CA", "de"]),
            ("*, de", ["en-US", "fr-CA", "fr-FR", "de"]),
            ("*", SERVER),
            ("es", []),
        ])

    def test_part_4(self):
        self.check(match_quality, [
            ("fr;q=0.5, en-US;q=0.8, fr-FR", ["fr-FR", "en-US", "fr-CA"]),
            ("fr-CA;q=0.2, fr;q=0.9", ["fr-FR", "fr-CA"]),
            ("de;q=0, *;q=0.3", ["en-US", "fr-CA", "fr-FR"]),
            ("*;q=0.5, fr;q=0", ["en-US", "de"]),
            ("de;q=0.7, en;q=0.7", ["de", "en-US"]),
            ("*;q=0, fr-FR;q=0.001", ["fr-FR"]),
            ("*;q=0", []),
            ("de;q=0.099, en;q=0.1", ["en-US", "de"]),
        ])

    def test_equal_quality_uses_the_first_entry_with_that_quality(self):
        # fr-FR gets 0.8 from its own entry, and that entry stands after en.
        self.assertEqual(
            match_quality("fr;q=0.5, en;q=0.8, fr-FR;q=0.8", SERVER), ["en-US", "fr-FR", "fr-CA"]
        )
        # Both fr and fr-FR give 0.8, so the earlier one sets the place of fr-FR.
        self.assertEqual(
            match_quality("fr;q=0.8, en;q=0.8, fr-FR;q=0.8", SERVER), ["fr-CA", "fr-FR", "en-US"]
        )

    def test_first_of_repeated_entries_counts(self):
        self.assertEqual(match_quality("de;q=0.2, en;q=0.5, de", SERVER), ["en-US", "de"])
        self.assertEqual(match_quality("de;q=0, DE", SERVER), [])

    def test_keep_refused(self):
        self.assertEqual(
            match_quality("de;q=0, *;q=0.3", SERVER, keep_refused=True), ["en-US", "fr-CA", "fr-FR", "de"]
        )
        self.assertEqual(match_quality("de;q=0", SERVER, keep_refused=True), ["de"])

    def test_empty_inputs(self):
        for function in ALL_PARTS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function("", SERVER), [])
                self.assertEqual(function("en", []), [])

    def test_server_spelling_and_repeats(self):
        for function in ALL_PARTS:
            with self.subTest(function=function.__name__):
                self.assertEqual(function("EN-us", ["en-US", "EN-US", "en-us"]), ["en-US"])

    def test_input_is_not_changed(self):
        server = ["fr-FR", "de", "en"]
        match_quality("en, *;q=0.1", server)
        self.assertEqual(server, ["fr-FR", "de", "en"])

    def test_bad_input_raises(self):
        for function in ALL_PARTS:
            for header, server in (("en_US", SERVER), ("en", ["*"]), ("en", [""]), ("en", ["en_US"]),
                                   ("en", "en")):
                with self.subTest(function=function.__name__, header=header, server=server):
                    with self.assertRaises(ValueError):
                        function(header, server)

    def test_early_parts_refuse_parameters(self):
        for function in ALL_PARTS[:3]:
            with self.subTest(function=function.__name__):
                with self.assertRaises(ValueError):
                    function("en;q=0.5", SERVER)


class SingleChoiceTests(unittest.TestCase):
    def test_best_language(self):
        for header, expected in [
            ("fr;q=0.5, de;q=0.8", "de"), ("es", "en-US"), ("", "en-US"), (None, "en-US"),
            ("fr;q=9", "en-US"), ("fr-CH", "en-US"), ("*", "en-US"), ("en;q=0", "en-US"),
        ]:
            with self.subTest(header=header):
                self.assertEqual(best_language(header, SERVER, "EN-us"), expected)

    def test_lookup_language(self):
        server = ["en", "fr", "zh-Hant", "de"]
        for header, expected in [
            ("fr-CH, de;q=0.9", "fr"),
            ("de;q=0.5, fr-CH;q=0.6", "fr"),
            ("zh-Hant-TW", "zh-Hant"),
            ("zh", "en"),
            ("*", "en"),
            ("*, de;q=0.1", "de"),
            ("fr-CH, fr;q=0, de;q=0.1", "de"),
            ("fr-CH, *;q=0", "en"),
            ("de;q=0", "en"),
            ("bad_tag, de", "en"),
            (None, "en"),
        ]:
            with self.subTest(header=header):
                self.assertEqual(lookup_language(header, server, "en"), expected)

    def test_lookup_drops_a_single_character_subtag(self):
        # zh-x is never tried on its own, so the next candidate is zh.
        self.assertEqual(lookup_language("zh-x-abc", ["en", "zh-x", "zh"], "en"), "zh")

    def test_bad_configuration_raises(self):
        for function in (best_language, lookup_language):
            for server, default in ((SERVER, "es"), ([], "en"), (["en", "e_n"], "en")):
                with self.subTest(function=function.__name__, server=server):
                    with self.assertRaises(ValueError):
                        function("en", server, default)


# ---------------------------------------------------------------------------
# Slow, direct versions of the rules
# ---------------------------------------------------------------------------


def covers(entry, tag):
    """True when a header entry matches a server tag, checked one subtag at a time."""
    if entry == "*":
        return True
    wanted, have = entry.lower().split("-"), tag.lower().split("-")
    return len(wanted) <= len(have) and all(a == b for a, b in zip(wanted, have))


def slow_walk(tags, server):
    """Parts 2 and 3: walk the header and place every language that is not placed yet."""
    placed = []
    for entry in tags:
        for tag in server:
            if covers(entry, tag) and tag not in placed:
                placed.append(tag)
    return placed


def slow_quality(entries, server):
    """Part 4: try every quality from 1000 down to 1 and walk the header for each one."""
    kept = []
    for tag, quality in entries:
        if tag not in [t for t, _ in kept]:
            kept.append((tag, quality))
    own = {}
    for tag in server:
        matches = [e for e in kept if covers(e[0], tag)]
        if matches:
            own[tag] = max(matches, key=lambda e: 0 if e[0] == "*" else len(e[0]))[1]
    placed = []
    for level in sorted({q for _, q in kept if q > 0}, reverse=True):
        for entry, quality in kept:
            for tag in server:
                if quality == level == own.get(tag) and covers(entry, tag) and tag not in placed:
                    placed.append(tag)
    return placed


class RandomTests(unittest.TestCase):
    TAGS = ["a", "a-b", "a-b-c", "a-c", "ab", "ab-c", "b", "b-a", "b-a-c", "c"]
    LEVELS = [("0", 0), ("0.2", 200), ("0.25", 250), ("0.9", 900), ("1", 1000)]

    def test_against_slow_versions(self):
        rng = random.Random(45)
        for _ in range(4000):
            server = rng.sample(self.TAGS, rng.randint(0, 7))
            tags = [rng.choice(self.TAGS + ["*"]) for _ in range(rng.randint(0, 6))]
            plain = ", ".join(tags)
            exact = [t for t in dict.fromkeys(tags) if t in server]
            self.assertEqual(match_exact(plain, server), exact, (plain, server))
            named = [t for t in tags if t != "*"]
            self.assertEqual(match_prefix(plain, server), slow_walk(named, server), (plain, server))
            walked = slow_walk(tags, server)
            self.assertEqual(match_wildcard(plain, server), walked, (plain, server))
            self.assertEqual(match_quality(plain, server), walked, (plain, server))

            levels = [rng.choice(self.LEVELS) for _ in tags]
            header = ",".join(f"{t};q={text}" for t, (text, _) in zip(tags, levels))
            entries = [(t, value) for t, (_, value) in zip(tags, levels)]
            self.assertEqual(
                match_quality(header, server), slow_quality(entries, server), (header, server)
            )

    def test_large_input(self):
        letters = "abcdefghij"
        server = [f"{a}{b}-{c}{d}" for a in letters for b in letters for c in letters for d in letters]
        header = ", ".join(f"{a}{b};q=0.{i % 9 + 1}" for i, (a, b) in
                           enumerate((a, b) for a in letters for b in letters))
        ranked = match_quality(header, server)
        self.assertEqual(len(ranked), 10000)
        self.assertEqual(ranked[:2], ["ai-aa", "ai-ab"])



class AdversarialTests(unittest.TestCase):
    def test_lookup_ignores_later_copies_of_a_tag(self):
        server = ["en", "fr", "de"]
        for header, expected in [
            ("de;q=0.1, fr;q=0.5, de", "fr"),
            ("DE;q=0.1, fr;q=0.5, de;q=1", "fr"),
            ("fr-CH;q=0, fr-CH, de;q=0.1", "de"),
            ("fr;q=0, fr", "en"),
        ]:
            with self.subTest(header=header):
                self.assertEqual(lookup_language(header, server, "en"), expected)
                self.assertEqual(best_language(header.replace("-CH", ""), server, "en"), expected)

    def test_wrong_types_raise_value_error(self):
        for function in ALL_PARTS:
            for header, server in ((None, SERVER), (b"en", SERVER), (5, SERVER), ("en", [None]),
                                   ("en", [5])):
                with self.subTest(function=function.__name__, header=header, server=server):
                    with self.assertRaises(ValueError):
                        function(header, server)
        for function in (best_language, lookup_language):
            self.assertEqual(function(b"de", SERVER, "de"), "de")
            with self.assertRaises(ValueError):
                function("en", SERVER, None)

    def test_middle_prefix_beats_a_shorter_one_and_the_wildcard(self):
        server = ["zh-Hant-TW", "zh-Hans-CN", "ja"]
        header = "*;q=0.9, zh;q=0.8, zh-Hant;q=0"
        self.assertEqual(match_quality(header, server), ["ja", "zh-Hans-CN"])
        self.assertEqual(match_quality(header, server, keep_refused=True), ["ja", "zh-Hans-CN", "zh-Hant-TW"])

    def test_very_long_tag(self):
        long_tag = "-".join(["a"] * 2000)
        self.assertEqual(match_quality("a-a;q=0.5, a;q=0.1", [long_tag, "a"]), [long_tag, "a"])
        self.assertEqual(lookup_language(long_tag, ["en", "a-a"], "en"), "en")


if __name__ == "__main__":
    unittest.main()
