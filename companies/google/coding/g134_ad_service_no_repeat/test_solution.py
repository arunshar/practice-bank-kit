"""Tests for g134. They import only public names from the module solution."""

import random
import tracemalloc
import unittest

from solution import AdService, GapAdService, KeyedAdService

BASE_RULES = (
    ("base", AdService),
    ("keyed", KeyedAdService),
    ("gap 1", lambda: GapAdService(1)),
)


def play(service, steps):
    """Run steps: a pair is an insert, and an int is that many reads."""
    shown = []
    for step in steps:
        if isinstance(step, int):
            shown.extend(service.GetAd() for _ in range(step))
        else:
            service.InsertAd(*step)
    return ["-" if content is None else content for content in shown]


class SlowService:
    """A direct reading of the rules over a plain list of ads."""

    def __init__(self, gap=1, repeat_only=False, remove_at_zero=False, keyed=False):
        self.ads = []  # [content, score, number], in the order of arrival
        self.served = []  # numbers (or contents, when keyed) of past servings
        self.gap, self.repeat_only = gap, repeat_only
        self.remove_at_zero, self.keyed = remove_at_zero, keyed
        self.number = 0

    def name(self, ad):
        return ad[0] if self.keyed else ad[2]

    def InsertAd(self, content, score):
        if self.keyed:
            for ad in self.ads:
                if ad[0] == content:
                    ad[1] = score
                    return
        self.number += 1
        self.ads.append([content, score, self.number])

    def RemoveAd(self, content):
        before = len(self.ads)
        self.ads = [ad for ad in self.ads if ad[0] != content]
        return len(self.ads) < before

    def GetAd(self):
        recent = self.served[max(0, len(self.served) - self.gap):]
        allowed = [ad for ad in self.ads if self.name(ad) not in recent]
        if not allowed and self.repeat_only and len(self.ads) == 1:
            allowed = self.ads
        if not allowed:
            return None
        best = max(ad[1] for ad in allowed)
        chosen = next(ad for ad in allowed if ad[1] == best)
        chosen[1] -= 1
        self.served.append(self.name(chosen))
        if self.remove_at_zero and chosen[1] == 0:
            self.ads.remove(chosen)
        return chosen[0]


class BaseRules(unittest.TestCase):
    def check(self, steps, expected):
        for name, make in BASE_RULES:
            with self.subTest(service=name, steps=steps):
                self.assertEqual("".join(play(make(), steps)), expected)

    def test_question_examples(self):
        self.check([("A", 10), ("B", 8), 5], "ABABA")
        self.check([("A", 5), ("B", 5), 3], "ABA")
        self.check([("A", 3), ("B", 3), ("C", 2), 5], "ABABC")
        self.check([("A", 10), ("B", 9), 1, ("C", 100), 2], "ACA")
        self.check([("A", 4), 2, ("B", 1), 2], "A-BA")

    def test_no_ads(self):
        self.check([2, ("A", 1), 2], "--A-")

    def test_empty_call_does_not_lower_the_score(self):
        # A stays at 4 during the empty calls, so it beats C at 3 after B.
        self.check([("A", 5), 6, ("B", 9), ("C", 3), 2], "A-----BA")
        self.check([("A", 5), 6, ("B", 9), ("C", 4), 2], "A-----BA")
        self.check([("A", 5), 6, ("B", 9), ("D", 5), 2], "A-----BD")

    def test_score_is_lowered_before_the_next_choice(self):
        # After one serving, A ties with C at 4, and A was added first.
        self.check([("A", 5), ("B", 4), ("C", 4), 3], "ABA")
        # C was added first here, so C wins the same tie.
        self.check([("C", 4), ("A", 5), ("B", 5), 3], "ABC")

    def test_tie_uses_arrival_and_not_the_content(self):
        self.check([("Z", 1), ("A", 1), 2], "ZA")
        self.check([("C", 7), ("B", 7), ("A", 7), 3], "CBA")

    def test_ad_that_was_held_back_returns_to_a_tie(self):
        # A and C are both at 2 when A may be served again, and A was added first.
        self.check([("A", 3), ("B", 2), 1, ("C", 2), 3], "ABAC")
        # The ad that was added last wins as soon as its score is higher.
        self.check([("A", 3), ("B", 2), 1, ("C", 3), 3], "ACAB")

    def test_scores_below_zero(self):
        self.check([("A", 0), ("B", -1), 4], "ABAB")
        self.check([("A", -5), ("B", -6), ("C", -6), 4], "ABAC")

    def test_new_best_ad_arrives_while_another_is_blocked(self):
        # A falls to 0 after its second serving, so B at 1 follows the second D.
        self.check([("A", 2), ("B", 1), 1, ("C", 1), ("D", 9), 4], "ADADB")

    def test_many_ads(self):
        rng = random.Random(1)
        scores = list(range(0, 200_000, 2))
        rng.shuffle(scores)
        for name, make in BASE_RULES:
            with self.subTest(service=name):
                service = make()
                for score in scores:
                    service.InsertAd(str(score), score)
                # Two ads trade places until both fall to the third score.
                got = [service.GetAd() for _ in range(50_000)]
                self.assertEqual(got[:4], ["199998", "199996", "199998", "199996"])
                self.assertTrue(all(a != b for a, b in zip(got, got[1:])))

    def test_services_do_not_share_state(self):
        for name, make in BASE_RULES:
            with self.subTest(service=name):
                first, second = make(), make()
                first.InsertAd("A", 1)
                self.assertIsNone(second.GetAd())
                self.assertEqual(first.GetAd(), "A")


