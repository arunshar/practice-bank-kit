"""Tests for x017. They import only from the module solution."""

import random
import tracemalloc
import unittest

from solution import (
    BillboardPicker,
    CooldownBillboardPicker,
    ReadHeavyBillboardPicker,
    RoundBillboardPicker,
    run_commands,
)

SAME_RULES = (
    ("base", BillboardPicker),
    ("read heavy", ReadHeavyBillboardPicker),
    ("cooldown 1", lambda: CooldownBillboardPicker(1)),
)
ALL_KINDS = SAME_RULES + (
    ("cooldown 0", lambda: CooldownBillboardPicker(0)),
    ("cooldown 3", lambda: CooldownBillboardPicker(3)),
    ("rounds", RoundBillboardPicker),
)


def play(picker, steps):
    """Run steps: a pair is an upsert, and an int is that many reads."""
    shown = []
    for step in steps:
        if isinstance(step, int):
            shown.extend(picker.getTopTitle() for _ in range(step))
        else:
            picker.upsertTitleScore(*step)
    return "".join(shown)


class SlowPicker:
    """A direct reading of the rules: keep the full history and scan it."""

    def __init__(self, cooldown=1, rounds=False):
        self.scores = {}
        self.history = []
        self.cooldown = cooldown
        self.rounds = rounds
        self.seen = set()

    def upsertTitleScore(self, title, score):
        self.scores[title] = score

    def removeTitle(self, title):
        return self.scores.pop(title, None) is not None

    def getTopTitle(self):
        titles = set(self.scores)
        if not titles:
            raise ValueError
        if self.rounds:
            allowed = titles - self.seen
            if not allowed:
                self.seen = set()
                allowed = titles - set(self.history[-1:]) or titles
        else:
            recent = self.history[max(0, len(self.history) - self.cooldown):]
            allowed = titles - set(recent)
        if allowed:
            pick = min(allowed, key=lambda t: (-self.scores[t], t))
        else:
            pick = min(titles, key=lambda t: max(
                i for i, shown in enumerate(self.history) if shown == t))
        self.seen.add(pick)
        self.history.append(pick)
        return pick


class SourceExamples(unittest.TestCase):
    CASES = (
        ([("A", 10), ("B", 9), 4], "ABAB"),
        ([("A", 10), 3], "AAA"),
        ([("A", 10), ("B", 9), 1, ("B", 100), 2], "ABA"),
        ([("A", 10), ("B", 9), ("C", 8), 5], "ABABA"),
        ([("A", 10), ("B", 10), 3], "ABA"),
    )

    def test_examples(self):
        for name, make in SAME_RULES:
            for steps, expected in self.CASES:
                with self.subTest(kind=name, steps=steps):
                    self.assertEqual(play(make(), steps), expected)

    def test_examples_as_text(self):
        for steps, expected in self.CASES:
            lines = []
            for step in steps:
                if isinstance(step, int):
                    lines += ["GET"] * step
                else:
                    lines.append(f"UPSERT {step[0]} {step[1]}")
            with self.subTest(lines=lines):
                self.assertEqual(run_commands(lines), list(expected))


class BaseRules(unittest.TestCase):
    def check(self, steps, expected):
        for name, make in SAME_RULES:
            with self.subTest(kind=name):
                self.assertEqual(play(make(), steps), expected)

    def test_raising_the_previous_title_does_not_unblock_it(self):
        self.check([("A", 10), ("B", 9), 1, ("A", 1000), 2], "ABA")

    def test_lowering_the_previous_title_counts_later(self):
        self.check([("A", 10), ("B", 9), ("C", 8), 1, ("A", 1), 4], "ABCBC")

    def test_lower_score_removes_the_old_rank(self):
        self.check([("A", 10), ("B", 9), ("C", 8), ("A", 1), 4], "BCBC")

    def test_same_score_twice_is_still_one_title(self):
        self.check([("A", 10), ("A", 10), ("B", 9), ("B", 9), 4], "ABAB")
        self.check([("A", 10), ("A", 10), 3], "AAA")

    def test_score_goes_away_and_comes_back(self):
        self.check([("A", 10), ("B", 5), ("A", 1), ("A", 10), 4], "ABAB")

    def test_second_title_arrives_after_repeats(self):
        self.check([("A", 10), 2, ("B", -5), 3], "AABAB")

    def test_tie_uses_the_smaller_id_not_the_insert_order(self):
        self.check([("C", 7), ("B", 7), ("A", 7), 4], "ABAB")

    def test_tie_for_second_place(self):
        self.check([("A", 9), ("C", 7), ("B", 7), 4], "ABAB")

    def test_negative_and_fraction_scores(self):
        self.check([("A", -1.5), ("B", 0), ("C", -0.25), 4], "BCBC")

    def test_negative_zero_ties_with_zero(self):
        self.check([("B", 0.0), ("A", -0.0), 3], "ABA")

    def test_large_whole_scores_keep_their_order(self):
        self.check([("A", 10**400), ("B", 10**400 + 1), 3], "BAB")

    def test_blocked_title_updated_many_times_uses_its_last_score(self):
        self.check([("A", 10), ("B", 9), ("C", 8), 1, ("A", 50), ("A", 1), ("A", 8), 4], "ABABA")
        self.check([("A", 10), ("B", 9), ("C", 8), 1, ("A", 50), ("A", 8.5), ("C", 9.5), 4],
                   "ACBCB")

    def test_neighboring_floats_are_not_ties(self):
        self.check([("A", 0.3), ("B", 0.1 + 0.2), 3], "BAB")

    def test_two_pickers_do_not_share_state(self):
        for name, make in ALL_KINDS:
            with self.subTest(kind=name):
                first, second = make(), make()
                first.upsertTitleScore("A", 1)
                self.assertEqual(first.getTopTitle(), "A")
                with self.assertRaises(ValueError):
                    second.getTopTitle()

    def test_showing_then_demoting_lists_all_titles_in_order(self):
        rng = random.Random(5)
        titles = [f"t{i:05d}" for i in range(20000)]
        scores = list(range(1, 20001))
        rng.shuffle(scores)
        ranked = [t for _, t in sorted(zip(scores, titles), reverse=True)]
        for name, make in SAME_RULES:
            with self.subTest(kind=name):
                picker = make()
                for title, score in zip(titles, scores):
                    picker.upsertTitleScore(title, score)
                seen = []
                for turn in range(len(titles)):
                    seen.append(picker.getTopTitle())
                    picker.upsertTitleScore(seen[-1], -turn)
                self.assertEqual(seen, ranked)


