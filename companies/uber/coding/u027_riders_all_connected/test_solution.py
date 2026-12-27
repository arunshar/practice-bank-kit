"""Tests for u027. Run with: practicebank test u027 --target solution"""

import random
import time
import unittest

from solution import (
    BLOCKED,
    NEVER,
    RideStream,
    earliest_full_connection,
    earliest_full_connection_with_blocks,
    start_of_lasting_connection,
)

SOURCE_1 = [["1", "Alice", "Boo"], ["2", "Charlie", "Dan"], ["3", "Bob", "Charlie"],
            ["4", "Alice", "Evel"], ["5", "Bob", "Alice"]]
SOURCE_2 = [["1", "Alice", "Boo"], ["2", "Charlie", "Dan"], ["3", "Bob", "Charlie"],
            ["4", "Alice", "Evel"], ["5", "Bob", "Dan"]]


# ---------------------------------------------------------------------------
# Brute force: rebuild the links after every entry and flood fill
# ---------------------------------------------------------------------------


def brute_states(logs, permanent=False):
    """For each entry, tell whether all riders are connected right after it."""
    riders = {name for entry in logs for name in entry[1:3]}
    states = []
    for end in range(1, len(logs) + 1):
        links, banned = set(), set()
        for entry in logs[:end]:
            pair = frozenset(entry[1:3])
            if len(entry) == 4:
                links.discard(pair)
                if permanent:
                    banned.add(pair)
            elif pair not in banned:
                links.add(pair)
        reached = {min(riders)}
        grew = True
        while grew:
            grew = False
            for pair in links:
                if len(pair & reached) == 1:
                    reached |= pair
                    grew = True
        states.append(reached == riders)
    return states


def brute_first(logs, permanent=False):
    for entry, good in zip(logs, brute_states(logs, permanent)):
        if good:
            return entry[0]
    return "-1"


def brute_lasting(logs, permanent=False):
    answer = "-1"
    for entry, good in reversed(list(zip(logs, brute_states(logs, permanent)))):
        if not good:
            break
        answer = entry[0]
    return answer


def random_log(rng, riders, length, block_share):
    logs, now = [], rng.randint(0, 3)
    names = [f"r{i}" for i in range(riders)]
    for _ in range(length):
        entry = [str(now), *rng.sample(names, 2)]
        if rng.random() < block_share:
            entry.append("blocked")
        logs.append(entry)
        now += rng.randint(1, 4)
    return logs


def stream_answer(logs):
    stream = RideStream()
    for entry in logs:
        stream.add_ride(*entry)
    return stream.answer()


class TestRidesOnly(unittest.TestCase):
    def check(self, logs, expected):
        self.assertEqual(earliest_full_connection(logs), expected)
        self.assertEqual(stream_answer(logs), expected)
        self.assertEqual(earliest_full_connection_with_blocks(logs), expected)
        self.assertEqual(start_of_lasting_connection(logs), expected)

    def test_source_example_1(self):
        self.check(SOURCE_1, "5")

    def test_source_example_2(self):
        self.check(SOURCE_2, "-1")

    def test_constants(self):
        self.assertEqual(NEVER, "-1")
        self.assertEqual(BLOCKED, "blocked")

    def test_single_ride(self):
        self.check([["7", "A", "B"]], "7")

    def test_empty_log(self):
        self.check([], "-1")

    def test_late_rider_counts_from_the_start(self):
        # A and B are one group at time 1, but C is still missing.
        self.check([["1", "A", "B"], ["2", "A", "B"], ["9", "C", "B"]], "9")

    def test_rides_after_the_answer_do_not_move_it(self):
        self.check([["1", "A", "B"], ["2", "B", "C"], ["3", "A", "C"], ["4", "B", "A"]], "2")

    def test_timestamps_compare_as_numbers_and_return_unchanged(self):
        self.check([["9", "A", "B"], ["10", "B", "C"]], "10")
        self.check([["007", "A", "B"], ["0010", "B", "C"]], "0010")
        self.check([["0", "A", "B"]], "0")

    def test_names_are_case_sensitive(self):
        self.check([["1", "bob", "Al"], ["2", "Bob", "Cy"]], "-1")

    def test_names_that_look_alike_or_look_like_the_answer(self):
        # The two spellings of Zoe with an accent use different characters.
        self.check([["1", "Zo\u00eb", "A"], ["2", "Zoe\u0308", "B"]], "-1")
        self.check([["1", "-1", "0"], ["2", "0", " "], ["3", "blocked", "-1"]], "3")

    def test_tuples_and_input_not_changed(self):
        logs = [["1", "A", "B"], ["2", "B", "C"]]
        self.assertEqual(earliest_full_connection([tuple(e) for e in logs]), "2")
        earliest_full_connection(logs)
        earliest_full_connection_with_blocks(logs)
        self.assertEqual(logs, [["1", "A", "B"], ["2", "B", "C"]])

    def test_stream_answers_for_each_prefix(self):
        stream = RideStream()
        self.assertEqual(stream.answer(), "-1")
        seen = []
        for entry in SOURCE_1:
            stream.add_ride(*entry)
            seen.append(stream.answer())
        self.assertEqual(seen, ["1", "-1", "-1", "-1", "5"])


