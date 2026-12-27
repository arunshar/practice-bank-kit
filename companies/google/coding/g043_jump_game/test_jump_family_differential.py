"""Every Jump Game variant checked against exhaustive path listing and repeated reachability sweeps on small inputs."""
from __future__ import annotations

import random
import unittest

SEED = 20261211


def _all_paths(nums):
    """List every index path from 0 to the last index that uses only allowed forward jumps."""
    n = len(nums)
    if n == 0:
        return []
    found = []

    def walk(path):
        i = path[-1]
        if i == n - 1:
            found.append(list(path))
            return
        for step in range(1, nums[i] + 1):
            j = i + step
            if j >= n:
                break
            path.append(j)
            walk(path)
            path.pop()

    walk([0])
    return found


def oracle_can_jump(nums):
    if not nums:
        return True
    return len(_all_paths(nums)) > 0


def oracle_min_jumps(nums):
    if not nums:
        return 0
    paths = _all_paths(nums)
    if not paths:
        return -1
    return min(len(p) for p in paths) - 1


def path_problem(nums, path):
    """Return None when path is one shortest jump path for nums, else a short reason.

    question.md asks for one actual shortest path and names no tie-break, so any
    shortest path is accepted. An unreachable last index must give None.
    """
    paths = _all_paths(nums)
    if not paths:
        return None if path is None else "the last index is unreachable, so the answer must be None"
    if path is None:
        return "the last index is reachable, but the answer was None"
    if path not in paths:
        return "the path is not a list of allowed jumps from index 0 to the last index"
    best = min(len(p) for p in paths)
    if len(path) != best:
        return f"the path uses {len(path) - 1} jumps, but the fewest is {best - 1}"
    return None


def oracle_reach_zero(arr, start):
    n = len(arr)
    if n == 0:
        return False
    seen = {start}
    changed = True
    while changed:
        changed = False
        for i in list(seen):
            for j in (i + arr[i], i - arr[i]):
                if 0 <= j < n and j not in seen:
                    seen.add(j)
                    changed = True
    return any(arr[i] == 0 for i in seen)


def oracle_equal_values(arr):
    n = len(arr)
    if n <= 1:
        return 0
    big = n + 5
    dist = [big] * n
    dist[0] = 0
    changed = True
    while changed:
        changed = False
        for i in range(n):
            if dist[i] == big:
                continue
            targets = [i - 1, i + 1] + [j for j in range(n) if arr[j] == arr[i]]
            for j in targets:
                if 0 <= j < n and dist[i] + 1 < dist[j]:
                    dist[j] = dist[i] + 1
                    changed = True
    return dist[n - 1] if dist[n - 1] != big else -1


def oracle_binary(s, min_jump, max_jump):
    n = len(s)
    if n == 0:
        return False
    reach = [False] * n
    reach[0] = s[0] == "0"
    changed = True
    while changed:
        changed = False
        for i in range(n):
            if not reach[i]:
                continue
            for j in range(i + min_jump, i + max_jump + 1):
                if j < n and s[j] == "0" and not reach[j]:
                    reach[j] = True
                    changed = True
    return reach[n - 1]


class JumpFamilyDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0
        big = 10 ** 5

        def check_base(nums):
            nonlocal checked
            want = oracle_can_jump(nums)
            got = solution.can_jump(list(nums))
            if got != want:
                self.fail(f"can_jump seed {SEED} {nums!r} got {got!r} want {want!r}")
            got = solution.can_jump_backward(list(nums))
            if got != want:
                self.fail(f"can_jump_backward seed {SEED} {nums!r} got {got!r} want {want!r}")
            checked += 2

        def check_forward(nums):
            nonlocal checked
            check_base(nums)
            want = oracle_min_jumps(nums)
            got = solution.min_jumps(list(nums))
            if got != want:
                self.fail(f"min_jumps seed {SEED} {nums!r} got {got!r} want {want!r}")
            got_path = solution.min_jumps_path(list(nums))
            if got_path is not None:
                got_path = list(got_path)
            problem = path_problem(nums, got_path)
            if problem:
                self.fail(f"min_jumps_path seed {SEED} {nums!r} got {got_path!r}: {problem}")
            sj = solution.StreamingJump()
            if sj.reachable():
                self.fail(f"stream before any push seed {SEED} {nums!r}")
            for k, v in enumerate(nums):
                expect = oracle_can_jump(nums[: k + 1])
                if sj.push(v) != expect:
                    self.fail(f"stream push seed {SEED} {nums[: k + 1]!r}")
                if sj.reachable() != expect:
                    self.fail(f"stream reachable seed {SEED} {nums[: k + 1]!r}")
            checked += 3 + 2 * len(nums)

        def check_zero(arr, start):
            nonlocal checked
            got, want = solution.can_reach_zero(list(arr), start), oracle_reach_zero(arr, start)
            if got != want:
                self.fail(f"can_reach_zero seed {SEED} {(arr, start)!r} got {got!r} want {want!r}")
            checked += 1

        def check_equal(arr):
            nonlocal checked
            got, want = solution.min_jumps_equal_values(list(arr)), oracle_equal_values(arr)
            if got != want:
                self.fail(f"min_jumps_equal_values seed {SEED} {arr!r} got {got!r} want {want!r}")
            checked += 1

        def check_binary(s, lo, hi):
            nonlocal checked
            got, want = solution.can_reach_binary(s, lo, hi), oracle_binary(s, lo, hi)
            if got != want:
                self.fail(f"can_reach_binary seed {SEED} {(s, lo, hi)!r} got {got!r} want {want!r}")
            checked += 1

        # question.md gives a convention for an empty array only in V0, so only V0 sees it.
        check_base([])

        forward_samples = [
            [0],
            [5],
            [big],
            [0, 1],
            [1, 0],
            [0, 0, 0],
            [1, 0, 0],
            [2, 0, 0],
            [1, 1, 1, 1],
            [2, 3, 1, 1, 4],
            [3, 2, 1, 0, 4],
            [2, 3, 0, 1, 4],
            [big, 0, 0, 0],
            [big, 1, 1],
            [1, 1, 0, 5],
            [2, 2, 2, 2, 2],
            [1, big, 0, 0, 0, 0],
            [big] * 7,
        ]
        for nums in forward_samples:
            check_forward(nums)

        # The start index is always valid, so no empty array is fed to V2.
        zero_samples = [
            ([0], 0),
            ([1], 0),
            ([big, 0], 0),
            ([3, 0, 2, 1, 2], 2),
            ([1, 1, 1], 1),
            ([2, 1, 0], 0),
        ]
        for arr, start in zero_samples:
            check_zero(arr, start)
        for start in range(7):
            check_zero([4, 2, 3, 0, 3, 1, 2], start)

        equal_samples = [
            [7],
            [5, 5, 5, 5],
            [1, 2, 3, 4],
            [-1, -2, -1, -3],
            [100, -23, -23, 404, 100, 23, 23, 23, 3, 404],
            [7, 6, 9, 6, 9, 6, 9, 7],
            [0, 1, 0, 2, 2, 3],
        ]
        for arr in equal_samples:
            check_equal(arr)

        # question.md guarantees s[0] == '0', so the string is never empty.
        binary_samples = [
            ("0", 1, 1),
            ("01", 1, 1),
            ("00", 1, 1),
            ("010", 1, 1),
            ("010", 2, 2),
            ("0000", 5, 7),
            ("0001", 1, 3),
            ("011010", 2, 3),
            ("01101110", 2, 3),
            ("0" * 9, 1, 9),
            ("0" * 9, 3, 3),
        ]
        for s, lo, hi in binary_samples:
            check_binary(s, lo, hi)

        rounds = 0
        while checked < 500 or rounds < 400:
            rounds += 1
            n = rng.randint(1, 9)
            nums = [rng.choice([0, 0, 1, 1, 2, 3, 4, big]) for _ in range(n)]
            check_forward(nums)

            arr = [rng.choice([0, 1, 1, 2, 3, 4, 6, big]) for _ in range(n)]
            check_zero(arr, rng.randrange(n))

            vals = [rng.randint(-2, 3) for _ in range(n)]
            check_equal(vals)

            s = "0" + "".join(rng.choice("0011") for _ in range(n - 1))
            lo = rng.randint(1, 4)
            hi = rng.randint(lo, 7)
            check_binary(s, lo, hi)


if __name__ == "__main__":
    unittest.main()
