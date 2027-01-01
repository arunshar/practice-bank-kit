"""Tests for m136. Run: practicebank test m136 --target solution"""

import itertools
import random
import unicodedata
import unittest

from solution import (
    HIDDEN,
    MASK,
    PLAIN,
    REVIEW,
    VISIBLE,
    WARN,
    Detector,
    Flag,
    PostApp,
    PostView,
    Rendered,
    ReviewItem,
    Rule,
    Segment,
    Threshold,
    to_segments,
)

RULES = [
    Rule("gun", "weapons", MASK),
    Rule("idiot", "harassment", WARN),
    Rule("free money", "scam", WARN),
    Rule("money", "spam", MASK),
]
SWAPS = {"0": "o", "1": "i", "3": "e", "$": "s", "@": "a"}


def is_word_char(ch):
    return unicodedata.category(ch)[0] in "LNM"


def brute_flags(text, rules):
    """Try every substring against every rule."""
    found = set()
    for start, end in itertools.combinations(range(len(text) + 1), 2):
        piece = text[start:end]
        if piece != piece.strip():
            continue
        if start > 0 and is_word_char(text[start - 1]) or end < len(text) and is_word_char(text[end]):
            continue
        words = [word.casefold() for word in piece.split()]
        for rule in rules:
            if words == [word.casefold() for word in rule.term.split()]:
                found.add(Flag(start, end, rule.policy, rule.action))
    return sorted(found)


def brute_segments(text, flags):
    """Decide each character by looking at every flag."""
    def kind(i):
        actions = {f.action for f in flags if f.start <= i < f.end}
        return MASK if MASK in actions else WARN if WARN in actions else PLAIN

    result = []
    for k, group in itertools.groupby(range(len(text)), key=kind):
        shown = ["*" if k == MASK and not text[i].isspace() else text[i] for i in group]
        result.append(Segment("".join(shown), k))
    return result