class TestBlocks(unittest.TestCase):
    def test_block_delays_the_answer(self):
        logs = [["1", "Bob", "Dan"], ["2", "Bob", "Dan", "blocked"],
                ["3", "Dan", "Eve"], ["4", "Eve", "Bob"]]
        self.assertEqual(earliest_full_connection_with_blocks(logs), "4")

    def test_ride_after_block_depends_on_the_rule(self):
        logs = [["1", "Bob", "Dan"], ["2", "Bob", "Dan", "blocked"],
                ["3", "Dan", "Eve"], ["4", "Dan", "Bob"]]
        self.assertEqual(earliest_full_connection_with_blocks(logs), "4")
        self.assertEqual(earliest_full_connection_with_blocks(logs, block_is_permanent=True), "-1")

    def test_first_and_lasting_can_differ(self):
        logs = [["1", "A", "B"], ["2", "B", "C"], ["3", "A", "B", "blocked"], ["4", "A", "C"]]
        self.assertEqual(earliest_full_connection_with_blocks(logs), "2")
        self.assertEqual(start_of_lasting_connection(logs), "4")

    def test_connected_once_but_not_at_the_end(self):
        logs = [["1", "A", "B"], ["2", "A", "B", "blocked"]]
        self.assertEqual(earliest_full_connection_with_blocks(logs), "1")
        self.assertEqual(start_of_lasting_connection(logs), "-1")

    def test_block_leaves_other_routes(self):
        logs = [["1", "A", "B"], ["2", "B", "C"], ["3", "A", "C"], ["4", "C", "A", "blocked"]]
        self.assertEqual(start_of_lasting_connection(logs), "2")

    def test_one_block_removes_a_repeated_ride(self):
        logs = [["1", "A", "B"], ["2", "B", "A"], ["3", "A", "B", "blocked"]]
        self.assertEqual(start_of_lasting_connection(logs), "-1")

    def test_block_without_a_link(self):
        logs = [["1", "A", "B", "blocked"], ["2", "A", "B"]]
        self.assertEqual(earliest_full_connection_with_blocks(logs), "2")
        self.assertEqual(earliest_full_connection_with_blocks(logs, block_is_permanent=True), "-1")

    def test_rider_named_only_in_a_block_counts(self):
        logs = [["1", "A", "B"], ["2", "B", "Zed", "blocked"]]
        self.assertEqual(earliest_full_connection_with_blocks(logs), "-1")

    def test_answer_at_the_last_entry_for_every_log_length(self):
        # The hub links up at every length, so each position of a last entry
        # and each amount of unused space after it is covered.
        for n in range(1, 40):
            logs = [[str(i), "hub", f"r{i}"] for i in range(n)]
            self.assertEqual(earliest_full_connection_with_blocks(logs), str(n - 1))
            self.assertEqual(start_of_lasting_connection(logs), str(n - 1))
            logs.append([str(n), "r0", "hub", "blocked"])
            self.assertEqual(earliest_full_connection_with_blocks(logs), str(n - 1))
            self.assertEqual(start_of_lasting_connection(logs), "-1")

    def test_blocked_pair_named_in_the_other_order(self):
        logs = [["1", "A", "B"], ["2", "B", "A", "blocked"], ["3", "A", "B"]]
        self.assertEqual(start_of_lasting_connection(logs), "3")
        self.assertEqual(start_of_lasting_connection(logs, block_is_permanent=True), "-1")

    def test_only_blocks(self):
        self.assertEqual(earliest_full_connection_with_blocks([["1", "A", "B", "blocked"]]), "-1")


