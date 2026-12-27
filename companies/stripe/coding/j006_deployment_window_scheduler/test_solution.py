"""Tests for j006. Run: practicebank test j006 --target solution"""
import random
import unittest

from solution import (
    deployable_intervals,
    intersect_intervals,
    next_deployment_windows,
    next_windows_within_week,
    solve,
    subtract_intervals,
    to_week_coordinates,
    union_intervals,
)

W = 10080


# ---------------------------------------------------------------- brute force, minute by minute

def minute_map(rows, with_offset):
    """good[m] says whether minute m of the UTC week is deployable."""
    allowed, frozen = [False] * W, [False] * W
    for row in rows:
        parts = row.split(",")
        start, end = int(parts[0]), int(parts[1])
        offset = int(parts[3]) if with_offset else 0
        if end < start:
            end += W
        target = allowed if parts[2] == "allowed" else frozen
        for minute in range(start, end):
            target[(minute - offset) % W] = True
    return [a and not f for a, f in zip(allowed, frozen)]


def runs(flags, base=0):
    out, start = [], None
    for i, flag in enumerate(list(flags) + [False]):
        if flag and start is None:
            start = i
        elif not flag and start is not None:
            out.append([start + base, i + base])
            start = None
    return out


def brute_part2(rows, search_weeks=1):
    now, lead, minimum, k = map(int, rows[0].split(","))
    good = minute_map(rows[1:], True)
    earliest = now + lead
    limit = earliest + search_weeks * W
    size = search_weeks * W + minimum + 1
    room = [0] * (size + 1)  # room[i] = deployable minutes in a row from earliest + i
    for i in range(size - 1, -1, -1):
        room[i] = room[i + 1] + 1 if good[(earliest + i) % W] else 0
    out, t = [], earliest
    while t < limit and len(out) < k:
        if room[t - earliest] >= minimum:
            out.append([t, t + minimum])
            t += minimum
        else:
            t += 1
    return out