class FlagTests(unittest.TestCase):
    def setUp(self):
        self.detector = Detector(RULES)

    def test_example_1(self):
        text = "Sell my GUN, you idiot"
        flags = self.detector.find_flags(text)
        self.assertEqual(flags, [Flag(8, 11, "weapons", MASK), Flag(17, 22, "harassment", WARN)])
        self.assertEqual(to_segments(text, flags), [
            Segment("Sell my ", PLAIN), Segment("***", MASK),
            Segment(", you ", PLAIN), Segment("idiot", WARN)])

    def test_example_2_overlap(self):
        text = "Free  money now"
        flags = self.detector.find_flags(text)
        self.assertEqual(flags, [Flag(0, 11, "scam", WARN), Flag(6, 11, "spam", MASK)])
        self.assertEqual(to_segments(text, flags), [
            Segment("Free  ", WARN), Segment("*****", MASK), Segment(" now", PLAIN)])

    def test_example_3_word_edges(self):
        for text in ("begun", "guns", "gun2", "2gun", "g un", "free, money2", ""):
            self.assertEqual(self.detector.find_flags(text), [], text)
        for text in ("gun", "gun-free", "gun_free", "gun.", "gun\U0001F600"):
            self.assertEqual(self.detector.find_flags(text), [Flag(0, 3, "weapons", MASK)], text)

    def test_phrase_needs_whitespace_only(self):
        scam = Flag(0, 11, "scam", WARN)
        self.assertIn(scam, self.detector.find_flags("free\t\nmoney"))
        for text in ("free, money", "free-money", "freemoney", "free\u200b money", "free and money"):
            self.assertNotIn("scam", [f.policy for f in self.detector.find_flags(text)], text)

    def test_punctuation_before_phrase_does_not_matter(self):
        self.assertEqual(Detector([Rule("free money", "scam", WARN)]).find_flags("go! free money"),
                         [Flag(4, 14, "scam", WARN)])

    def test_term_spacing_and_case(self):
        detector = Detector([Rule("  Free \t MONEY ", "scam", WARN)])
        self.assertEqual(detector.find_flags("fReE money"), [Flag(0, 10, "scam", WARN)])

    def test_case_folding_keeps_positions(self):
        detector = Detector([Rule("stra\u00dfe", "x", WARN), Rule("gun", "weapons", MASK)])
        self.assertEqual(detector.find_flags("STRASSE gun"),
                         [Flag(0, 7, "x", WARN), Flag(8, 11, "weapons", MASK)])
        self.assertEqual(detector.find_flags("Stra\u00dfe gun"),
                         [Flag(0, 6, "x", WARN), Flag(7, 10, "weapons", MASK)])

    def test_combining_marks_belong_to_words(self):
        detector = Detector([Rule("cafe", "x", WARN), Rule("\u0939\u093f\u0928\u094d\u0926\u0940", "y", WARN)])
        self.assertEqual(detector.find_flags("cafe\u0301"), [])
        self.assertEqual(detector.find_flags("(\u0939\u093f\u0928\u094d\u0926\u0940)"), [Flag(1, 7, "y", WARN)])

    def test_nested_and_overlapping_terms(self):
        detector = Detector([Rule("a b", "p", WARN), Rule("b c", "q", MASK),
                             Rule("a b c", "r", WARN), Rule("b", "s", WARN)])
        self.assertEqual(detector.find_flags("a b c"), [
            Flag(0, 3, "p", WARN), Flag(0, 5, "r", WARN), Flag(2, 3, "s", WARN), Flag(2, 5, "q", MASK)])

    def test_repeated_rules_count_once(self):
        detector = Detector([Rule("gun", "weapons", MASK), Rule("GUN", "weapons", MASK),
                             Rule("gun", "weapons", WARN), Rule("gun", "ads", WARN)])
        self.assertEqual(detector.find_flags("gun"), [
            Flag(0, 3, "ads", WARN), Flag(0, 3, "weapons", MASK), Flag(0, 3, "weapons", WARN)])

    def test_no_rules(self):
        self.assertEqual(Detector([]).find_flags("gun"), [])

    def test_bad_rules(self):
        for rule in (Rule("", "p", WARN), Rule("  ", "p", WARN), Rule("e-mail", "p", WARN),
                     Rule("gun!", "p", WARN), Rule("gun", " ", WARN), Rule("gun", "p", "block"),
                     Rule("gun", "p", PLAIN)):
            with self.assertRaises(ValueError, msg=repr(rule)):
                Detector([rule])

    def test_random_against_brute_force(self):
        rng = random.Random(136)
        terms = ["a", "b", "a b", "b a", "a a", "ab", "a b a", "1"]
        for _ in range(1500):
            rules = [Rule(rng.choice(terms), rng.choice("pq"), rng.choice([WARN, MASK]))
                     for _ in range(rng.randint(0, 5))]
            text = "".join(rng.choice("aAbB1  \n,_") for _ in range(rng.randint(0, 11)))
            flags = Detector(rules).find_flags(text)
            self.assertEqual(flags, brute_flags(text, rules), (text, rules))
            self.assertEqual(to_segments(text, flags), brute_segments(text, flags), (text, rules))


class SegmentTests(unittest.TestCase):
    def test_empty_and_plain(self):
        self.assertEqual(to_segments("", []), [])
        self.assertEqual(to_segments("hi", []), [Segment("hi", PLAIN)])

    def test_mask_keeps_whitespace(self):
        self.assertEqual(to_segments("a b\nc", [Flag(0, 5, "p", MASK)]), [Segment("* *\n*", MASK)])

    def test_mask_beats_warn(self):
        flags = [Flag(0, 6, "p", WARN), Flag(2, 4, "q", MASK)]
        expected = [Segment("ab", WARN), Segment("**", MASK), Segment("ef", WARN)]
        self.assertEqual(to_segments("abcdef", flags), expected)
        self.assertEqual(to_segments("abcdef", flags[::-1]), expected)

    def test_touching_runs(self):
        self.assertEqual(to_segments("abcd", [Flag(0, 2, "p", WARN), Flag(2, 4, "q", WARN)]),
                         [Segment("abcd", WARN)])
        self.assertEqual(to_segments("abcd", [Flag(0, 2, "p", WARN), Flag(2, 4, "q", MASK)]),
                         [Segment("ab", WARN), Segment("**", MASK)])

    def test_bad_flags(self):
        for flag in (Flag(-1, 1, "p", WARN), Flag(0, 3, "p", WARN), Flag(1, 1, "p", WARN),
                     Flag(2, 1, "p", WARN), Flag(0, 1, "p", PLAIN)):
            with self.assertRaises(ValueError, msg=repr(flag)):
                to_segments("ab", [flag])

    def test_random_overlaps(self):
        rng = random.Random(7)
        for _ in range(600):
            text = "".join(rng.choice("ab \n") for _ in range(rng.randint(1, 12)))
            flags = []
            for _ in range(rng.randint(0, 5)):
                start = rng.randrange(len(text))
                flags.append(Flag(start, rng.randint(start + 1, len(text)), "p", rng.choice([WARN, MASK])))
            self.assertEqual(to_segments(text, flags), brute_segments(text, flags), (text, flags))