class BadInput(unittest.TestCase):
    def test_no_titles(self):
        for name, make in ALL_KINDS:
            with self.subTest(kind=name):
                picker = make()
                with self.assertRaises(ValueError):
                    picker.getTopTitle()
                picker.upsertTitleScore("A", 1)
                self.assertEqual(picker.getTopTitle(), "A")

    def test_bad_scores_change_nothing(self):
        bad = (float("nan"), float("inf"), float("-inf"), "7", None, True)
        for name, make in ALL_KINDS:
            for score in bad:
                with self.subTest(kind=name, score=score):
                    picker = make()
                    with self.assertRaises(ValueError):
                        picker.upsertTitleScore("A", score)
                    with self.assertRaises(ValueError):
                        picker.getTopTitle()

    def test_bad_titles(self):
        for name, make in ALL_KINDS:
            for title in ("", "  ", None, 3):
                with self.subTest(kind=name, title=title):
                    with self.assertRaises(ValueError):
                        make().upsertTitleScore(title, 1)

    def test_bad_cooldowns(self):
        for cooldown in (-1, 1.0, "1", None, True):
            with self.subTest(cooldown=cooldown):
                with self.assertRaises(ValueError):
                    CooldownBillboardPicker(cooldown)


class TextCommands(unittest.TestCase):
    def test_blank_lines_spaces_and_number_forms(self):
        lines = ["", " UPSERT  a -1.5 ", "UPSERT b +2e0", "UPSERT c .5\n", "GET", "GET"]
        self.assertEqual(run_commands(lines), ["b", "c"])
        self.assertEqual(run_commands([]), [])

    def test_bad_lines(self):
        bad = ("get", "GET A", "UPSERT A", "UPSERT A 1 2", "DROP A", "UPSERT A x",
               "UPSERT A nan", "UPSERT A inf", "UPSERT A 1_0", "UPSERT A 1e999",
               "UPSERT A \u0661", "UPSERT A \u00b2")
        for line in bad:
            with self.subTest(line=line):
                with self.assertRaises(ValueError):
                    run_commands(["UPSERT Z 1", line])

    def test_get_without_titles(self):
        with self.assertRaises(ValueError):
            run_commands(["GET"])


class Removal(unittest.TestCase):
    def test_remove_a_waiting_title(self):
        picker = BillboardPicker()
        self.assertEqual(play(picker, [("A", 3), ("B", 2), ("C", 1), 1]), "A")
        self.assertIs(picker.removeTitle("B"), True)
        self.assertIs(picker.removeTitle("B"), False)
        self.assertEqual(play(picker, [3]), "CAC")

    def test_remove_the_previous_title(self):
        picker = BillboardPicker()
        self.assertEqual(play(picker, [("A", 3), ("B", 2), 1]), "A")
        self.assertTrue(picker.removeTitle("A"))
        self.assertEqual(play(picker, [2]), "BB")

    def test_remove_the_only_title(self):
        picker = BillboardPicker()
        self.assertEqual(play(picker, [("A", 3), 1]), "A")
        self.assertTrue(picker.removeTitle("A"))
        with self.assertRaises(ValueError):
            picker.getTopTitle()
        self.assertEqual(play(picker, [("A", 1), 2]), "AA")

    def test_previous_title_is_remembered_after_removal(self):
        picker = BillboardPicker()
        self.assertEqual(play(picker, [("A", 3), ("B", 2), 1]), "A")
        picker.removeTitle("A")
        self.assertEqual(play(picker, [("A", 50), 2]), "BA")

    def test_bad_title(self):
        for title in ("", None):
            with self.assertRaises(ValueError):
                BillboardPicker().removeTitle(title)


