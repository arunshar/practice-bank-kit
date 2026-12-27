"""Tests for f013: a stream filter with a changing blacklist."""
import itertools
import random
import unittest

from solution import BlacklistCountStream, BlacklistStream, BlacklistUpdateStream


# An operation is ("in", v), ("flip", v), ("add", v) or ("del", v).
def run(cls, ops):
    """Return, for each operation, the list of emit argument tuples it caused."""
    sent = []
    stream = cls(lambda *args: sent.append(args))
    result = []
    for kind, value in ops:
        start = len(sent)
        if kind == "in":
            stream.process_input(value)
        elif kind == "flip":
            stream.process_filter(value)
        else:
            stream.process_filter(kind == "add", value)
        result.append(sent[start:])
    return result


def blocked_after(history, value):
    """Find the blacklist status of value by replaying the whole history."""
    blocked = False
    for kind, other in history:
        if other != value or kind == "in":
            continue
        blocked = (not blocked) if kind == "flip" else (kind == "add")
    return blocked


def brute(ops, mode):
    """Slow model that keeps only the log and compares visibility before and after."""
    result = []
    for i, (kind, value) in enumerate(ops):
        before = blocked_after(ops[:i], value)
        after = blocked_after(ops[: i + 1], value)
        arrivals = sum(1 for op in ops[:i] if op == ("in", value))
        out = []
        if kind == "in":
            if not after:
                out = [{"base": (value,), "update": (True, value),
                        "count": (True, value, 1)}[mode]]
        elif mode != "base" and before != after and arrivals:
            out = [(not after, value) if mode == "update"
                   else (not after, value, arrivals)]
        result.append(out)
    return result


class BaseTests(unittest.TestCase):
    def test_example_1(self):
        ops = [("flip", 1), ("flip", 2), ("in", 1), ("in", 3),
               ("flip", 1), ("flip", 3), ("in", 1), ("in", 3)]
        self.assertEqual(run(BlacklistStream, ops),
                         [[], [], [], [(3,)], [], [], [(1,)], []])

    def test_example_2_repeated_inputs(self):
        ops = [("in", 5), ("in", 5), ("flip", 5), ("in", 5), ("flip", 5), ("in", 5)]
        self.assertEqual(run(BlacklistStream, ops),
                         [[(5,)], [(5,)], [], [], [], [(5,)]])

    def test_zero_negative_and_large_values_are_separate(self):
        big = 10 ** 30
        ops = [("flip", 0), ("in", 0), ("flip", -4), ("in", -4), ("in", 4),
               ("flip", big), ("in", big), ("in", big + 1)]
        self.assertEqual(run(BlacklistStream, ops),
                         [[], [], [], [], [(4,)], [], [], [(big + 1,)]])

    def test_streams_do_not_share_state(self):
        first, second = [], []
        a = BlacklistStream(first.append)
        b = BlacklistStream(second.append)
        a.process_filter(1)
        a.process_input(1)
        b.process_input(1)
        self.assertEqual((first, second), ([], [1]))


class UpdateTests(unittest.TestCase):
    def test_example_3_source_trace(self):
        ops = [("add", 1), ("add", 2), ("in", 1), ("in", 3), ("del", 1), ("add", 3)]
        self.assertEqual(run(BlacklistUpdateStream, ops),
                         [[], [], [], [(True, 3)], [(True, 1)], [(False, 3)]])

    def test_edits_without_effect_are_silent(self):
        ops = [("in", 1), ("del", 1), ("add", 1), ("add", 1), ("del", 1), ("del", 1)]
        self.assertEqual(run(BlacklistUpdateStream, ops),
                         [[(True, 1)], [], [(False, 1)], [], [(True, 1)], []])

    def test_double_add_needs_one_remove(self):
        ops = [("add", 1), ("add", 1), ("del", 1), ("in", 1)]
        self.assertEqual(run(BlacklistUpdateStream, ops), [[], [], [], [(True, 1)]])

    def test_value_that_never_arrived_is_silent_but_blocked(self):
        ops = [("add", 9), ("del", 9), ("add", 9), ("in", 9)]
        self.assertEqual(run(BlacklistUpdateStream, ops), [[], [], [], []])

    def test_repeated_inputs_are_sent_again_but_edits_report_once(self):
        ops = [("in", 0), ("in", 0), ("add", 0), ("in", 0), ("del", 0)]
        self.assertEqual(run(BlacklistUpdateStream, ops),
                         [[(True, 0)], [(True, 0)], [(False, 0)], [], [(True, 0)]])

    def test_emitted_flags_are_booleans(self):
        out = run(BlacklistUpdateStream, [("in", 1), ("add", 1), ("del", 1)])
        for calls in out:
            for flag, _ in calls:
                self.assertIsInstance(flag, bool)


class CountTests(unittest.TestCase):
    def test_question_example(self):
        ops = [("in", 7), ("in", 7), ("add", 7), ("in", 7), ("del", 7)]
        self.assertEqual(run(BlacklistCountStream, ops),
                         [[(True, 7, 1)], [(True, 7, 1)], [(False, 7, 2)], [], [(True, 7, 3)]])

    def test_silent_edits(self):
        ops = [("add", 7), ("del", 7), ("del", 7), ("in", 7), ("del", 7)]
        self.assertEqual(run(BlacklistCountStream, ops),
                         [[], [], [], [(True, 7, 1)], []])