def brute_within_week(rows):
    now, lead, minimum, k = map(int, rows[0].split(","))
    good = minute_map(rows[1:], True)
    out = []
    for start, end in runs(good[now + lead:], now + lead):
        if end - start > minimum:
            for i in range((end - start) // minimum):
                out.append([start + i * minimum, start + (i + 1) * minimum])
    return out[:k]


def random_rows(rng, with_offset):
    rows = []
    long_rows = rng.random() < 0.3
    for _ in range(rng.randint(0, 8)):
        kind = rng.choice(["allowed", "allowed", "freeze"])
        if rng.random() < 0.5:  # crowd rows around the week boundary
            start = (rng.randint(-30, 30) * 10) % (W + 1)
        else:
            start = rng.randint(0, W)
        size = rng.randint(0, W if long_rows else 400)
        if kind == "freeze":
            size = min(size, 300)
        end = start + size
        if end > W:
            end -= W
        row = f"{start},{end},{kind}"
        if with_offset:
            row += f",{rng.choice([0, 60, -60, 330, -480, 840, -720, 3])}"
        rows.append(row)
    return rows


class TestPart1(unittest.TestCase):
    def test_source_example(self):
        rows = ["540,600,allowed", "570,585,freeze"]
        self.assertEqual(solve("part1", rows), [[540, 570], [585, 600]])

    def test_question_example_merge(self):
        rows = ["100,200,allowed", "200,300,allowed", "250,400,allowed", "0,50,freeze"]
        self.assertEqual(deployable_intervals(rows), [[100, 400]])

    def test_empty_input_and_only_freezes(self):
        self.assertEqual(deployable_intervals([]), [])
        self.assertEqual(deployable_intervals(["0,100,freeze"]), [])

    def test_freeze_covers_window(self):
        self.assertEqual(deployable_intervals(["100,200,allowed", "50,250,freeze"]), [])
        self.assertEqual(deployable_intervals(["100,200,allowed", "100,200,freeze"]), [])

    def test_freeze_touches_window_edges(self):
        rows = ["100,200,allowed", "50,100,freeze", "200,250,freeze"]
        self.assertEqual(deployable_intervals(rows), [[100, 200]])

    def test_one_freeze_spans_two_windows(self):
        rows = ["0,100,allowed", "200,300,allowed", "400,500,allowed", "50,450,freeze"]
        self.assertEqual(deployable_intervals(rows), [[0, 50], [450, 500]])

    def test_touching_freezes_leave_no_gap(self):
        rows = ["0,100,allowed", "20,40,freeze", "40,60,freeze"]
        self.assertEqual(deployable_intervals(rows), [[0, 20], [60, 100]])

    def test_zero_length_rows_do_nothing(self):
        self.assertEqual(deployable_intervals(["10,10,allowed"]), [])
        self.assertEqual(deployable_intervals(["0,100,allowed", "50,50,freeze"]), [[0, 100]])

    def test_full_week_and_end_at_boundary(self):
        self.assertEqual(deployable_intervals(["0,10080,allowed"]), [[0, W]])
        self.assertEqual(deployable_intervals(["10000,10080,allowed"]), [[10000, W]])

    def test_row_that_wraps_is_reported_in_two_pieces(self):
        rows = ["10000,60,allowed", "10,20,freeze"]
        self.assertEqual(deployable_intervals(rows), [[0, 10], [20, 60], [10000, W]])
        self.assertEqual(deployable_intervals(["10080,60,allowed"]), [[0, 60]])
        self.assertEqual(deployable_intervals(["10080,0,allowed"]), [])

    def test_spaces_are_ignored(self):
        self.assertEqual(deployable_intervals([" 1 , 5 , allowed "]), [[1, 5]])

    def test_bad_rows(self):
        for row in ["-1,5,allowed", "0,10081,allowed", "10081,5,freeze", "0,5,open", "0,5",
                    "0,5,allowed,0", "", "a,5,allowed", "1_0,50,allowed", "1.0,5,allowed",
                    "\u0661,5,allowed", "\u00b2,5,allowed", ",5,allowed", "0,5,Allowed"]:
            with self.subTest(row=row), self.assertRaises(ValueError):
                deployable_intervals([row])

    def test_unknown_part(self):
        for part in ["part3", "", "1"]:
            with self.subTest(part=part), self.assertRaises(ValueError):
                solve(part, [])


class TestPart2(unittest.TestCase):
    CROSSING = ["10000,20,45,3", "9960,10080,allowed,0", "0,90,allowed,0", "30,40,freeze,0"]

    def test_negative_offset_example(self):
        rows = ["0,0,60,5", "540,660,allowed,-480"]
        self.assertEqual(solve("part2", rows), [[1020, 1080], [1080, 1140]])

    def test_positive_offset_example(self):
        rows = ["0,0,60,5", "30,150,allowed,60"]
        self.assertEqual(solve("part2", rows), [[0, 60], [10050, 10110]])

    def test_crossing_example(self):
        self.assertEqual(solve("part2", self.CROSSING),
                         [[10020, 10065], [10065, 10110], [10120, 10165]])

    def test_negative_offset_past_the_boundary(self):
        rows = ["0,0,60,5", "10000,10080,allowed,-60"]
        # UTC 10060..10140, which is also -20..60 for the week before.
        self.assertEqual(next_deployment_windows(rows), [[0, 60], [10060, 10120]])

    def test_each_row_uses_its_own_offset(self):
        rows = ["0,0,30,9", "600,720,allowed,60", "600,630,freeze,30"]
        self.assertEqual(next_deployment_windows(rows), [[540, 570], [600, 630], [630, 660]])

    def test_length_equal_to_minimum_counts(self):
        rows = ["100,20,30,5", "100,150,allowed,0"]
        self.assertEqual(next_deployment_windows(rows)[0], [120, 150])
        rows = ["100,21,30,5", "100,150,allowed,0"]
        self.assertEqual(next_deployment_windows(rows), [[W + 100, W + 130]])

    def test_window_that_ends_at_the_boundary(self):
        rows = ["0,10020,60,1", "9000,10080,allowed,0"]
        self.assertEqual(next_deployment_windows(rows), [[10020, W]])

    def test_leftover_is_dropped(self):
        rows = ["0,0,60,9", "0,150,allowed,0"]
        self.assertEqual(next_deployment_windows(rows), [[0, 60], [60, 120]])

    def test_last_start_is_exclusive(self):
        rows = ["0,0,60,1000", "0,10080,allowed,0"]
        out = next_deployment_windows(rows)
        self.assertEqual(len(out), 168)
        self.assertEqual(out[-1], [W - 60, W])

    def test_window_may_end_after_the_search_week(self):
        rows = ["10079,0,100,5", "10070,200,allowed,0"]
        self.assertEqual(next_deployment_windows(rows),
                         [[10079, 10179], [10179, 10279], [20150, 20250]])

    def test_minimum_of_a_whole_week(self):
        rows = ["10079,0,10080,5", "0,10080,allowed,300"]
        self.assertEqual(next_deployment_windows(rows), [[10079, 10079 + W]])
        rows.append("5,6,freeze,0")
        self.assertEqual(next_deployment_windows(rows), [])

    def test_large_lead_time(self):
        rows = [f"100,{1000 * W},60,1", "50,160,allowed,0"]
        self.assertEqual(next_deployment_windows(rows), [[1000 * W + 100, 1000 * W + 160]])

    def test_k_limits(self):
        rows = ["0,0,60,0", "0,600,allowed,0"]
        self.assertEqual(next_deployment_windows(rows), [])
        rows[0] = "0,0,60,2"
        self.assertEqual(next_deployment_windows(rows), [[0, 60], [60, 120]])

    def test_no_rows_after_header(self):
        self.assertEqual(next_deployment_windows(["0,0,1,5"]), [])

    def test_more_search_weeks(self):
        rows = ["0,0,60,3", "100,170,allowed,0"]
        self.assertEqual(next_deployment_windows(rows), [[100, 160]])
        self.assertEqual(next_deployment_windows(rows, search_weeks=5),
                         [[100, 160], [W + 100, W + 160], [2 * W + 100, 2 * W + 160]])
        with self.assertRaises(ValueError):
            next_deployment_windows(rows, search_weeks=0)

    def test_bad_input(self):
        good = "0,60,allowed,0"
        for rows in [[], ["0,0,60"], ["-1,0,60,1"], ["10080,0,60,1"], ["0,-1,60,1"],
                     ["0,0,0,1"], ["0,0,-5,1"], ["0,0,10081,1"], ["0,0,60,-1"], ["x,0,60,1"],
                     ["0,0,60,1", "0,60,allowed"], ["0,0,60,1", "0,60,allowed,x"], [good]]:
            with self.subTest(rows=rows):
                with self.assertRaises(ValueError):
                    next_deployment_windows(rows)
                with self.assertRaises(ValueError):
                    next_windows_within_week(rows)


class TestVariants(unittest.TestCase):
    def test_within_week_cuts_at_the_boundary(self):
        self.assertEqual(next_windows_within_week(TestPart2.CROSSING), [[10020, 10065]])

    def test_within_week_is_strict(self):
        self.assertEqual(next_windows_within_week(["0,0,60,5", "0,60,allowed,0"]), [])
        self.assertEqual(next_windows_within_week(["0,0,60,5", "0,61,allowed,0"]), [[0, 60]])
        self.assertEqual(next_windows_within_week(["0,0,60,5", "0,120,allowed,0"]),
                         [[0, 60], [60, 120]])

    def test_within_week_cutoff_at_or_after_the_boundary(self):
        for lead in (79, 80, 81, 20000):
            rows = [f"10000,{lead},1,5", "0,10080,allowed,0"]
            with self.subTest(lead=lead):
                self.assertEqual(next_windows_within_week(rows), [])
        rows = ["10000,78,1,5", "0,10080,allowed,0"]
        self.assertEqual(next_windows_within_week(rows), [[10078, 10079], [10079, 10080]])

    def test_within_week_k(self):
        rows = ["0,0,10,2", "0,100,allowed,0"]
        self.assertEqual(next_windows_within_week(rows), [[0, 10], [10, 20]])

    def test_week_coordinates(self):
        self.assertEqual(to_week_coordinates([[10065, 10110], [10120, 10165], [20160, 20170]]),
                         [[10065, 10110], [40, 85], [0, 10]])
        self.assertEqual(to_week_coordinates([]), [])

    def test_helpers(self):
        self.assertEqual(union_intervals([(5, 7), (1, 3), (3, 4), (9, 9), (2, 3)]),
                         [(1, 4), (5, 7)])
        self.assertEqual(union_intervals([(0, 10), (2, 3)]), [(0, 10)])
        self.assertEqual(subtract_intervals([(0, 10)], [(3, 4), (8, 12)]), [(0, 3), (4, 8)])
        self.assertEqual(intersect_intervals([(0, 5), (7, 9)], [(5, 8)]), [(7, 8)])
        with self.assertRaises(ValueError):
            union_intervals([(3, 1)])


class TestRandom(unittest.TestCase):
    def test_helpers_against_sets(self):
        rng = random.Random(6)
        for _ in range(3000):
            def pick():
                out = []
                for _ in range(rng.randint(0, 6)):
                    start = rng.randint(-10, 25)
                    out.append((start, start + rng.randint(0, 8)))
                return out
            a, b = pick(), pick()
            sa = {m for s, e in a for m in range(s, e)}
            sb = {m for s, e in b for m in range(s, e)}

            def as_runs(minutes):
                return [tuple(r) for r in runs([m in minutes for m in range(-10, 40)], -10)]
            self.assertEqual(union_intervals(a), as_runs(sa))
            self.assertEqual(subtract_intervals(a, b), as_runs(sa - sb))
            self.assertEqual(intersect_intervals(a, b), as_runs(sa & sb))

    def test_part1_against_minutes(self):
        rng = random.Random(1)
        for _ in range(250):
            rows = random_rows(rng, False)
            self.assertEqual(deployable_intervals(rows), runs(minute_map(rows, False)), rows)

    def test_part2_against_minutes(self):
        rng = random.Random(2)
        for _ in range(300):
            minimum = rng.choice([1, 15, 45, 60, 100, 240, rng.randint(1, W)])
            now = rng.choice([0, W - 1, rng.randint(0, W - 1)])
            lead = rng.choice([0, 30, rng.randint(0, 3 * W)])
            rows = [f"{now},{lead},{minimum},{rng.choice([1, 3, 10, 500])}"]
            rows += random_rows(rng, True)
            weeks = rng.choice([1, 1, 2])
            self.assertEqual(next_deployment_windows(rows, weeks), brute_part2(rows, weeks), rows)

    def test_within_week_against_minutes(self):
        rng = random.Random(3)
        for _ in range(250):
            now = rng.randint(0, W - 1)
            rows = [f"{now},{rng.choice([0, 30, 600])},{rng.choice([1, 10, 45, 60, 200])},"
                    f"{rng.choice([1, 3, 500])}"] + random_rows(rng, True)
            self.assertEqual(next_windows_within_week(rows), brute_within_week(rows), rows)


class TestAdversarial(unittest.TestCase):
    def test_huge_offsets_keep_a_stretch_whole(self):
        for weeks in (10**12, -10**12):
            rows = ["0,0,60,3", f"10050,30,allowed,{weeks * W}"]
            self.assertEqual(next_deployment_windows(rows), [[10050, 10110]])

    def test_zones_that_meet_at_the_boundary(self):
        # Two rows from different zones touch at Monday 00:00 UTC, and a third zone freezes there.
        rows = ["10000,0,40,9", "10110,60,allowed,60"]
        with self.assertRaises(ValueError):  # a local endpoint above 10080 is malformed
            next_deployment_windows(rows)
        rows = ["10000,0,40,9", "10020,10080,allowed,0", "60,120,allowed,60", "9960,9961,freeze,-120"]
        self.assertEqual(next_deployment_windows(rows), [[10020, 10060], [10081, 10121]])

    def test_duplicate_rows_and_a_full_week_freeze(self):
        self.assertEqual(deployable_intervals(["5,9,allowed"] * 3 + ["7,8,freeze"] * 3), [[5, 7], [8, 9]])
        rows = ["7,0,1,5", "0,10080,allowed,0", "0,10080,freeze,333"]
        self.assertEqual(next_deployment_windows(rows), [])
        self.assertEqual(next_windows_within_week(rows), [])

    def test_non_ascii_digits_are_rejected(self):
        for row in ("\u0661,20,allowed", "1,\u00b2,allowed", "1_0,20,allowed", "-1,20,allowed"):
            with self.assertRaises(ValueError):
                deployable_intervals([row])


if __name__ == "__main__":
    unittest.main()