class IdentityTests(unittest.TestCase):
    def test_equal_content_is_a_separate_ad(self):
        for service in (AdService(), GapAdService(1)):
            self.assertEqual(play(service, [("A", 5), ("A", 5), 3]), ["A", "A", "A"])

    def test_empty_content_is_not_none(self):
        for name, make in BASE_RULES:
            with self.subTest(service=name):
                service = make()
                service.InsertAd("", 1)
                self.assertEqual(service.GetAd(), "")
                self.assertIsNone(service.GetAd())


class OptionTests(unittest.TestCase):
    def test_only_ad_may_repeat(self):
        service = AdService(repeat_only_ad=True)
        self.assertEqual(play(service, [1, ("A", 2), 3]), list("-AAA"))
        # A was the last one served, so B comes first. Both are then at -1.
        self.assertEqual(play(service, [("B", 0), 3]), list("BAB"))

    def test_ads_run_out(self):
        service = AdService(remove_at_zero=True)
        self.assertEqual(play(service, [("A", 2), ("B", 1), 4]), list("ABA-"))
        self.assertEqual(play(service, [("C", 1), 2]), list("C-"))

    def test_last_serving_of_an_ad_lifts_the_block(self):
        # The first A is gone after one serving, so a new ad can follow at once.
        service = AdService(remove_at_zero=True)
        self.assertEqual(play(service, [("A", 1), 1, ("A", 3), 2]), list("AA-"))

    def test_both_options(self):
        service = AdService(repeat_only_ad=True, remove_at_zero=True)
        self.assertEqual(play(service, [("A", 3), 5]), list("AAA--"))

    def test_smallest_score_with_removal(self):
        service = AdService(remove_at_zero=True)
        for score in (0, -1):
            with self.assertRaises(ValueError):
                service.InsertAd("A", score)
        self.assertEqual(play(service, [("A", 1), 2]), list("A-"))


class KeyedTests(unittest.TestCase):
    def test_second_insert_replaces_the_score(self):
        steps = [("A", 5), ("B", 4), ("A", 1), ("C", 3), 4]
        self.assertEqual(play(KeyedAdService(), steps), list("BCBC"))

    def test_same_score_twice_is_still_one_ad(self):
        self.assertEqual(play(KeyedAdService(), [("A", 5), ("A", 5), 2]), list("A-"))

    def test_score_goes_down_and_comes_back(self):
        steps = [("A", 5), ("B", 4), ("A", 1), ("A", 5), 1, ("A", 5), 2]
        self.assertEqual(play(KeyedAdService(), steps), list("ABA"))

    def test_new_score_does_not_lift_the_block(self):
        steps = [("A", 5), ("B", 4), 1, ("A", 99), 2]
        self.assertEqual(play(KeyedAdService(), steps), list("ABA"))

    def test_lower_score_for_the_blocked_ad(self):
        # A is blocked when its score changes to 1. It must not come back with 8.
        steps = [("A", 9), ("B", 5), ("C", 4), 1, ("A", 1), 5]
        self.assertEqual(play(KeyedAdService(), steps), list("ABCBCB"))

    def test_replaced_score_keeps_its_place_in_ties(self):
        steps = [("A", 1), ("B", 5), ("A", 5), 1]
        self.assertEqual(play(KeyedAdService(), steps), ["A"])

    def test_remove(self):
        service = KeyedAdService()
        self.assertFalse(service.RemoveAd("A"))
        play(service, [("A", 5), ("B", 4), ("C", 3)])
        self.assertIs(service.RemoveAd("A"), True)
        self.assertIs(service.RemoveAd("A"), False)
        self.assertEqual(play(service, [2]), list("BC"))

    def test_remove_the_last_served_ad(self):
        service = KeyedAdService()
        self.assertEqual(play(service, [("A", 5), ("B", 4), 1]), ["A"])
        self.assertTrue(service.RemoveAd("A"))
        self.assertEqual(play(service, [("A", 50), 2]), list("BA"))
        service.RemoveAd("A")
        self.assertEqual(play(service, [2]), list("B-"))

    def test_added_again_after_removal_counts_as_new(self):
        service = KeyedAdService()
        play(service, [("A", 5), ("B", 5)])
        service.RemoveAd("A")
        self.assertEqual(play(service, [("A", 5), 1]), ["B"])

    def test_many_updates_do_not_grow_the_memory(self):
        service = KeyedAdService()
        play(service, [("A", 0), ("B", -1)])
        tracemalloc.start()
        try:
            for score in range(20_000):
                service.InsertAd("B", score + 1)
            used, _ = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(used, 200_000)
        self.assertEqual(service.GetAd(), "B")


