import random
import unittest

from solution import (
    largest_sequence,
    largest_sequence_picked_unlocks,
    largest_sequence_positions,
    largest_sequence_with_reuse,
    largest_string,
)

NUMBER_FUNCTIONS = (
    largest_sequence,
    largest_sequence_positions,
    largest_sequence_with_reuse,
    largest_sequence_picked_unlocks,
)

# 9, 10 and 100 catch code that compares numbers as text.
SMALL_VALUES = (1, 9, 10, 100)


def update_all(state):
    """Apply one simultaneous update to a literal state string."""
    return "".join(
        "1" if flag == "1" or (i > 0 and state[i - 1] == "1") else "0"
        for i, flag in enumerate(state)
    )


def brute_best(values, state, m, reuse=False, only_picked=False):
    """Try every order of picks. Return the largest list, or None."""
    best = None

    def explore(current, used, built):
        nonlocal best
        if len(built) == m:
            if best is None or built > best:
                best = built
            return
        for i, flag in enumerate(current):
            if flag != "1" or (i in used and not reuse):
                continue
            if only_picked:
                following = current[: i + 1] + "1" + current[i + 2:]
                following = following[: len(current)]
            else:
                following = update_all(current)
            explore(following, used | {i}, built + [values[i]])

    explore(state, frozenset(), [])
    return best


def literal_positions(values, state, m):
    """Follow the statement step by step, with the smallest position on ties."""
    picked = []
    for _ in range(m):
        choices = [i for i in range(len(state)) if state[i] == "1" and i not in picked]
        top = max(values[i] for i in choices)
        picked.append(next(i for i in choices if values[i] == top))
        state = update_all(state)
    return picked


class ExampleTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(largest_sequence([10, 5, 7, 6], "0101", 2), [6, 7])
        self.assertEqual(largest_sequence_positions([10, 5, 7, 6], "0101", 2), [3, 2])

    def test_source_example_full_length(self):
        self.assertEqual(largest_sequence([10, 5, 7, 6], "0101", 3), [6, 7, 5])

    def test_two_positions_open_in_one_update(self):
        self.assertEqual(largest_sequence([1, 2, 3, 9], "1010", 3), [3, 9, 2])

    def test_update_moves_one_position(self):
        self.assertEqual(largest_sequence([1, 2, 3, 99], "1000", 4), [1, 2, 3, 99])

    def test_character_string_examples(self):
        self.assertEqual(largest_string("bdace", "10010", 3), "ced")
        self.assertEqual(largest_string("bdace", "10010", 5), "cedba")
        self.assertEqual(largest_string("zab", "010", 2), "ab")
        self.assertEqual(largest_string("abcz", "1000", 4), "abcz")


class BaseEdgeTests(unittest.TestCase):
    def test_zero_length(self):
        self.assertEqual(largest_sequence([], "", 0), [])
        self.assertEqual(largest_sequence([1, 2, 3], "000", 0), [])
        self.assertEqual(largest_sequence_positions([1, 2, 3], "111", 0), [])
        self.assertEqual(largest_string("", "", 0), "")

    def test_first_pick_sees_original_state(self):
        self.assertEqual(largest_sequence([1, 9], "10", 1), [1])

    def test_second_pick_sees_one_update(self):
        self.assertEqual(largest_sequence([1, 9], "10", 2), [1, 9])

    def test_numbers_are_compared_as_numbers(self):
        self.assertEqual(largest_sequence([9, 10, 100], "111", 3), [100, 10, 9])

    def test_very_large_values(self):
        self.assertEqual(largest_sequence([10**30, 10**30 + 1], "11", 2),
                         [10**30 + 1, 10**30])

    def test_used_position_still_unlocks(self):
        self.assertEqual(largest_sequence([9, 1, 2], "100", 3), [9, 1, 2])

    def test_single(self):
        self.assertEqual(largest_sequence([7], "1", 1), [7])

    def test_input_is_not_changed(self):
        values = [10, 5, 7, 6]
        largest_sequence(values, "0101", 3)
        largest_sequence_picked_unlocks(values, "0101", 3)
        self.assertEqual(values, [10, 5, 7, 6])

    def test_positions_break_ties_to_the_left(self):
        self.assertEqual(largest_sequence_positions([4, 4, 4], "111", 3), [0, 1, 2])
        # Position 2 is open first. Position 1 opens later but has an equal value.
        self.assertEqual(largest_sequence_positions([1, 2, 2, 2], "1011", 3), [2, 1, 3])

    def test_character_code_point_order(self):
        self.assertEqual(largest_string("a9Z\u00e9", "1111", 4), "\u00e9aZ9")
        # UTF-16 units would put the emoji below U+FFFD.
        self.assertEqual(largest_string("\ufffd\U0001f600a", "111", 3),
                         "\U0001f600\ufffda")


class ReuseTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(largest_sequence_with_reuse([10, 5, 7, 6], "0101", 3), [6, 7, 7])

    def test_longer_than_input(self):
        self.assertEqual(largest_sequence_with_reuse([1, 2, 3, 9], "1000", 7),
                         [1, 2, 3, 9, 9, 9, 9])
        self.assertEqual(largest_sequence_with_reuse([4], "1", 3), [4, 4, 4])

    def test_leading_zero_never_opens(self):
        self.assertEqual(largest_sequence_with_reuse([9, 1, 2], "010", 4), [1, 2, 2, 2])

    def test_zero_length_without_open_position(self):
        self.assertEqual(largest_sequence_with_reuse([1, 2, 3], "000", 0), [])
        self.assertEqual(largest_sequence_with_reuse([], "", 0), [])

    def test_no_open_position(self):
        for values, state in (([1, 2, 3], "000"), ([], "")):
            with self.assertRaises(ValueError):
                largest_sequence_with_reuse(values, state, 1)

    def test_wait_of_exactly_m_is_too_late(self):
        self.assertEqual(largest_sequence_with_reuse([2, 1, 9], "100", 2), [2, 2])

    def test_new_one_does_not_restart_the_wait(self):
        self.assertEqual(largest_sequence_with_reuse([1, 1, 2, 9], "1010", 3), [2, 9, 9])


class PickedUnlocksTests(unittest.TestCase):
    def test_example(self):
        self.assertEqual(largest_sequence_picked_unlocks([2, 4, 1, 3, 5], "10010", 5),
                         [3, 5, 2, 4, 1])

    def test_equal_fronts_need_lookahead(self):
        self.assertEqual(largest_sequence_picked_unlocks([1, 2, 1, 9], "1010", 4),
                         [1, 9, 1, 2])

    def test_equal_fronts_with_prefix_chain(self):
        self.assertEqual(largest_sequence_picked_unlocks([2, 2, 1], "110", 3), [2, 2, 1])
        self.assertEqual(largest_sequence_picked_unlocks([2, 2, 3], "110", 3), [2, 3, 2])


class ValidationTests(unittest.TestCase):
    def assert_all_reject(self, values, state, m):
        for function in NUMBER_FUNCTIONS:
            with self.subTest(function=function.__name__, values=values, state=state, m=m):
                with self.assertRaises(ValueError):
                    function(values, state, m)

    def test_length_mismatch(self):
        self.assert_all_reject([1, 2, 3], "11", 1)
        self.assert_all_reject([1, 2], "111", 1)
        with self.assertRaises(ValueError):
            largest_string("abc", "11", 1)

    def test_bad_state_character(self):
        for state in ("1x1", "121", "1\u06611"):  # the last holds an Arabic-Indic one
            self.assert_all_reject([1, 2, 3], state, 1)
            with self.assertRaises(ValueError):
                largest_string("abc", state, 1)

    def test_bad_value(self):
        for bad in (0, -1, True, 1.5, "3", None):
            self.assert_all_reject([1, bad, 3], "111", 1)

    def test_bad_m(self):
        for m in (-1, True, 1.0, "1", None):
            self.assert_all_reject([1, 2, 3], "111", m)
            with self.assertRaises(ValueError):
                largest_string("abc", "111", m)

    def test_m_larger_than_reachable(self):
        for values, state, m in (
            ([1, 2, 3], "111", 4),
            ([1, 2, 3], "010", 3),
            ([1, 2, 3], "000", 1),
            ([], "", 1),
        ):
            for function in (largest_sequence, largest_sequence_positions,
                             largest_sequence_picked_unlocks):
                with self.subTest(function=function.__name__, state=state, m=m):
                    with self.assertRaises(ValueError):
                        function(values, state, m)
            with self.assertRaises(ValueError):
                largest_string("abc"[: len(values)], state, m)

    def test_m_may_exceed_the_initial_count_of_ones(self):
        self.assertEqual(largest_sequence([3, 2, 1], "100", 3), [3, 2, 1])


