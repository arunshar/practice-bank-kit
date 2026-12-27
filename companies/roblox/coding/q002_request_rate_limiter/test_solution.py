import random
import time
import unittest

from solution import (
    StreamingRateLimiter,
    multi_field_rate_limiter,
    multi_field_rate_limiter_with_limits,
    per_entity_rate_limiter,
    rate_limiter,
)


def brute_force(timestamps, fields, limits):
    """Rescan every earlier accepted request, for every field, on each decision."""
    accepted, out = [], []
    for i, t in enumerate(timestamps):
        ok = True
        for name, (window, cap) in limits.items():
            used = sum(
                1
                for j in accepted
                if fields[name][j] == fields[name][i] and t - window < timestamps[j] <= t
            )
            ok = ok and used < cap
        if ok:
            accepted.append(i)
        out.append(ok)
    return out


def random_times(rng, count):
    t, out = rng.randint(-5, 5), []
    for _ in range(count):
        t += rng.choice([0, 0, 1, 1, 2, 5])
        out.append(t)
    return out


def stream(limits, timestamps, fields):
    limiter = StreamingRateLimiter(limits)
    return [
        limiter.allow(t, {name: values[i] for name, values in fields.items()})
        for i, t in enumerate(timestamps)
    ]


class Part1Test(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(
            rate_limiter([1, 2, 3, 4, 5, 6], 3, 2), [True, True, False, True, True, False]
        )
        self.assertEqual(rate_limiter([1, 4], 3, 1), [True, True])
        self.assertEqual(rate_limiter([1, 2, 3, 4], 3, 2), [True, True, False, True])

    def test_boundary_on_both_sides(self):
        self.assertEqual(rate_limiter([0, 9], 10, 1), [True, False])
        self.assertEqual(rate_limiter([0, 10], 10, 1), [True, True])
        self.assertEqual(rate_limiter([0, 11], 10, 1), [True, True])

    def test_equal_timestamps(self):
        self.assertEqual(rate_limiter([5, 5, 5], 1, 2), [True, True, False])
        self.assertEqual(rate_limiter([5, 5, 6, 6], 1, 1), [True, False, True, False])

    def test_denied_requests_use_no_capacity(self):
        self.assertEqual(rate_limiter([0, 5, 9, 10], 10, 1), [True, False, False, True])

    def test_empty_zero_cap_and_large_cap(self):
        self.assertEqual(rate_limiter([], 3, 2), [])
        self.assertEqual(rate_limiter([1, 2], 3, 0), [False, False])
        self.assertEqual(rate_limiter([1, 1, 1], 3, 99), [True, True, True])

    def test_negative_timestamps(self):
        self.assertEqual(rate_limiter([-3, -1, 0], 3, 1), [True, False, True])

    def test_input_is_not_changed(self):
        times = [1, 2, 3]
        rate_limiter(times, 3, 1)
        self.assertEqual(times, [1, 2, 3])

    def test_invalid_input(self):
        for args in (
            ([1], 0, 1), ([1], -1, 1), ([1], 3, -1), ([2, 1], 3, 1), ([1, 3, 2], 3, 1),
            ([1.5], 3, 1), ([True], 3, 1), ([1], 3.0, 1), ([1], True, 1), ([1], 3, True),
            ([], 0, 1), (["1"], 3, 1),
        ):
            with self.subTest(args=args), self.assertRaises(ValueError):
                rate_limiter(*args)

    def test_random_against_brute_force(self):
        rng = random.Random(2)
        for _ in range(400):
            times = random_times(rng, rng.randint(0, 30))
            window, cap = rng.randint(1, 8), rng.randint(0, 5)
            want = brute_force(times, {"all": [0] * len(times)}, {"all": (window, cap)})
            self.assertEqual(rate_limiter(times, window, cap), want, (times, window, cap))

    def test_large_input(self):
        times = list(range(200_000))
        start = time.perf_counter()
        got = rate_limiter(times, 100_000, 50_000)
        self.assertLess(time.perf_counter() - start, 4)
        # The first 50,000 pass, then nothing passes until time 100,000.
        self.assertEqual(got, [t % 100_000 < 50_000 for t in times])


class Part2Test(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(
            per_entity_rate_limiter(
                [1, 2, 3, 4, 5], [1, 1, 2, 1, 2], ["A", "A", "A", "A", "B"], 3, 1
            ),
            [True, False, False, True, True],
        )
        self.assertEqual(
            per_entity_rate_limiter([10, 11], [1, 2], ["game-1", "game-1"], 10, 1),
            [True, False],
        )

    def test_denied_by_experience_uses_no_user_capacity(self):
        self.assertEqual(
            per_entity_rate_limiter([1, 2, 3], [1, 2, 2], ["A", "A", "B"], 10, 1),
            [True, False, True],
        )

    def test_denied_by_user_uses_no_experience_capacity(self):
        self.assertEqual(
            per_entity_rate_limiter([1, 2, 3], [1, 1, 2], ["A", "B", "B"], 10, 1),
            [True, False, True],
        )

    def test_user_cap_holds_across_experiences(self):
        self.assertEqual(
            per_entity_rate_limiter([1, 2, 3], [1, 1, 1], ["A", "B", "C"], 10, 2),
            [True, True, False],
        )

    def test_same_label_in_both_fields(self):
        # User "7" and experience "7" must not share a window.
        self.assertEqual(
            per_entity_rate_limiter([1, 2, 3], ["7", "8", "7"], ["9", "7", "6"], 10, 1),
            [True, True, False],
        )

    def test_boundary_and_equal_times(self):
        self.assertEqual(
            per_entity_rate_limiter([0, 9, 10, 10], [1] * 4, ["A"] * 4, 10, 1),
            [True, False, True, False],
        )

    def test_empty_and_zero_cap(self):
        self.assertEqual(per_entity_rate_limiter([], [], [], 3, 1), [])
        self.assertEqual(per_entity_rate_limiter([1], [1], ["A"], 3, 0), [False])

    def test_invalid_input(self):
        for args in (
            ([1, 2], [1], ["A", "A"], 3, 1), ([1, 2], [1, 1], ["A"], 3, 1),
            ([1], [1, 1], ["A", "A"], 3, 1), ([2, 1], [1, 1], ["A", "A"], 3, 1),
            ([1], [1], ["A"], 0, 1), ([1], [1], ["A"], 3, -1),
        ):
            with self.subTest(args=args), self.assertRaises(ValueError):
                per_entity_rate_limiter(*args)

    def test_random_against_brute_force(self):
        rng = random.Random(3)
        for _ in range(400):
            times = random_times(rng, rng.randint(0, 35))
            users = [rng.randint(1, 3) for _ in times]
            games = [rng.choice("ABC") for _ in times]
            window, cap = rng.randint(1, 10), rng.randint(0, 4)
            fields = {"user": users, "experience": games}
            limit = (window, cap)
            want = brute_force(times, fields, {"user": limit, "experience": limit})
            self.assertEqual(per_entity_rate_limiter(times, users, games, window, cap), want)
            self.assertEqual(multi_field_rate_limiter(times, fields, window, cap), want)


class AdversarialTest(unittest.TestCase):
    def test_equal_entries_expire_together(self):
        self.assertEqual(
            rate_limiter([0, 0, 0, 2, 3, 3, 3], 3, 2),
            [True, True, False, False, True, True, False],
        )

    def test_smallest_window_counts_only_equal_times(self):
        self.assertEqual(rate_limiter([-1, 0, 0, 1], 1, 1), [True, True, False, True])

    def test_falsy_and_negative_labels(self):
        self.assertEqual(
            per_entity_rate_limiter([1, 2, 3, 4], [0, -1, 0, -1], ["", "", "x", "x"], 10, 1),
            [True, False, False, True],
        )

    def test_huge_numbers_stay_exact(self):
        # These values differ by one, and a float could not tell them apart.
        big = 10**18
        self.assertEqual(rate_limiter([1, big, big + 1], big, 1), [True, False, True])

    def test_zero_cap_in_one_field_blocks_everything(self):
        fields = {"user": [1, 2], "ip": ["x", "y"]}
        limits = {"user": (5, 9), "ip": (5, 0)}
        self.assertEqual(
            multi_field_rate_limiter_with_limits([1, 2], fields, limits), [False, False]
        )
        limiter = StreamingRateLimiter(limits)
        self.assertFalse(limiter.allow(1, {"user": 1, "ip": "x"}))
        self.assertEqual(limiter.tracked_entities(), 0)


class MultiFieldTest(unittest.TestCase):
    def test_third_field_can_deny(self):
        fields = {"user": [1, 2, 3], "experience": ["A", "B", "C"], "ip": ["x", "x", "y"]}
        self.assertEqual(multi_field_rate_limiter([1, 2, 3], fields, 10, 1), [True, False, True])

    def test_one_limit_per_field(self):
        fields = {"user": [1, 1, 1, 2, 1], "experience": ["A"] * 5}
        limits = {"user": (2, 1), "experience": (10, 3)}
        self.assertEqual(
            multi_field_rate_limiter_with_limits([0, 1, 2, 3, 9], fields, limits),
            [True, False, True, True, False],
        )

    def test_pair_as_one_field(self):
        fields = {"pair": [(1, "A"), (1, "B"), (1, "A")]}
        self.assertEqual(multi_field_rate_limiter([1, 2, 3], fields, 10, 1), [True, True, False])

    def test_none_is_an_ordinary_value(self):
        self.assertEqual(multi_field_rate_limiter([1, 2], {"ip": [None, None]}, 9, 1), [True, False])

    def test_no_fields_means_no_limit(self):
        self.assertEqual(multi_field_rate_limiter([1, 1], {}, 5, 0), [True, True])
        self.assertEqual(multi_field_rate_limiter_with_limits([1, 1], {}, {}), [True, True])

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            multi_field_rate_limiter([1, 2], {"user": [1]}, 3, 1)
        with self.assertRaises(ValueError):
            multi_field_rate_limiter([1], {"user": [1, 2]}, 3, 1)
        with self.assertRaises(ValueError):
            multi_field_rate_limiter([1], {}, 0, 1)
        with self.assertRaises(ValueError):
            multi_field_rate_limiter([2, 1], {"user": [1, 1]}, 3, 1)
        for limits in ({}, {"user": (3, 1), "ip": (3, 1)}, {"ip": (3, 1)},
                       {"user": (0, 1)}, {"user": (3, -1)}):
            with self.subTest(limits=limits), self.assertRaises(ValueError):
                multi_field_rate_limiter_with_limits([1], {"user": [1]}, limits)
        with self.assertRaises(TypeError):
            multi_field_rate_limiter([1], {"user": [[1]]}, 3, 1)

    def test_random_against_brute_force(self):
        rng = random.Random(4)
        for _ in range(400):
            times = random_times(rng, rng.randint(0, 35))
            fields, limits = {}, {}
            for name in ("user", "experience", "ip")[: rng.randint(1, 3)]:
                fields[name] = [rng.randint(0, 2) for _ in times]
                limits[name] = (rng.randint(1, 12), rng.randint(0, 6))
            want = brute_force(times, fields, limits)
            self.assertEqual(multi_field_rate_limiter_with_limits(times, fields, limits), want)
            self.assertEqual(stream(limits, times, fields), want)


class StreamingTest(unittest.TestCase):
    def test_source_example(self):
        fields = {"user": [1, 1, 2, 1, 2], "experience": ["A", "A", "A", "A", "B"]}
        limits = {"user": (3, 1), "experience": (3, 1)}
        self.assertEqual(
            stream(limits, [1, 2, 3, 4, 5], fields), [True, False, False, True, True]
        )

    def test_state_of_idle_entities_goes_away(self):
        limiter = StreamingRateLimiter({"user": (5, 1), "experience": (20, 1000)})
        self.assertEqual(limiter.tracked_entities(), 0)
        for t in range(100):
            self.assertTrue(limiter.allow(t, {"user": t, "experience": "A"}))
        # Users 95 to 99 and experience A.
        self.assertEqual(limiter.tracked_entities(), 6)
        self.assertTrue(limiter.allow(1000, {"user": 0, "experience": "B"}))
        self.assertEqual(limiter.tracked_entities(), 2)

    def test_denied_request_leaves_no_state(self):
        limiter = StreamingRateLimiter({"user": (5, 1), "experience": (5, 1)})
        self.assertTrue(limiter.allow(0, {"user": 1, "experience": "A"}))
        self.assertFalse(limiter.allow(1, {"user": 2, "experience": "A"}))
        self.assertEqual(limiter.tracked_entities(), 2)

    def test_denial_still_expires_every_field(self):
        limiter = StreamingRateLimiter({"user": (9, 1), "ip": (2, 1)})
        self.assertTrue(limiter.allow(0, {"user": 1, "ip": "x"}))
        self.assertFalse(limiter.allow(2, {"user": 1, "ip": "y"}))
        self.assertEqual(limiter.tracked_entities(), 1)

    def test_failed_call_changes_nothing(self):
        limiter = StreamingRateLimiter({"user": (5, 1)})
        self.assertTrue(limiter.allow(10, {"user": 1}))
        for t, values in ((9, {"user": 2}), (50, {}), (50, {"user": 1, "ip": 2}),
                          (50.0, {"user": 1}), (True, {"user": 1})):
            with self.subTest(t=t, values=values), self.assertRaises(ValueError):
                limiter.allow(t, values)
        with self.assertRaises(TypeError):
            limiter.allow(50, {"user": [1]})
        self.assertEqual(limiter.tracked_entities(), 1)
        self.assertFalse(limiter.allow(14, {"user": 1}))
        self.assertTrue(limiter.allow(15, {"user": 1}))

    def test_changing_the_limits_dict_later_has_no_effect(self):
        limits = {"user": (5, 1)}
        limiter = StreamingRateLimiter(limits)
        limits["user"] = (5, 9)
        self.assertTrue(limiter.allow(0, {"user": 1}))
        self.assertFalse(limiter.allow(1, {"user": 1}))

    def test_invalid_limits(self):
        for limit in ((0, 1), (5, -1), (5, 1.0)):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                StreamingRateLimiter({"user": limit})

    def test_tracked_entities_against_brute_force(self):
        rng = random.Random(5)
        for _ in range(100):
            limits = {"user": (rng.randint(1, 8), 2), "ip": (rng.randint(1, 8), 3)}
            limiter, accepted = StreamingRateLimiter(limits), []
            for t in random_times(rng, 30):
                values = {"user": rng.randint(0, 4), "ip": rng.randint(0, 4)}
                if limiter.allow(t, values):
                    accepted.append((t, values))
                live = {
                    (name, v[name]) for s, v in accepted for name in limits
                    if s > t - limits[name][0]
                }
                self.assertEqual(limiter.tracked_entities(), len(live))


if __name__ == "__main__":
    unittest.main()
