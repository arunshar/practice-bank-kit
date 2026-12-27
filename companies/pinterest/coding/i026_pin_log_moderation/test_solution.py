"""Tests for i026: pin log moderation alerts."""

import itertools
import random
import unittest

from solution import Alert, LogEntry, PinLogMonitor, pin_log_alerts

USERS = {"ana", "ben"}
PHRASES = {"free money", "click here"}


def word_char(char):
    return char.isalnum() or char == "_"


def brute_matches(text, phrases, ignore_case=False, whole_words=False):
    """Try every phrase at every start position."""
    if ignore_case:
        text = text.casefold()
    found = set()
    for phrase in phrases:
        needle = phrase.casefold() if ignore_case else phrase
        for start in range(len(text) - len(needle) + 1):
            end = start + len(needle)
            if text[start:end] != needle:
                continue
            if whole_words:
                if start > 0 and word_char(text[start - 1]):
                    continue
                if end < len(text) and word_char(text[end]):
                    continue
            found.add(phrase)
    return sorted(found)


class BaseTests(unittest.TestCase):
    def setUp(self):
        self.monitor = PinLogMonitor(USERS, PHRASES)

    def test_question_examples(self):
        entries = [
            LogEntry("ana", "get free money now"),
            LogEntry("cat", "get free money now"),
            LogEntry("ben", "garden ideas"),
            LogEntry("ben", "click here for free money"),
            LogEntry("ana", "free  money"),
            LogEntry("ana", "Free money"),
        ]
        expected = [
            Alert(0, "ana", "get free money now"),
            Alert(3, "ben", "click here for free money"),
        ]
        self.assertEqual(list(self.monitor.alerts(entries)), expected)
        self.assertEqual(pin_log_alerts(entries, USERS, PHRASES), expected)

    def test_check_needs_both_conditions(self):
        self.assertTrue(self.monitor.check("ana", "free money"))
        self.assertFalse(self.monitor.check("cat", "free money"))
        self.assertFalse(self.monitor.check("ana", "free"))
        self.assertFalse(self.monitor.check("cat", "free"))

    def test_has_banned_phrase_ignores_user(self):
        self.assertTrue(PinLogMonitor([], ["x"]).has_banned_phrase("axb"))

    def test_user_match_is_exact(self):
        self.assertFalse(self.monitor.check("an", "free money"))
        self.assertFalse(self.monitor.check("Ana", "free money"))
        self.assertFalse(self.monitor.check("ana ", "free money"))

    def test_phrase_at_start_end_and_inside_word(self):
        monitor = PinLogMonitor(["u"], ["spam"])
        for text in ("spam", "spam x", "x spam", "xspamx"):
            self.assertTrue(monitor.check("u", text), text)
        for text in ("", "spa", "pam", "sp am"):
            self.assertFalse(monitor.check("u", text), text)

    def test_phrase_found_after_failed_longer_prefix(self):
        self.assertTrue(PinLogMonitor([], ["abcd", "bc"]).has_banned_phrase("abcx"))
        self.assertTrue(PinLogMonitor([], ["aab"]).has_banned_phrase("aaab"))
        self.assertTrue(
            PinLogMonitor([], ["abcabd", "zz"]).has_banned_phrase("abcabcabd")
        )
        self.assertTrue(PinLogMonitor([], ["abcde", "cd"]).has_banned_phrase("abcdx"))

    def test_empty_sets(self):
        self.assertFalse(PinLogMonitor([], PHRASES).check("ana", "free money"))
        self.assertFalse(PinLogMonitor(USERS, []).check("ana", "free money"))
        self.assertEqual(pin_log_alerts([], USERS, PHRASES), [])

    def test_equal_entries_each_give_an_alert(self):
        entries = [LogEntry("ana", "click here")] * 2
        self.assertEqual([a.index for a in self.monitor.alerts(entries)], [0, 1])

    def test_alert_comes_before_next_entry_is_read(self):
        read = []

        def endless():
            for number in itertools.count():
                read.append(number)
                yield LogEntry("ana", "free money" if number % 3 == 2 else "ok")

        stream = self.monitor.alerts(endless())
        self.assertEqual(next(stream).index, 2)
        self.assertEqual(read, [0, 1, 2])
        self.assertEqual(next(stream).index, 5)
        self.assertEqual(read, [0, 1, 2, 3, 4, 5])

    def test_sets_are_copied(self):
        users, phrases = {"ana"}, {"bad"}
        monitor = PinLogMonitor(users, phrases)
        users.clear()
        phrases.add("good")
        self.assertTrue(monitor.check("ana", "bad"))
        self.assertFalse(monitor.check("ana", "good"))

    def test_monitors_do_not_share_state(self):
        PinLogMonitor(["u"], ["one"])
        self.assertFalse(PinLogMonitor(["u"], ["two"]).check("u", "one"))

    def test_non_ascii(self):
        self.assertTrue(PinLogMonitor([], ["数据"]).has_banned_phrase("大数据库"))