class PostAppTests(unittest.TestCase):
    def setUp(self):
        self.app = PostApp(RULES)

    def test_example_4(self):
        first = self.app.create_post("ana", "Hello all")
        self.assertEqual(first, PostView(1, "ana", VISIBLE, (Segment("Hello all", PLAIN),), ()))
        second = self.app.create_post("bo", "free money")
        self.assertEqual(second, PostView(
            2, "bo", VISIBLE, (Segment("free ", WARN), Segment("*****", MASK)), ("scam",)))
        self.assertEqual(self.app.feed(), [second, first])
        self.assertEqual(self.app.feed(1), [second])
        self.assertEqual([self.app.get_post(1), self.app.get_post(2)], [first, second])

    def test_warning_stays_when_a_mask_covers_it(self):
        app = PostApp([Rule("gun", "weapons", MASK), Rule("gun", "ads", WARN), Rule("gun", "b", WARN)])
        self.assertEqual(app.preview("gun gun"), Rendered(
            (Segment("***", MASK), Segment(" ", PLAIN), Segment("***", MASK)), ("ads", "b")))

    def test_masked_text_is_not_in_the_view(self):
        view = self.app.create_post("ana", "my gun")
        self.assertNotIn("gun", repr(view))
        self.assertNotIn("gun", repr(self.app.feed()))

    def test_preview_stores_nothing(self):
        self.assertEqual(self.app.preview(""), Rendered((), ()))
        self.assertEqual(self.app.preview("idiot"), Rendered((Segment("idiot", WARN),), ("harassment",)))
        self.assertEqual(self.app.feed(), [])
        self.assertEqual(self.app.create_post("ana", "x").post_id, 1)

    def test_bad_input(self):
        for author, text in (("", "hi"), (" ", "hi"), ("ana", ""), ("ana", " \n")):
            with self.assertRaises(ValueError):
                self.app.create_post(author, text)
        self.assertEqual(self.app.create_post("ana", "hi").post_id, 1)
        for post_id in (0, 2, -1):
            with self.assertRaises(KeyError):
                self.app.get_post(post_id)
            with self.assertRaises(KeyError):
                self.app.moderate(post_id, True)
        with self.assertRaises(ValueError):
            self.app.feed(-1)
        self.assertEqual(self.app.feed(0), [])

    def test_without_a_scorer_nothing_waits(self):
        self.app.create_post("ana", "gun")
        self.assertIsNone(self.app.next_review())


