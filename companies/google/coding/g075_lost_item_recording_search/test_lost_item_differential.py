"""Minute-by-minute scans and a step-by-step storage model check every lost item search."""
from __future__ import annotations

import itertools
import random
import unittest

SEED = 20261211


def all_minutes(days, hours, minutes):
    """Every (day, hour, minute) in storage order, oldest first."""
    return list(itertools.product(range(days), range(hours), range(minutes)))


def oracle_first_absent(order, is_present):
    """Scan every minute in storage order and return the first absent one."""
    for i, minute in enumerate(order):
        if not is_present(i):
            return minute
    return None


def oracle_boundary(order, is_present):
    """Scan every minute and return (last present minute, first absent minute)."""
    last_present = None
    for i, minute in enumerate(order):
        if not is_present(i):
            return last_present, minute
        last_present = minute
    return last_present, None


def oracle_runs(order, is_present):
    """Scan every minute and collect each run of absent minutes, inclusive."""
    runs, start, prev = [], None, None
    for i, minute in enumerate(order):
        here = is_present(i)
        if not here and start is None:
            start = minute
        elif here and start is not None:
            runs.append((start, prev))
            start = None
        prev = minute
    if start is not None:
        runs.append((start, prev))
    return runs


def ceil_log2(x):
    """Smallest r with 2**r >= x, for x >= 1."""
    return (x - 1).bit_length()


def min_rounds(outcomes, workers):
    """Smallest r with (workers + 1) ** r >= outcomes."""
    rounds, reach = 0, 1
    while reach < outcomes:
        reach *= workers + 1
        rounds += 1
    return rounds


class ModelArchive:
    """Replays checks one step at a time and counts each storage step from question.md."""

    def __init__(self, days, hours, minutes, folder, file, minute, cold, per_day, cold_days):
        self.days, self.hours, self.minutes = days, hours, minutes
        self.folder, self.file, self.minute, self.cold = folder, file, minute, cold
        self.per_day, self.cold_days = per_day, cold_days
        self.open_day = None
        self.open_hour = None
        self.unlocked = set()
        self.block_unlocked = False
        self.probes = 0
        self.folder_opens = 0
        self.file_opens = 0
        self.retrievals = 0

    def is_cold(self, day):
        return day >= self.days - self.cold_days

    def check(self, day, hour, minute):
        if not (0 <= day < self.days and 0 <= hour < self.hours and 0 <= minute < self.minutes):
            raise IndexError((day, hour, minute))
        if self.is_cold(day):
            if self.per_day:
                if day not in self.unlocked:
                    self.unlocked.add(day)
                    self.retrievals += 1
            elif not self.block_unlocked:
                self.block_unlocked = True
                self.retrievals += 1
        if day != self.open_day:
            # A new day folder closes the old hour file, so a file open follows.
            self.folder_opens += 1
            self.file_opens += 1
            self.open_day, self.open_hour = day, hour
        elif hour != self.open_hour:
            self.file_opens += 1
            self.open_hour = hour
        self.probes += 1

    def elapsed(self):
        return (self.folder_opens * self.folder + self.file_opens * self.file
                + self.probes * self.minute + self.retrievals * self.cold)


def recorder(pos, is_present):
    """A presence predicate that logs every call it receives."""
    calls = []

    def present(d, h, m):
        calls.append((d, h, m))
        i = pos.get((d, h, m))
        return True if i is None else is_present(i)

    return present, calls


class LostItemDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0
        full_d, full_h, full_m = 30, 24, 60
        full_order = all_minutes(full_d, full_h, full_m)
        full_pos = {mm: i for i, mm in enumerate(full_order)}
        full_n = len(full_order)

        def expect(ok, label, case):
            nonlocal checked
            if not ok:
                self.fail(f"{label} seed {SEED} {case!r}")
            checked += 1

        def make_costs(spec):
            folder, file, minute, cold, per_day = spec
            return solution.CostModel(folder=folder, file=file, minute=minute, cold=cold,
                                      cold_per_day=per_day)

        def replay_matches(archive, calls, size, spec, cold_days):
            d, h, m = size
            folder, file, minute, cold, per_day = spec
            model = ModelArchive(d, h, m, folder, file, minute, cold, per_day, cold_days)
            for c in calls:
                model.check(*c)
            want = model.elapsed()
            same_counts = (archive.probes, archive.folder_opens, archive.cold_retrievals) == (
                model.probes, model.folder_opens, model.retrievals)
            return same_counts and abs(archive.elapsed - want) <= 1e-6 * max(1.0, want), model

        default_spec = (2.0, 0.5, 0.1, 600.0, False)

        def run_search(fn, size, order, pos, is_present, spec, cold_days):
            present, calls = recorder(pos, is_present)
            d, h, m = size
            archive = solution.RecordingArchive(present, d, h, m, costs=make_costs(spec),
                                                cold_days=cold_days)
            got = fn(archive)
            ok, model = replay_matches(archive, calls, size, spec, cold_days)
            return got, archive, ok, model

        def check_monotone(size, order, pos, k, spec, cold_days, workers):
            d, h, m = size
            n = len(order)
            is_present = (lambda i: i < k)
            case = (size, k, spec, cold_days, workers)
            want = oracle_first_absent(order, is_present)

            got, archive, ok, _ = run_search(solution.find_disappearance, size, order, pos,
                                             is_present, spec, cold_days)
            expect(got == want, "find_disappearance", case)
            expect(ok, "find_disappearance cost replay", case)
            bound = ceil_log2(d + 1) + ceil_log2(h) + ceil_log2(m)
            expect(archive.probes <= bound, "find_disappearance probe bound", case)
            if size == (full_d, full_h, full_m) and spec == default_spec and cold_days == 0:
                expect(archive.elapsed < 20.0, "find_disappearance under 20 seconds", case)

            got, archive, ok, _ = run_search(solution.flat_binary_search, size, order, pos,
                                             is_present, spec, cold_days)
            expect(got == want, "flat_binary_search", case)
            expect(ok, "flat_binary_search cost replay", case)
            expect(archive.probes <= ceil_log2(n + 1), "flat_binary_search probe bound", case)

            got, archive, ok, _ = run_search(solution.find_boundary, size, order, pos,
                                             is_present, spec, cold_days)
            expect(got == oracle_boundary(order, is_present), "find_boundary", case)
            expect(ok, "find_boundary cost replay", case)

            got, archive, ok, _ = run_search(solution.find_disappearance_cold, size, order, pos,
                                             is_present, spec, cold_days)
            expect(got == want, "find_disappearance_cold", case)
            expect(ok, "find_disappearance_cold cost replay", case)
            hot_days = d - cold_days
            if want is not None and want[0] < hot_days:
                expect(archive.cold_retrievals == 0, "cold retrieval for a hot answer", case)
            elif cold_days > 0:
                # The first absent minute, or the last minute when nothing is absent, is cold
                # and must be probed, so at least one retrieval is unavoidable.
                if spec[4]:
                    expect(archive.cold_retrievals >= 1, "per-day cold retrieval missing", case)
                else:
                    expect(archive.cold_retrievals == 1, "block cold retrieval count", case)

            present, calls = recorder(pos, is_present)
            r = solution.parallel_find(present, workers, d, h, m, make_costs(spec))
            expect(r.answer == want, "parallel_find answer", case)
            expect(all(c in pos for c in calls), "parallel_find probe out of range", case)
            expect(r.probes == len(calls), "parallel_find probe count", case)
            expect(r.rounds <= r.probes <= r.rounds * workers, "parallel_find probes per round", case)
            # Every worker starts with no folder open, so the first round holds at least one
            # call that pays folder, file and minute. Every later round costs at least one
            # minute check, and no call costs more than folder, file and minute.
            slowest = spec[0] + spec[1] + spec[2]
            floor = slowest + (r.rounds - 1) * spec[2]
            expect(floor - 1e-9 <= r.wall_time <= r.rounds * slowest + 1e-9,
                   "parallel_find wall time", case)
            limit = min_rounds(n + 1, workers)
            if not (size == (full_d, full_h, full_m) and workers == 100):
                limit += 1
            expect(r.rounds <= limit, "parallel_find rounds", case)

        def check_scan(size, order, pos, bits, spec, cold_days):
            d, h, m = size
            is_present = (lambda i: bits[i])
            case = (size, [i for i, b in enumerate(bits) if not b], spec, cold_days)
            got, archive, ok, model = run_search(solution.find_all_missing_intervals, size, order,
                                                 pos, is_present, spec, cold_days)
            expect(got == oracle_runs(order, is_present), "find_all_missing_intervals", case)
            expect(ok, "find_all_missing_intervals cost replay", case)
            expect((archive.probes, archive.folder_opens, model.file_opens) == (d * h * m, d, d * h),
                   "find_all_missing_intervals storage order", case)

        # Hand-picked samples: indexing at the full size and at tiny sizes.
        for t in (0, 59, 60, 1439, 1440, 1440 + 61, full_n - 1):
            expect(solution.from_index(t) == full_order[t], "from_index", t)
            expect(solution.to_index(full_order[t]) == t, "to_index", full_order[t])
        for size in [(1, 1, 1), (2, 1, 3), (3, 4, 1), (2, 3, 5)]:
            d, h, m = size
            order = all_minutes(d, h, m)
            for t, mm in enumerate(order):
                expect(solution.from_index(t, h, m) == mm, "from_index small", (t, size))
                expect(solution.to_index(mm, h, m) == t, "to_index small", (mm, size))
            for k in (0, 1, len(order) - 1, len(order)):
                p = solution.make_flip_predicate(k, h, m)
                expect(all(p(*mm) == (i < k) for i, mm in enumerate(order)), "make_flip_predicate",
                       (k, size))
        flip = solution.make_flip_predicate(full_pos[(17, 13, 42)])
        expect((flip(17, 13, 41), flip(17, 13, 42), flip(0, 0, 0), flip(29, 23, 59))
               == (True, False, True, False), "make_flip_predicate defaults", (17, 13, 42))

        # The four examples from question.md, at the full 30 x 24 x 60 size.
        for k in (full_pos[(17, 13, 42)], full_n, 0, full_n - 1):
            check_monotone((full_d, full_h, full_m), full_order, full_pos, k, default_spec, 0, 100)
        # Follow-up 1 on the full size: ten cold days, both retrieval models.
        for k in (full_pos[(17, 0, 0)], full_pos[(19, 23, 59)], full_pos[(20, 0, 0)],
                  full_pos[(25, 12, 30)], full_n):
            for per_day in (False, True):
                spec = (2.0, 0.5, 0.1, 600.0, per_day)
                check_monotone((full_d, full_h, full_m), full_order, full_pos, k, spec, 10, 7)

        # Tiny windows and the reappearance variant edges.
        one = all_minutes(1, 1, 1)
        one_pos = {mm: i for i, mm in enumerate(one)}
        for k in (0, 1):
            for cold in (0, 1):
                check_monotone((1, 1, 1), one, one_pos, k, default_spec, cold, 1)
        small = all_minutes(2, 2, 2)
        small_pos = {mm: i for i, mm in enumerate(small)}
        for bits in ([True] * 8, [False] * 8, [False, True] * 4, [True] * 7 + [False]):
            check_scan((2, 2, 2), small, small_pos, bits, default_spec, 0)
        gaps = set(range(5, 8)) | {full_pos[(9, 0, 0)]} | set(range(full_n - 61, full_n))
        check_scan((full_d, full_h, full_m), full_order, full_pos,
                   [i not in gaps for i in range(full_n)], default_spec, 0)

        # Out-of-range checks and a bad worker count raise the documented errors.
        archive = solution.RecordingArchive(lambda d, h, m: True, 3, 4, 5)
        for bad in [(3, 0, 0), (0, 4, 0), (0, 0, 5), (-1, 0, 0), (0, -1, 0), (0, 0, -1), (30, 0, 0)]:
            with self.assertRaises(IndexError, msg=f"check seed {SEED} {bad!r}"):
                archive.check(*bad)
            checked += 1
        # test_solution pins ValueError for zero workers only. question.md gives no rule for
        # a negative count, so the differential does not test one.
        for args in ((solution.make_flip_predicate(1), 0),
                     (solution.make_flip_predicate(0, 1, 1), 0, 1, 1, 1),
                     (solution.make_flip_predicate(5, 2, 3), 0, 2, 2, 3)):
            with self.assertRaises(ValueError, msg=f"parallel_find seed {SEED} {args[1:]!r}"):
                solution.parallel_find(*args)
            checked += 1

        # A random walk of raw checks against the step-by-step model.
        def check_walk(size, bits, spec, cold_days, steps):
            d, h, m = size
            present, calls = recorder({mm: i for i, mm in enumerate(all_minutes(d, h, m))},
                                      lambda i: bits[i])
            archive = solution.RecordingArchive(present, d, h, m, costs=make_costs(spec),
                                                cold_days=cold_days)
            folder, file, minute, cold, per_day = spec
            model = ModelArchive(d, h, m, folder, file, minute, cold, per_day, cold_days)
            for day in range(d):
                expect(archive.is_cold(day) == model.is_cold(day), "is_cold",
                       (size, cold_days, day))
            done = []
            for probe in steps:
                done.append(probe)
                got = archive.check(*probe)
                model.check(*probe)
                want = model.elapsed()
                same = (got, archive.probes, archive.folder_opens, archive.cold_retrievals) == (
                    bits[(probe[0] * h + probe[1]) * m + probe[2]], model.probes,
                    model.folder_opens, model.retrievals)
                expect(same and abs(archive.elapsed - want) <= 1e-6 * max(1.0, want), "check walk",
                       (size, spec, cold_days, done))

        trials = 0
        while checked < 500 or trials < 300:
            trials += 1
            d, h, m = rng.randint(1, 5), rng.randint(1, 4), rng.randint(1, 5)
            size = (d, h, m)
            order = all_minutes(d, h, m)
            pos = {mm: i for i, mm in enumerate(order)}
            n = len(order)
            spec = (rng.choice([0.0, 1.0, 2.0, 3.0]), rng.choice([0.0, 0.25, 0.5]),
                    rng.choice([0.1, 0.5]), rng.choice([0.0, 60.0, 600.0]), rng.random() < 0.5)
            cold_days = rng.randint(0, d)
            k = rng.choice([0, n, n - 1, rng.randint(0, n)])
            check_monotone(size, order, pos, k, spec, cold_days, rng.randint(1, 12))

            bits = [rng.random() < 0.6 for _ in range(n)]
            check_scan(size, order, pos, bits, spec, rng.randint(0, d))

            steps, day, hour = [], rng.randrange(d), rng.randrange(h)
            for _ in range(rng.randint(1, 12)):
                # Each step stays in the open file, opens another hour, or switches day.
                roll = rng.random()
                if roll < 0.4:
                    pass
                elif roll < 0.7:
                    hour = rng.randrange(h)
                else:
                    day, hour = rng.randrange(d), rng.randrange(h)
                steps.append((day, hour, rng.randrange(m)))
            check_walk(size, bits, spec, rng.randint(0, d), steps)

            t = rng.randrange(n)
            expect(solution.from_index(t, h, m) == order[t], "from_index random", (t, size))
            expect(solution.to_index(order[t], h, m) == t, "to_index random", (order[t], size))
            p = solution.make_flip_predicate(k, h, m)
            expect(all(p(*mm) == (i < k) for i, mm in enumerate(order)), "make_flip_predicate random",
                   (k, size))


if __name__ == "__main__":
    unittest.main()
