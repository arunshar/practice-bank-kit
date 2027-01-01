"""Tests for j045. They use only the public names of the module solution."""

import functools
import random
import unittest

from solution import (
    Preference,
    best_language,
    lookup_language,
    match_quality,
    parse_accept_language,
    parse_header,
)

SERVER = ["en-US", "fr-CA", "fr-FR", "de"]
PARTS = [functools.partial(parse_accept_language, part=p) for p in (1, 2, 3, 4)]
LIST_FUNCTIONS = PARTS + [match_quality]

# (first part that the example belongs to, header, server, result)
SOURCE_EXAMPLES = [
    (1, "en-US, fr-CA, fr-FR", ["fr-FR", "en-US"], ["en-US", "fr-FR"]),
    (1, "fr-CA, fr-FR", ["en-US", "fr-FR"], ["fr-FR"]),
    (1, "en-US", ["en-US", "fr-CA"], ["en-US"]),
    (2, "en", ["en-US", "fr-CA", "fr-FR"], ["en-US"]),
    (2, "fr", ["en-US", "fr-CA", "fr-FR"], ["fr-CA", "fr-FR"]),
    (2, "fr-FR, fr", ["en-US", "fr-CA", "fr-FR"], ["fr-FR", "fr-CA"]),
    (3, "en-US, *", ["en-US", "fr-CA", "fr-FR"], ["en-US", "fr-CA", "fr-FR"]),
    (3, "fr-FR, fr, *", ["en-US", "fr-CA", "fr-FR"], ["fr-FR", "fr-CA", "en-US"]),
    (3, "*", ["en-US", "fr-FR", "es-ES"], ["en-US", "fr-FR", "es-ES"]),
    (4, "fr-FR;q=1, fr-CA;q=0, fr;q=0.5", ["fr-FR", "fr-CA", "fr-BG"], ["fr-FR", "fr-BG", "fr-CA"]),
    (4, "fr-FR;q=1, fr-CA;q=0, *;q=0.5", ["fr-FR", "fr-CA", "fr-BG", "en-US"],
     ["fr-FR", "fr-BG", "en-US", "fr-CA"]),
    (4, "en;q=0.8, fr;q=0.9, de;q=0.7", ["en-US", "fr-FR", "de-DE"], ["fr-FR", "en-US", "de-DE"]),
]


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
    def check(self, part, cases, server=SERVER):
        for header, expected in cases:
            with self.subTest(part=part, header=header):
                self.assertEqual(parse_accept_language(header, server, part=part), expected)

    def test_source_examples_hold_in_their_part_and_in_every_later_one(self):
        for first, header, server, expected in SOURCE_EXAMPLES:
            for part in range(first, 5):
                with self.subTest(part=part, header=header):
                    self.assertEqual(parse_accept_language(header, server, part=part), expected)
            self.assertEqual(parse_accept_language(header, server), expected)

    def test_part_1(self):
        self.check(1, [
            ("fr", []),
            ("es, de", ["de"]),
            ("*", []),
            ("de, fr-FR, DE", ["de", "fr-FR"]),
        ])

    def test_part_2(self):
        self.check(2, [
            ("de-AT", []),
            ("e, f, fr-F", []),
            ("*", []),
            ("de", ["de"]),
            ("fr, fr-FR, en-US", ["fr-CA", "fr-FR", "en-US"]),
        ])

    def test_a_short_code_matches_the_plain_tag_and_its_variants(self):
        for server in (["en", "en-US"], ["en-US", "en"]):
            for part in (2, 3):
                # Within one entry the exact match leads, and then the server order decides.
                self.assertEqual(parse_accept_language("en", server, part=part), ["en", "en-US"])
            # Part 4 breaks the tie by server order alone.
            self.assertEqual(parse_accept_language("en", server), server)

    def test_only_a_tag_without_a_hyphen_is_generic(self):
        server = ["eng", "en-US", "zh-Hant-TW", "zh-Hans-CN", "zh-Hant"]
        for part in (2, 3, 4):
            self.check(part, [
                ("en", ["en-US"]),
                ("zh-Hant", ["zh-Hant"]),
                ("zh-Hans", []),
                ("zh-Hans-CN", ["zh-Hans-CN"]),
                ("TW", []),
            ], server)
        self.assertEqual(parse_accept_language("zh", server), ["zh-Hant-TW", "zh-Hans-CN", "zh-Hant"])

    def test_part_3(self):
        self.check(3, [
            ("fr-FR, *", ["fr-FR", "en-US", "fr-CA", "de"]),
            ("*, de", ["en-US", "fr-CA", "fr-FR", "de"]),
            ("de, *, fr-FR", ["de", "en-US", "fr-CA", "fr-FR"]),
            ("es", []),
        ])

    def test_part_4_scores(self):
        self.check(4, [
            ("fr;q=0.5, en-US;q=0.8, fr-FR", ["fr-FR", "en-US", "fr-CA"]),
            ("fr-CA;q=0.2, fr;q=0.9", ["fr-FR", "fr-CA"]),
            ("de;q=0.7, en;q=0.7", ["de", "en-US"]),
            ("de;q=0.099, en;q=0.1", ["en-US", "de"]),
            ("de;q=0, *;q=0.3", ["en-US", "fr-CA", "fr-FR", "de"]),
            ("*;q=0", SERVER),
            ("es;q=0", []),
        ])

    def test_part_4_broad_entry_first(self):
        server = ["fr-CA", "fr-FR", "en-US"]
        self.check(4, [
            ("*;q=0.5, fr-CA;q=0", ["fr-FR", "en-US", "fr-CA"]),
            ("fr;q=0.5, fr-CA;q=0", ["fr-FR", "fr-CA"]),
            ("*;q=0.9, fr;q=0.1, fr-FR;q=0.2", ["en-US", "fr-FR", "fr-CA"]),
        ], server)

    def test_part_4_position_is_that_of_the_most_specific_entry(self):
        # All scores are equal, and fr-FR takes its place from its own entry at the end.
        self.assertEqual(parse_accept_language("fr, en, fr-FR", SERVER), ["fr-CA", "en-US", "fr-FR"])
        self.assertEqual(
            parse_accept_language("fr, en, fr-FR", SERVER, part=3), ["fr-CA", "fr-FR", "en-US"])

    def test_part_4_wildcard_before_a_short_code_with_the_same_score(self):
        # In Part 3 the wildcard takes everything at once. In Part 4 fr keeps its own place.
        server = ["fr-CA", "en-US"]
        self.assertEqual(parse_accept_language("*, fr", server, part=3), ["fr-CA", "en-US"])
        for header in ("*, fr", "*;q=0.5, fr;q=0.500", "*;q=0, fr;q=0.0"):
            with self.subTest(header=header):
                self.assertEqual(parse_accept_language(header, server), ["en-US", "fr-CA"])

    def test_drop_refused_changes_nothing_when_no_score_is_zero(self):
        for header in ("fr, *", "fr;q=0.001, de"):
            self.assertEqual(
                parse_accept_language(header, SERVER, drop_refused=True),
                parse_accept_language(header, SERVER))
        self.assertEqual(
            parse_accept_language("fr", SERVER, part=2, drop_refused=True), ["fr-CA", "fr-FR"])

    def test_drop_refused(self):
        for header, expected in [
            ("fr-FR;q=1, fr-CA;q=0, fr;q=0.5", ["fr-FR"]),
            ("*;q=0.5, fr-CA;q=0", ["en-US", "fr-FR", "de"]),
            ("*;q=0, fr-FR;q=0.001", ["fr-FR"]),
            ("*;q=0", []),
        ]:
            with self.subTest(header=header):
                self.assertEqual(parse_accept_language(header, SERVER, drop_refused=True), expected)

    def test_bad_part(self):
        for part in (0, 5, None, "4"):
            with self.subTest(part=part), self.assertRaises(ValueError):
                parse_accept_language("en", SERVER, part=part)