class ReviewTests(unittest.TestCase):
    """The fake scorer reads the scores that each test puts in a table."""

    LIMITS = {"weapons": Threshold(0.5, 0.9), "scam": Threshold(0.3, 0.8)}

    def setUp(self):
        self.scores = {}
        self.app = PostApp(RULES, lambda text: self.scores[text], self.LIMITS)

    def post(self, text, weapons=0.0, scam=0.0):
        self.scores[text] = {"weapons": weapons, "scam": scam}
        return self.app.create_post("ana", text)

    def test_example_5(self):
        self.assertEqual(self.post("a", 0.49, 0.29).status, VISIBLE)
        self.assertEqual(self.post("b", 0.5, 0.0).status, REVIEW)
        self.assertEqual(self.post("c", 0.6, 0.7).status, REVIEW)
        self.assertEqual(self.post("d", 0.9, 0.0), PostView(4, "ana", HIDDEN, (), ()))
        self.assertEqual([v.post_id for v in self.app.feed()], [3, 2, 1])
        self.assertEqual(self.app.next_review(), ReviewItem(3, "c", 0.7, ("scam", "weapons")))
        self.assertEqual(self.app.moderate(3, False).status, HIDDEN)
        self.assertEqual(self.app.next_review(), ReviewItem(2, "b", 0.5, ("weapons",)))
        self.assertEqual(self.app.moderate(2, True).status, VISIBLE)
        self.assertIsNone(self.app.next_review())
        self.assertEqual([v.post_id for v in self.app.feed()], [2, 1])

    def test_limits_are_per_policy(self):
        self.assertEqual(self.post("a", weapons=0.8).status, REVIEW)
        self.assertEqual(self.post("b", scam=0.8).status, HIDDEN)
        self.assertEqual(self.post("c", weapons=0.3).status, VISIBLE)
        self.assertEqual(self.post("d", scam=0.3).status, REVIEW)

    def test_hiding_beats_review(self):
        self.assertEqual(self.post("a", 0.95, 0.5).status, HIDDEN)
        self.assertIsNone(self.app.next_review())

    def test_review_score_ignores_policies_outside_the_band(self):
        self.post("a", weapons=0.45, scam=0.3)
        self.assertEqual(self.app.next_review(), ReviewItem(1, "a", 0.3, ("scam",)))

    def test_equal_limits_leave_no_review_band(self):
        app = PostApp([], lambda text: {"p": float(text)}, {"p": Threshold(0.5, 0.5)})
        self.assertEqual(app.create_post("ana", "0.5").status, HIDDEN)
        self.assertEqual(app.create_post("ana", "0.49").status, VISIBLE)

    def test_queue_order(self):
        self.post("a", 0.6)
        self.post("b", 0.7)
        self.post("c", 0.7)
        self.assertEqual(self.app.next_review().post_id, 2)
        self.assertEqual(self.app.next_review().post_id, 2)  # reading does not remove
        self.app.moderate(2, True)
        self.assertEqual(self.app.next_review().post_id, 3)
        self.app.moderate(1, True)  # a decision outside the queue order
        self.app.moderate(3, False)
        self.assertIsNone(self.app.next_review())

    def test_scorer_failures_go_last(self):
        nan = float("nan")
        bad = [RuntimeError, {"weapons": 0.1}, {"weapons": 1.1, "scam": 0}, {"weapons": nan, "scam": 0},
               {"weapons": -0.1, "scam": 0}, None]

        def scorer(text):
            result = bad[int(text)] if text.isdecimal() else {"weapons": 0.5, "scam": 0.0}
            if result is RuntimeError:
                raise RuntimeError("model is down")
            return result

        app = PostApp(RULES, scorer, self.LIMITS)
        for i in range(len(bad)):
            self.assertEqual(app.create_post("ana", str(i)).status, REVIEW)
        app.create_post("ana", "scored")
        self.assertEqual(app.next_review(), ReviewItem(7, "scored", 0.5, ("weapons",)))
        app.moderate(7, True)
        self.assertEqual(app.next_review(), ReviewItem(1, "0", None, ()))

    def test_extra_policies_are_ignored(self):
        app = PostApp([], lambda text: {"p": 0.1, "other": 9.0}, {"p": Threshold(0.5, 0.9)})
        self.assertEqual(app.create_post("ana", "x").status, VISIBLE)

    def test_people_can_change_any_post(self):
        self.post("gun", weapons=1.0)
        view = self.app.moderate(1, True)
        self.assertEqual(view, PostView(1, "ana", VISIBLE, (Segment("***", MASK),), ()))
        self.assertEqual(self.app.moderate(1, False).status, HIDDEN)

    def test_waiting_posts_stay_visible_and_masked(self):
        self.post("my gun", weapons=0.6)
        self.assertEqual(self.app.feed()[0].segments, (Segment("my ", PLAIN), Segment("***", MASK)))
        self.assertEqual(self.app.next_review().text, "my gun")

    def test_bad_configuration(self):
        scorer = lambda text: {}  # noqa: E731
        for args in ((scorer, None), (None, {})):
            with self.assertRaises(ValueError):
                PostApp(RULES, *args)
        for limit in (Threshold(0.9, 0.5), Threshold(-0.1, 0.5), Threshold(0.5, 1.1), Threshold(float("nan"), 1)):
            with self.assertRaises(ValueError):
                PostApp(RULES, scorer, {"p": limit})
        PostApp(RULES, scorer, {"p": Threshold(0, 1)})