class ContractTests(unittest.TestCase):
    def test_bad_values(self):
        for bad in (True, False, 1.0, "1", None):
            sent = []
            base = BlacklistStream(lambda *args: sent.append(args))
            with self.assertRaises(ValueError):
                base.process_input(bad)
            with self.assertRaises(ValueError):
                base.process_filter(bad)
            for cls in (BlacklistUpdateStream, BlacklistCountStream):
                stream = cls(lambda *args: sent.append(args))
                with self.assertRaises(ValueError):
                    stream.process_input(bad)
                with self.assertRaises(ValueError):
                    stream.process_filter(True, bad)
            self.assertEqual(sent, [])

    def test_bad_flag_changes_nothing(self):
        for cls in (BlacklistUpdateStream, BlacklistCountStream):
            for bad in (1, 0, None, "add"):
                sent = []
                stream = cls(lambda *args: sent.append(args))
                with self.assertRaises(ValueError):
                    stream.process_filter(bad, 5)
                stream.process_input(5)
                self.assertEqual(sent[0][:2], (True, 5))

    def test_emit_must_be_callable(self):
        for cls in (BlacklistStream, BlacklistUpdateStream, BlacklistCountStream):
            with self.assertRaises(ValueError):
                cls(None)

    def test_state_is_updated_before_emit(self):
        for cls in (BlacklistUpdateStream, BlacklistCountStream):
            sent = []

            def emit(*args):
                sent.append(args)
                raise RuntimeError("the reader failed")

            stream = cls(emit)
            with self.assertRaises(RuntimeError):
                stream.process_input(4)
            with self.assertRaises(RuntimeError):
                stream.process_filter(True, 4)  # proves that the arrival was kept
            stream.process_input(4)  # proves that the edit was kept
            self.assertEqual([args[:2] for args in sent], [(True, 4), (False, 4)])


class ModelTests(unittest.TestCase):
    CASES = ((BlacklistStream, "base", ("in", "flip")),
             (BlacklistUpdateStream, "update", ("in", "add", "del")),
             (BlacklistCountStream, "count", ("in", "add", "del")))

    def test_every_short_sequence(self):
        for cls, mode, kinds in self.CASES:
            choices = [(kind, value) for kind in kinds for value in (0, 1)]
            for length in range(5):
                for ops in itertools.product(choices, repeat=length):
                    self.assertEqual(run(cls, ops), brute(ops, mode), (mode, ops))

    def test_random_against_brute_force(self):
        rng = random.Random(13)
        for _ in range(300):
            values = range(-rng.randint(0, 3), rng.randint(1, 4))
            size = rng.randint(0, 40)
            for cls, mode, kinds in self.CASES:
                ops = [(rng.choice(kinds), rng.choice(values)) for _ in range(size)]
                self.assertEqual(run(cls, ops), brute(ops, mode), (mode, ops))

    def test_reader_can_rebuild_the_visible_values(self):
        rng = random.Random(14)
        for _ in range(100):
            ops = [(rng.choice(("in", "add", "del")), rng.randint(-3, 3)) for _ in range(60)]
            shown = set()
            for calls in run(BlacklistUpdateStream, ops):
                for flag, value in calls:
                    (shown.add if flag else shown.discard)(value)
            arrived = {value for kind, value in ops if kind == "in"}
            expected = {v for v in arrived if not blocked_after(ops, v)}
            self.assertEqual(shown, expected)

    def test_long_history(self):
        size = 50_000
        ops = [("in", v) for v in range(size)]
        ops += [("add", v) for v in range(size)] + [("del", v) for v in range(size)]
        out = run(BlacklistUpdateStream, ops)
        self.assertEqual(sum(map(len, out)), 3 * size)
        self.assertEqual(out[-1], [(True, size - 1)])


class AdversarialTests(unittest.TestCase):
    def test_emit_that_calls_back_into_the_stream(self):
        # The reader blocks a value as soon as it sees it.
        sent = []

        def emit(flag, value):
            sent.append((flag, value))
            if flag:
                stream.process_filter(True, value)

        stream = BlacklistUpdateStream(emit)
        stream.process_input(0)
        stream.process_input(0)            # blocked now, so nothing is sent
        stream.process_filter(False, 0)    # visible, and blocked again at once
        self.assertEqual(sent, [(True, 0), (False, 0)] * 2)

    def test_block_before_the_first_arrival_then_unblock(self):
        ops = [("add", -1), ("in", -1), ("in", -1), ("add", -1), ("del", -1), ("in", 1)]
        self.assertEqual(run(BlacklistUpdateStream, ops),
                         [[], [], [], [], [(True, -1)], [(True, 1)]])
        self.assertEqual(run(BlacklistCountStream, ops),
                         [[], [], [], [], [(True, -1, 2)], [(True, 1, 1)]])


if __name__ == "__main__":
    unittest.main()