class TestValidation(unittest.TestCase):
    BAD_RIDES = [
        [["1", "A", "A"]],
        [["1", "", "B"]],
        [["1", "A", None]],
        [["", "A", "B"]],
        [["-1", "A", "B"]],
        [["1.5", "A", "B"]],
        [[" 1", "A", "B"]],
        [["\u0661", "A", "B"]],  # an Arabic-Indic digit, which str.isdigit accepts
        [["\u00b2", "A", "B"]],  # a superscript two
        [[1, "A", "B"]],
        [["1", "A"]],
        [["1", "A", "B", "ride"]],
        ["1AB"],
        [["2", "A", "B"], ["2", "B", "C"]],
        [["10", "A", "B"], ["9", "B", "C"]],
        [["5", "A", "B"], ["05", "B", "C"]],
    ]

    def test_bad_entries_raise_everywhere(self):
        for logs in self.BAD_RIDES:
            for solve in (earliest_full_connection, earliest_full_connection_with_blocks,
                          start_of_lasting_connection):
                with self.subTest(logs=logs, solve=solve.__name__):
                    with self.assertRaises(ValueError):
                        solve(logs)

    def test_bad_entry_after_the_answer_still_raises(self):
        with self.assertRaises(ValueError):
            earliest_full_connection([["1", "A", "B"], ["2", "A", "A"]])

    def test_base_problem_refuses_blocks(self):
        with self.assertRaises(ValueError):
            earliest_full_connection([["1", "A", "B", "blocked"]])

    def test_rejected_stream_ride_changes_nothing(self):
        stream = RideStream()
        stream.add_ride("5", "A", "B")
        for bad in (("5", "B", "C"), ("4", "B", "C"), ("6", "C", "C"), ("x", "B", "C"), ("7", "C", "")):
            with self.assertRaises(ValueError):
                stream.add_ride(*bad)
            self.assertEqual(stream.answer(), "5")
        stream.add_ride("6", "B", "C")
        self.assertEqual(stream.answer(), "6")


class TestRandomized(unittest.TestCase):
    def test_rides_only_against_brute_force(self):
        rng = random.Random(27)
        connected = 0
        for _ in range(500):
            logs = random_log(rng, rng.randint(2, 7), rng.randint(1, 14), 0)
            expected = brute_first(logs)
            connected += expected != "-1"
            self.assertEqual(earliest_full_connection(logs), expected, logs)
            self.assertEqual(stream_answer(logs), expected, logs)
            self.assertEqual(earliest_full_connection_with_blocks(logs), expected, logs)
        self.assertTrue(100 < connected < 500)

    def test_blocks_against_brute_force(self):
        rng = random.Random(1101)
        differ = 0
        for _ in range(1000):
            logs = random_log(rng, rng.randint(2, 5), rng.randint(1, 18), 0.3)
            for permanent in (False, True):
                first, lasting = brute_first(logs, permanent), brute_lasting(logs, permanent)
                differ += first != lasting
                self.assertEqual(earliest_full_connection_with_blocks(logs, permanent), first, logs)
                self.assertEqual(start_of_lasting_connection(logs, permanent), lasting, logs)
        self.assertGreater(differ, 100)


class TestScale(unittest.TestCase):
    def test_longest_allowed_chain(self):
        n = 100_000
        logs = [[str(i), f"r{i}", f"r{i + 1}"] for i in range(n)]
        start = time.perf_counter()
        self.assertEqual(earliest_full_connection(logs), str(n - 1))
        self.assertEqual(stream_answer(logs), str(n - 1))
        self.assertLess(time.perf_counter() - start, 5)

    def test_many_blocks(self):
        # A path of 2000 riders whose first link breaks and returns many times.
        n = 2000
        logs = [[str(i), f"r{i}", f"r{i + 1}"] for i in range(n)]
        for i in range(n, 5 * n, 2):
            logs.append([str(i), "r0", "r1", "blocked"])
            logs.append([str(i + 1), "r1", "r0"])
        self.assertEqual(earliest_full_connection_with_blocks(logs), str(n - 1))
        self.assertEqual(start_of_lasting_connection(logs), str(5 * n - 1))


if __name__ == "__main__":
    unittest.main()