class ReplaceRulesTests(unittest.TestCase):
    def test_example_6(self):
        app = PostApp(RULES)
        for text in ("my gun", "nice day", "what an idiot"):
            app.create_post("ana", text)
        new = [Rule("gun", "weapons", WARN), Rule("idiot", "harassment", WARN), Rule("day", "x", MASK)]
        self.assertEqual(app.replace_rules(new), [1, 2])
        self.assertEqual(app.get_post(1).segments, (Segment("my ", PLAIN), Segment("gun", WARN)))
        self.assertEqual(app.get_post(1).warnings, ("weapons",))
        self.assertEqual(app.get_post(2).segments, (Segment("nice ", PLAIN), Segment("***", MASK)))
        self.assertEqual(app.replace_rules(new), [])
        self.assertEqual(app.preview("day").segments, (Segment("***", MASK),))

    def test_a_new_policy_name_is_a_change(self):
        app = PostApp([Rule("gun", "weapons", WARN)])
        app.create_post("ana", "gun")
        self.assertEqual(app.replace_rules([Rule("gun", "ads", WARN)]), [1])
        self.assertEqual(app.get_post(1).warnings, ("ads",))

    def test_a_bad_rule_changes_nothing(self):
        app = PostApp(RULES)
        app.create_post("ana", "gun")
        with self.assertRaises(ValueError):
            app.replace_rules([Rule("day", "x", MASK), Rule("", "x", MASK)])
        self.assertEqual(app.get_post(1).segments, (Segment("***", MASK),))
        self.assertEqual(app.preview("day").segments, (Segment("day", PLAIN),))

    def test_status_survives_and_hidden_posts_are_not_reported(self):
        app = PostApp(RULES)
        app.create_post("ana", "gun")
        app.create_post("ana", "gun gun")
        app.moderate(1, False)
        self.assertEqual(app.replace_rules([]), [2])
        self.assertEqual(app.get_post(1), PostView(1, "ana", HIDDEN, (), ()))
        self.assertEqual(app.moderate(1, True).segments, (Segment("gun", PLAIN),))


class LookalikeTests(unittest.TestCase):
    def setUp(self):
        self.detector = Detector([Rule("gun", "weapons", MASK), Rule("guns", "weapons", MASK),
                                  Rule("free money", "scam", WARN), Rule("ak1", "weapons", MASK)], SWAPS)

    def policies(self, text):
        return [(f.start, f.end, f.policy) for f in self.detector.find_flags(text)]

    def test_example_7(self):
        text = "fr33 m0n\u200bey"
        table = {"0": "o", "3": "e", "$": "s"}
        flags = Detector([Rule("free money", "scam", WARN)], table).find_flags(text)
        self.assertEqual(flags, [Flag(0, 11, "scam", WARN)])
        self.assertEqual(to_segments(text, flags), [Segment(text, WARN)])
        self.assertEqual(Detector(RULES).find_flags(text), [])
        both = Detector([Rule("gun", "weapons", MASK), Rule("guns", "weapons", MASK)], table)
        self.assertEqual(both.find_flags("gun$"), [Flag(0, 3, "weapons", MASK), Flag(0, 4, "weapons", MASK)])

    def test_both_readings_are_kept_once(self):
        self.assertEqual(self.policies("gun"), [(0, 3, "weapons")])
        self.assertEqual(self.policies("gun$"), [(0, 3, "weapons"), (0, 4, "weapons")])

    def test_hidden_characters_at_the_edges(self):
        self.assertEqual(self.policies("\u200bg\u00adun\u200b"), [(1, 5, "weapons")])

    def test_terms_are_swapped_too(self):
        self.assertEqual(self.policies("ak1"), [(0, 3, "weapons")])
        self.assertEqual(self.policies("a\u200bk1"), [(0, 4, "weapons")])
        self.assertEqual(self.policies("aki"), [(0, 3, "weapons")])  # the accepted false positive

    def test_spaced_letters_are_not_found(self):
        self.assertEqual(self.policies("g u n"), [])
        self.assertEqual(self.policies("g.u.n"), [])

    def test_hidden_character_between_the_words_of_a_phrase(self):
        # Even an empty table turns the second reading on, and that reading skips hidden characters.
        detector = Detector([Rule("free money", "scam", WARN)], {})
        for text in ("free\u200b money", "free \u200bmoney", "free\u00ad \u2060 money"):
            self.assertEqual(detector.find_flags(text), [Flag(0, len(text), "scam", WARN)], ascii(text))
        self.assertEqual(detector.find_flags("free\u200bmoney"), [])  # no space is left between the words

    def test_keys_are_exact_and_rules_may_come_from_a_generator(self):
        rules = (Rule(term, "p", MASK) for term in ("bill", "free money"))
        detector = Detector(rules, {"l": "i"})
        self.assertEqual(detector.find_flags("biil"), [Flag(0, 4, "p", MASK)])
        self.assertEqual(detector.find_flags("BILL"), [Flag(0, 4, "p", MASK)])
        self.assertEqual(detector.find_flags("biLl"), [Flag(0, 4, "p", MASK)])
        self.assertEqual(detector.find_flags("biLi"), [])  # L stays L in the second reading

    def test_bad_tables(self):
        for table in ({"ab": "c"}, {"": "c"}, {"a": "bc"}, {"a": ""}, {"a": "!"}):
            with self.assertRaises(ValueError, msg=repr(table)):
                Detector([], table)

    def test_app_uses_the_table_before_and_after_new_rules(self):
        app = PostApp(RULES, lookalikes=SWAPS)
        self.assertEqual(app.create_post("ana", "1diot").warnings, ("harassment",))
        self.assertEqual(app.replace_rules([Rule("idiot", "insult", WARN)]), [1])
        self.assertEqual(app.get_post(1).warnings, ("insult",))

    def test_random_readings(self):
        rng = random.Random(99)
        table = {"0": "a", "$": "b"}
        for _ in range(500):
            rules = [Rule(rng.choice(["a", "b", "ab", "a b", "ba"]), "p", rng.choice([WARN, MASK]))
                     for _ in range(rng.randint(1, 3))]
            text = "".join(rng.choice("aAb0$ ,") for _ in range(rng.randint(0, 9)))
            clean = "".join(table.get(ch, ch) for ch in text)
            expected = sorted(set(brute_flags(text, rules)) | set(brute_flags(clean, rules)))
            self.assertEqual(Detector(rules, table).find_flags(text), expected, (text, rules))