class HttpFilterTests(unittest.TestCase):
    def check(self, function, cases, server=SERVER):
        for header, expected in cases:
            with self.subTest(header=header):
                self.assertEqual(function(header, server), expected)

    def test_an_entry_of_any_length_matches_longer_tags(self):
        server = ["eng", "en-US", "en", "zh-Hant-TW", "zh-Hans-CN", "zh-Ha"]
        self.check(match_quality, [
            ("en", ["en-US", "en"]),
            ("zh-Hant", ["zh-Hant-TW"]),
            ("zh", ["zh-Hant-TW", "zh-Hans-CN", "zh-Ha"]),
            ("TW", []),
        ], server)

    def test_examples(self):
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
        for function in LIST_FUNCTIONS:
            with self.subTest(function=str(function)):
                self.assertEqual(function("", SERVER), [])
                self.assertEqual(function("en", []), [])

    def test_server_spelling_and_repeats(self):
        for function in LIST_FUNCTIONS:
            with self.subTest(function=str(function)):
                self.assertEqual(function("EN-us", ["en-US", "EN-US", "en-us"]), ["en-US"])

    def test_input_is_not_changed(self):
        server = ["fr-FR", "de", "en"]
        match_quality("en, *;q=0.1", server)
        self.assertEqual(server, ["fr-FR", "de", "en"])

    def test_bad_input_raises(self):
        for function in LIST_FUNCTIONS:
            for header, server in (("en_US", SERVER), ("en", ["*"]), ("en", [""]), ("en", ["en_US"]),
                                   ("en", "en")):
                with self.subTest(function=str(function), header=header, server=server):
                    with self.assertRaises(ValueError):
                        function(header, server)

    def test_early_parts_refuse_parameters(self):
        for function in PARTS[:3]:
            with self.subTest(function=str(function)):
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
                with self.subTest(function=str(function), server=server):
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