class ValidationTests(unittest.TestCase):
    def test_bad_collections(self):
        for bad in ("abc", b"abc", None, 5, [1], ["ok", None]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    PinLogMonitor(bad, ["x"])
                with self.assertRaises(ValueError):
                    PinLogMonitor(["x"], bad)

    def test_empty_phrase(self):
        with self.assertRaises(ValueError):
            PinLogMonitor(["u"], ["ok", ""])

    def test_space_phrase_is_allowed(self):
        self.assertTrue(PinLogMonitor([], [" "]).has_banned_phrase("a b"))

    def test_bad_entry_values(self):
        monitor = PinLogMonitor(["u"], ["x"])
        for user, text in ((None, "x"), (1, "x"), ("u", None), ("other", 3)):
            with self.subTest(user=user, text=text), self.assertRaises(ValueError):
                monitor.check(user, text)
        for method in (monitor.has_banned_phrase, monitor.matched_phrases):
            with self.assertRaises(ValueError):
                method(None)

    def test_bad_entry_raises_when_reached(self):
        monitor = PinLogMonitor(["u"], ["x"])
        for bad in ({"user": "u", "text": "x"}, "ux", ("u",), ("u", "x", 1), None):
            with self.subTest(bad=bad):
                stream = monitor.alerts([LogEntry("u", "x"), bad])
                self.assertEqual(next(stream), Alert(0, "u", "x"))
                with self.assertRaises(ValueError):
                    next(stream)


class VariantTests(unittest.TestCase):
    def test_matched_phrases(self):
        monitor = PinLogMonitor(USERS, PHRASES)
        self.assertEqual(
            monitor.matched_phrases("click here for free money"),
            ["click here", "free money"],
        )
        self.assertEqual(monitor.matched_phrases("garden"), [])

    def test_nested_and_repeated_matches(self):
        monitor = PinLogMonitor([], ["she", "he", "hers", "e", "his", "he"])
        self.assertEqual(monitor.matched_phrases("ushers she"), ["e", "he", "hers", "she"])
        # The short phrase matches first, and the long one ends on it later.
        monitor = PinLogMonitor([], ["b", "ab", "cab"])
        self.assertEqual(monitor.matched_phrases("b ab cab"), ["ab", "b", "cab"])

    def test_ignore_case(self):
        monitor = PinLogMonitor(["u"], ["Free Money", "free money"], ignore_case=True)
        self.assertTrue(monitor.check("u", "FREE monEY"))
        self.assertFalse(monitor.check("U", "free money"))
        self.assertEqual(
            monitor.matched_phrases("get FREE MONEY"), ["Free Money", "free money"]
        )
        self.assertTrue(
            PinLogMonitor([], ["STRASSE"], ignore_case=True).has_banned_phrase("straße")
        )

    def test_whole_words(self):
        monitor = PinLogMonitor(["u"], ["spam"], whole_words=True)
        for text in ("spam", "no spam!", "(spam)", "spammer spam", "spam-free"):
            self.assertTrue(monitor.check("u", text), text)
        for text in ("spammer", "xspam", "spam_1", "_spam", "spam2", "éspam"):
            self.assertFalse(monitor.check("u", text), text)

    def test_whole_words_shorter_phrase_can_win(self):
        # "x-ab" is blocked on its left side, but "ab" is not.
        monitor = PinLogMonitor([], ["x-ab", "ab"], whole_words=True)
        self.assertEqual(monitor.matched_phrases("yx-ab"), ["ab"])
        self.assertTrue(monitor.has_banned_phrase("yx-ab"))
        # The first "ab" is blocked, so the second one must still be found.
        self.assertEqual(monitor.matched_phrases("yab ab"), ["ab"])

    def test_whole_words_with_punctuation_phrase(self):
        monitor = PinLogMonitor([], ["#sale"], whole_words=True)
        self.assertTrue(monitor.has_banned_phrase("big #sale"))
        self.assertFalse(monitor.has_banned_phrase("big#sale"))

    def test_both_options(self):
        monitor = PinLogMonitor([], ["Spam"], ignore_case=True, whole_words=True)
        self.assertTrue(monitor.has_banned_phrase("SPAM."))
        self.assertFalse(monitor.has_banned_phrase("SPAMMER"))


class RandomAndLargeTests(unittest.TestCase):
    def test_random_against_brute_force(self):
        rng = random.Random(26)
        for _ in range(4000):
            alphabet = rng.choice(["ab", "abc", "aB b", "aA_ -"])

            def word(low, high):
                return "".join(rng.choices(alphabet, k=rng.randint(low, high)))

            phrases = [word(1, 5) for _ in range(rng.randint(0, 6))]
            options = {
                "ignore_case": rng.random() < 0.5,
                "whole_words": rng.random() < 0.5,
            }
            users = rng.sample(["p", "q", "r"], rng.randint(0, 3))
            monitor = PinLogMonitor(users, phrases, **options)
            entries = [
                LogEntry(rng.choice("pqr"), word(0, 14))
                for _ in range(rng.randint(0, 5))
            ]
            expected = []
            for index, (user, text) in enumerate(entries):
                matches = brute_matches(text, phrases, **options)
                self.assertEqual(
                    monitor.matched_phrases(text), matches, (text, phrases, options)
                )
                self.assertEqual(monitor.has_banned_phrase(text), bool(matches))
                if user in users and matches:
                    expected.append(Alert(index, user, text))
            self.assertEqual(list(monitor.alerts(entries)), expected)

    def test_long_text_with_many_near_misses(self):
        phrases = ["a" * size + "b" for size in range(1, 501)]
        monitor = PinLogMonitor(["u"], phrases)
        text = "a" * 200_000
        self.assertFalse(monitor.check("u", text))
        self.assertTrue(monitor.check("u", text + "b"))
        self.assertEqual(monitor.matched_phrases(text + "b"), sorted(phrases))

    def test_many_nested_phrases_and_many_matches(self):
        phrases = ["a" * size for size in range(1, 501)]
        monitor = PinLogMonitor([], phrases)
        self.assertEqual(monitor.matched_phrases("a" * 200_000), sorted(phrases))

    def test_one_very_long_phrase(self):
        monitor = PinLogMonitor([], ["a" * 50_000])
        self.assertFalse(monitor.has_banned_phrase("a" * 49_999))
        self.assertTrue(monitor.has_banned_phrase("b" + "a" * 50_000))


class AdversarialTests(unittest.TestCase):
    def test_word_check_at_both_text_borders(self):
        # The blocking neighbor is the very first or the very last character.
        monitor = PinLogMonitor([], ["ab"], whole_words=True)
        for text in ("xab", "abx", "xabx", "ab_", "1ab"):
            self.assertFalse(monitor.has_banned_phrase(text), text)
        for text in ("-ab", "ab-", "-ab-"):
            self.assertTrue(monitor.has_banned_phrase(text), text)

    def test_non_ascii_digits_are_word_characters(self):
        monitor = PinLogMonitor([], ["spam"], whole_words=True)
        for digit in "\u0663\uff13\u00b2":
            self.assertFalse(monitor.has_banned_phrase("spam" + digit))
            self.assertFalse(monitor.has_banned_phrase(digit + "spam"))

    def test_folding_that_changes_the_length(self):
        monitor = PinLogMonitor([], ["s x"], ignore_case=True, whole_words=True)
        self.assertFalse(monitor.has_banned_phrase("\u00df x"))  # folds to "ss x"
        monitor = PinLogMonitor([], ["\u00df", "SS"], ignore_case=True)
        self.assertEqual(monitor.matched_phrases("Strasse"), ["SS", "\u00df"])

    def test_empty_user_name_and_empty_text(self):
        monitor = PinLogMonitor([""], ["x"])
        self.assertTrue(monitor.check("", "x"))
        self.assertFalse(monitor.check("", ""))


if __name__ == "__main__":
    unittest.main()