class GapTests(unittest.TestCase):
    ADS = [("A", 10), ("B", 9), ("C", 8), ("D", 7)]

    def test_gap_sizes(self):
        for gap, expected in ((0, "AABABC"), (1, "ABABAC"), (2, "ABCABC"), (3, "ABCDAB")):
            with self.subTest(gap=gap):
                self.assertEqual("".join(play(GapAdService(gap), self.ADS + [6])), expected)

    def test_question_example(self):
        self.assertEqual(play(GapAdService(2), self.ADS[:3] + [4]), list("ABCA"))

    def test_all_blocked(self):
        service = GapAdService(2)
        self.assertEqual(play(service, [("A", 5), ("B", 4), 4]), list("AB--"))
        # C is the second other ad after A, so A may come back.
        self.assertEqual(play(service, [("C", 1), 4]), list("CABC"))

    def test_bad_gaps(self):
        for gap in (-1, 1.0, "1", None, True):
            with self.subTest(gap=gap), self.assertRaises(ValueError):
                GapAdService(gap)


class BadInput(unittest.TestCase):
    def test_bad_inserts_change_nothing(self):
        for name, make in BASE_RULES:
            for content, score in ((None, 1), (7, 1), ("A", 1.5), ("A", "1"), ("A", None), ("A", True)):
                with self.subTest(service=name, content=content, score=score):
                    service = make()
                    with self.assertRaises(ValueError):
                        service.InsertAd(content, score)
                    self.assertIsNone(service.GetAd())


class RandomizedTests(unittest.TestCase):
    def compare(self, make, make_slow, seed, low=-3, contents="ABCDE", removal=False):
        rng = random.Random(seed)
        for run in range(200):
            fast, slow = make(), make_slow()
            read_share = rng.choice((0.3, 0.6, 0.85))
            for step in range(60):
                roll = rng.random()
                if roll < read_share:
                    self.assertEqual(fast.GetAd(), slow.GetAd(), (seed, run, step))
                elif removal and roll > 0.93:
                    content = rng.choice(contents)
                    self.assertEqual(fast.RemoveAd(content), slow.RemoveAd(content))
                else:
                    ad = rng.choice(contents), rng.randint(low, 4)
                    fast.InsertAd(*ad)
                    slow.InsertAd(*ad)

    def test_base(self):
        # Each content is new here, so the results show which ad was served.
        names = [f"ad{i}" for i in range(1000)]
        self.compare(AdService, SlowService, 1, contents=names)
        self.compare(AdService, SlowService, 2)

    def test_options(self):
        for repeat in (False, True):
            for remove in (False, True):
                with self.subTest(repeat=repeat, remove=remove):
                    self.compare(
                        lambda: AdService(repeat_only_ad=repeat, remove_at_zero=remove),
                        lambda: SlowService(repeat_only=repeat, remove_at_zero=remove),
                        seed=3, low=1)

    def test_keyed(self):
        self.compare(KeyedAdService, lambda: SlowService(keyed=True), 4, removal=True)

    def test_gaps(self):
        for gap in range(5):
            with self.subTest(gap=gap):
                self.compare(lambda: GapAdService(gap), lambda: SlowService(gap=gap), 10 + gap)


if __name__ == "__main__":
    unittest.main()