def reported_walk(tags, server, part):
    """Parts 1 to 3: walk the header, and for each entry look for the exact tag first."""
    placed = []
    for entry in tags:
        found = [tag for tag in server if tag == entry]
        if part >= 2 and entry != "*" and "-" not in entry:
            found += [tag for tag in server if tag.split("-")[0] == entry]
        if part >= 3 and entry == "*":
            found += server
        for tag in found:
            if tag not in placed:
                placed.append(tag)
    return placed


def reported_scores(entries, server, drop):
    """Part 4: compare every language with every entry, then pick the best one repeatedly."""
    rows = []
    for index, tag in enumerate(server):
        fits = []
        for position, (entry, quality) in enumerate(entries):
            level = 3 if entry == tag else 1 if entry == "*" else 0
            if not level and "-" not in entry and tag.startswith(entry + "-"):
                level = 2
            if level:
                fits.append((level, -position, quality))
        if fits:
            _, negated, quality = max(fits)
            if quality or not drop:
                rows.append((quality, negated, -index, tag))
    result = []
    while rows:
        best = max(rows)
        rows.remove(best)
        result.append(best[3])
    return result


def slow_walk(tags, server):
    """Variant 2 without scores: place every language at the first entry that covers it."""
    placed = []
    for entry in tags:
        for tag in server:
            if covers(entry, tag) and tag not in placed:
                placed.append(tag)
    return placed


def slow_quality(entries, server):
    """Variant 2: go through the scores from high to low and walk the header for each one."""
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
            for part in (1, 2, 3):
                self.assertEqual(
                    parse_accept_language(plain, server, part=part),
                    reported_walk(tags, server, part), (part, plain, server))
            self.assertEqual(match_quality(plain, server), slow_walk(tags, server), (plain, server))

            levels = [rng.choice(self.LEVELS) for _ in tags]
            header = ",".join(f"{t};q={text}" for t, (text, _) in zip(tags, levels))
            entries = [(t, value) for t, (_, value) in zip(tags, levels)]
            for drop in (False, True):
                self.assertEqual(
                    parse_accept_language(header, server, drop_refused=drop),
                    reported_scores(entries, server, drop), (header, server))
            self.assertEqual(
                match_quality(header, server), slow_quality(entries, server), (header, server)
            )

    def test_large_input(self):
        letters = "abcdefghij"
        server = [f"{a}{b}-{c}{d}" for a in letters for b in letters for c in letters for d in letters]
        header = ", ".join(f"{a}{b};q=0.{i % 9 + 1}" for i, (a, b) in
                           enumerate((a, b) for a in letters for b in letters))
        for function in (parse_accept_language, match_quality):
            ranked = function(header, server)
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
        for function in LIST_FUNCTIONS:
            for header, server in ((None, SERVER), (b"en", SERVER), (5, SERVER), ("en", [None]),
                                   ("en", [5])):
                with self.subTest(function=str(function), header=header, server=server):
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
        self.assertEqual(
            parse_accept_language("a-a;q=0.5, a;q=0.1", ["a-a", long_tag]), ["a-a", long_tag])
        self.assertEqual(lookup_language(long_tag, ["en", "a-a"], "en"), "en")


if __name__ == "__main__":
    unittest.main()