class LongerGap(unittest.TestCase):
    ABCD = [("A", 10), ("B", 9), ("C", 8), ("D", 7)]

    def test_gap_sizes(self):
        for cooldown, expected in ((0, "AAAAAA"), (1, "ABABAB"), (2, "ABCABC"),
                                   (3, "ABCDAB"), (9, "ABCDAB")):
            with self.subTest(cooldown=cooldown):
                picker = CooldownBillboardPicker(cooldown)
                self.assertEqual(play(picker, self.ABCD + [6]), expected)

    def test_all_blocked_uses_the_oldest_showing(self):
        steps = [("A", 1), ("B", 2), 2, ("B", 99), 2]
        self.assertEqual(play(CooldownBillboardPicker(5), steps), "BABA")

    def test_blocked_titles_return_with_new_scores(self):
        # A comes back after exactly two other calls, and its new low score counts then.
        steps = [("A", 10), ("B", 9), ("C", 8), ("D", 7), 1, ("A", 7.5), 1, ("B", 0), 4]
        self.assertEqual(play(CooldownBillboardPicker(2), steps), "ABCADC")

    def test_new_title_wins_when_the_rest_are_blocked(self):
        steps = [("A", 5), ("B", 4), 3, ("C", -1), 3]
        self.assertEqual(play(CooldownBillboardPicker(3), steps), "ABACBA")


class Rounds(unittest.TestCase):
    def test_every_title_gets_a_turn(self):
        steps = [("A", 10), ("B", 9), ("C", 8), 7]
        self.assertEqual(play(RoundBillboardPicker(), steps), "ABCABCA")

    def test_single_title(self):
        self.assertEqual(play(RoundBillboardPicker(), [("A", 1), 3]), "AAA")

    def test_new_round_does_not_repeat_the_previous_title(self):
        steps = [("A", 10), ("B", 9), ("C", 8), 3, ("C", 99), 4]
        self.assertEqual(play(RoundBillboardPicker(), steps), "ABCACBC")

    def test_insert_after_the_last_title_of_a_round(self):
        # C arrives when A and B are both done, so C still belongs to that round.
        steps = [("A", 10), ("B", 9), 2, ("C", 1), 4]
        self.assertEqual(play(RoundBillboardPicker(), steps), "ABCABC")

    def test_updates_and_inserts_during_a_round(self):
        steps = [("A", 10), ("B", 9), 1, ("A", 99), ("C", 50), 3]
        self.assertEqual(play(RoundBillboardPicker(), steps), "ACBA")


class Randomized(unittest.TestCase):
    def compare(self, make, make_slow, seed, removal=False, runs=250):
        rng = random.Random(seed)
        for run in range(runs):
            fast, slow = make(), make_slow()
            titles = "ABCDEFG"[: rng.randint(1, 7)]
            read_share = rng.choice((0.2, 0.5, 0.8))
            for step in range(60):
                roll = rng.random()
                if roll < read_share and slow.scores:
                    self.assertEqual(
                        fast.getTopTitle(), slow.getTopTitle(), (seed, run, step))
                elif removal and roll > 0.9:
                    title = rng.choice(titles)
                    self.assertEqual(fast.removeTitle(title), slow.removeTitle(title))
                else:
                    title, score = rng.choice(titles), rng.randint(-3, 3)
                    fast.upsertTitleScore(title, score)
                    slow.upsertTitleScore(title, score)

    def test_base(self):
        self.compare(BillboardPicker, SlowPicker, 1)

    def test_base_with_removal(self):
        self.compare(BillboardPicker, SlowPicker, 2, removal=True)

    def test_read_heavy(self):
        self.compare(ReadHeavyBillboardPicker, SlowPicker, 3)

    def test_longer_gaps(self):
        for cooldown in range(8):
            with self.subTest(cooldown=cooldown):
                self.compare(lambda: CooldownBillboardPicker(cooldown),
                             lambda: SlowPicker(cooldown), 10 + cooldown, runs=80)

    def test_rounds(self):
        self.compare(RoundBillboardPicker, lambda: SlowPicker(rounds=True), 4)


class Memory(unittest.TestCase):
    def test_many_updates_do_not_grow_the_memory(self):
        for name, make in ALL_KINDS:
            with self.subTest(kind=name):
                picker = make()
                picker.upsertTitleScore("A", 0)
                picker.upsertTitleScore("B", -1)
                tracemalloc.start()
                try:
                    for score in range(30000):
                        picker.upsertTitleScore("B", score + 0.5)
                    used, _ = tracemalloc.get_traced_memory()
                finally:
                    tracemalloc.stop()
                self.assertLess(used, 200_000)
                self.assertEqual(picker.getTopTitle(), "B")


if __name__ == "__main__":
    unittest.main()