class RandomAppTests(unittest.TestCase):
    """Compare the app with a model that recomputes everything from the history."""

    def test_random_histories(self):
        rng = random.Random(2026)
        vocabulary = ["gun", "idiot", "free", "money", "day", "ok"]
        limits = {"p": Threshold(0.4, 0.8)}
        for _ in range(120):
            table = {}
            app = PostApp(RULES, lambda text: table[text], limits)
            rules, posts = list(RULES), []  # each post is [text, status, score]

            def view(i):
                text, status, _ = posts[i]
                if status == HIDDEN:
                    return PostView(i + 1, "ana", HIDDEN, (), ())
                flags = brute_flags(text, rules)
                warnings = tuple(sorted({f.policy for f in flags if f.action == WARN}))
                return PostView(i + 1, "ana", status, tuple(brute_segments(text, flags)), warnings)

            for _ in range(rng.randint(1, 14)):
                roll = rng.random()
                if roll < 0.55 or not posts:
                    text = " ".join(rng.choices(vocabulary, k=rng.randint(1, 3)))
                    score = rng.choice([0.0, 0.3, 0.4, 0.6, 0.7, 0.8, 1.0])
                    table[text] = {"p": score}
                    status = HIDDEN if score >= 0.8 else REVIEW if score >= 0.4 else VISIBLE
                    posts.append([text, status, score])
                    self.assertEqual(app.create_post("ana", text), view(len(posts) - 1))
                elif roll < 0.8:
                    i, keep = rng.randrange(len(posts)), rng.random() < 0.5
                    posts[i][1] = VISIBLE if keep else HIDDEN
                    self.assertEqual(app.moderate(i + 1, keep), view(i))
                else:
                    before = [view(i) for i in range(len(posts))]
                    rules = [Rule(w, rng.choice("xy"), rng.choice([WARN, MASK]))
                             for w in rng.sample(vocabulary, rng.randint(0, 4))]
                    after = [view(i) for i in range(len(posts))]
                    changed = [i + 1 for i in range(len(posts)) if before[i] != after[i]]
                    self.assertEqual(app.replace_rules(rules), changed)
                shown = [view(i) for i in range(len(posts)) if posts[i][1] != HIDDEN][::-1]
                limit = rng.randint(0, 6)
                self.assertEqual(app.feed(limit), shown[:limit])
                waiting = sorted((-score, i) for i, (_, s, score) in enumerate(posts) if s == REVIEW)
                item = app.next_review()
                self.assertEqual(None if item is None else item.post_id - 1, waiting[0][1] if waiting else None)


if __name__ == "__main__":
    unittest.main()