class RandomTests(unittest.TestCase):
    def random_case(self, rng, max_n, pool=SMALL_VALUES):
        n = rng.randint(1, max_n)
        values = [rng.choice(pool) for _ in range(n)]
        state = "".join(rng.choice("0001") for _ in range(n))
        if "1" not in state:
            opened = rng.randrange(n)
            state = state[:opened] + "1" + state[opened + 1:]
        return values, state, n - state.index("1")

    def test_against_every_pick_order(self):
        rng = random.Random(109)
        for _ in range(400):
            values, state, reachable = self.random_case(rng, 6)
            for m in range(reachable + 1):
                with self.subTest(values=values, state=state, m=m):
                    self.assertEqual(largest_sequence(values, state, m),
                                     brute_best(values, state, m))

    def test_positions_against_literal_process(self):
        rng = random.Random(110)
        for _ in range(500):
            values, state, reachable = self.random_case(rng, 14)
            m = rng.randint(0, reachable)
            with self.subTest(values=values, state=state, m=m):
                self.assertEqual(largest_sequence_positions(values, state, m),
                                 literal_positions(values, state, m))

    def test_character_string_against_literal_process(self):
        rng = random.Random(113)
        for _ in range(300):
            letters, state, reachable = self.random_case(rng, 12, pool="abcz")
            elements = "".join(letters)
            m = rng.randint(0, reachable)
            expected = "".join(elements[i] for i in literal_positions(elements, state, m))
            with self.subTest(elements=elements, state=state, m=m):
                self.assertEqual(largest_string(elements, state, m), expected)

    def test_reuse_against_every_pick_order(self):
        rng = random.Random(111)
        for _ in range(300):
            values, state, _ = self.random_case(rng, 4)
            m = rng.randint(0, 6)
            with self.subTest(values=values, state=state, m=m):
                self.assertEqual(largest_sequence_with_reuse(values, state, m),
                                 brute_best(values, state, m, reuse=True))

    def test_picked_unlocks_against_every_pick_order(self):
        rng = random.Random(112)
        for _ in range(600):
            values, state, reachable = self.random_case(rng, 7)
            m = rng.randint(0, reachable)
            with self.subTest(values=values, state=state, m=m):
                self.assertEqual(largest_sequence_picked_unlocks(values, state, m),
                                 brute_best(values, state, m, only_picked=True))

    def test_many_chains_over_two_values(self):
        rng = random.Random(1099)
        for _ in range(250):
            n = rng.randint(4, 8)
            values = [rng.choice((1, 2)) for _ in range(n)]
            state = "1" + "".join(rng.choice("011") for _ in range(n - 1))
            with self.subTest(values=values, state=state):
                self.assertEqual(largest_sequence_picked_unlocks(values, state, 4),
                                 brute_best(values, state, 4, only_picked=True))


class LargeInputTests(unittest.TestCase):
    def test_large_single_chain(self):
        n = 200_000
        values = list(range(1, n + 1))
        self.assertEqual(largest_sequence(values, "1" + "0" * (n - 1), n), values)

    def test_large_all_open(self):
        n = 200_000
        values = list(range(1, n + 1))
        self.assertEqual(largest_sequence(values, "1" * n, n), values[::-1])


class AdversarialTests(unittest.TestCase):
    def test_new_one_does_not_restart_the_wait(self):
        # The 9 is one update away from its nearest 1, not three.
        self.assertEqual(largest_sequence([1, 1, 2, 9], "1010", 2), [2, 9])

    def test_wait_of_exactly_m_is_too_late(self):
        self.assertEqual(largest_sequence([2, 1, 9], "100", 2), [2, 1])
        self.assertEqual(largest_sequence([2, 1, 9], "100", 3), [2, 1, 9])

    def test_open_element_waits_behind_larger_late_ones(self):
        self.assertEqual(largest_sequence([5, 1, 9, 8], "1100", 4), [5, 9, 8, 1])
        self.assertEqual(largest_sequence([1, 5, 8, 9], "1100", 4), [5, 8, 9, 1])


class ReviewTests(unittest.TestCase):
    def test_one_update_opens_a_position_in_every_run(self):
        self.assertEqual(largest_sequence([1, 9, 1, 8, 1, 7], "101010", 4),
                         [1, 9, 8, 7])
        self.assertEqual(largest_sequence_positions([1, 9, 1, 8, 1, 7], "101010", 4),
                         [0, 1, 3, 5])

    def test_reuse_far_past_the_end(self):
        self.assertEqual(largest_sequence_with_reuse([1, 2], "10", 5),
                         [1, 2, 2, 2, 2])


if __name__ == "__main__":
    unittest.main()
