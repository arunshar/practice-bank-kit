"""g043: Jump Game family. Optimal solutions with the Python 3 standard library only."""

from collections import defaultdict, deque
from typing import Dict, List, Optional, Sequence


def can_jump(nums: Sequence[int]) -> bool:
    """V0: return True when the last index is reachable from index 0.

    Greedy: keep the farthest index reachable so far. If the scan reaches an
    index beyond that frontier, the index (and everything after it) is cut off.
    Time O(n), extra space O(1).
    """
    if not nums:
        return True  # Convention: an empty array has nothing left to reach.
    last = len(nums) - 1
    farthest = 0
    for i, step in enumerate(nums):
        if i > farthest:
            return False
        farthest = max(farthest, i + step)
        if farthest >= last:
            return True
    return True


def can_jump_backward(nums: Sequence[int]) -> bool:
    """V0, second form: walk from the end and move the goal left.

    Index i is good when i + nums[i] reaches the current goal. The answer is
    whether the goal reaches index 0. Time O(n), extra space O(1).
    """
    if not nums:
        return True
    goal = len(nums) - 1
    for i in range(len(nums) - 2, -1, -1):
        if i + nums[i] >= goal:
            goal = i
    return goal == 0


def min_jumps(nums: Sequence[int]) -> int:
    """V1: fewest jumps from index 0 to the last index, or -1 if unreachable.

    Implicit BFS by levels. [start, end] is the window reachable with `jumps`
    jumps. Scanning that window gives the farthest index for jumps + 1.
    Time O(n), extra space O(1).
    """
    n = len(nums)
    if n <= 1:
        return 0
    jumps = 0
    end = 0        # Last index reachable with `jumps` jumps.
    farthest = 0   # Farthest index reachable with `jumps + 1` jumps.
    for i in range(n - 1):
        if i > end:
            return -1
        farthest = max(farthest, i + nums[i])
        if i == end:
            if farthest <= end:
                return -1  # The next level adds no new index.
            jumps += 1
            end = farthest
            if end >= n - 1:
                return jumps
    return jumps if end >= n - 1 else -1


def min_jumps_path(nums: Sequence[int]) -> Optional[List[int]]:
    """Follow-up: one shortest list of indices from 0 to the last index.

    During the level scan, record for each new level boundary which index
    produced it. Then rebuild the path backward: for each target, take the
    smallest index whose jump covers it. Time O(n), extra space O(n).
    Returns None when the last index is unreachable.
    """
    n = len(nums)
    if n == 0:
        return None
    if n == 1:
        return [0]
    # parent[j] = smallest i < j with i + nums[i] >= j and i reachable.
    # Because reachable indices form a prefix, a moving pointer finds it.
    if not can_jump(nums):
        return None
    parent = [0] * n
    i = 0
    for j in range(1, n):
        while i + nums[i] < j:
            i += 1
        parent[j] = i
    # The smallest parent has the smallest jump count (counts are monotone
    # non-decreasing in the index), so following parents gives a shortest path.
    path = [n - 1]
    while path[-1] != 0:
        path.append(parent[path[-1]])
    path.reverse()
    return path


def can_reach_zero(arr: Sequence[int], start: int) -> bool:
    """V2: jump to i + arr[i] or i - arr[i]; can we reach any value 0?

    Plain BFS over at most n states. Time O(n), extra space O(n).
    """
    n = len(arr)
    if not 0 <= start < n:
        return False
    seen = [False] * n
    seen[start] = True
    queue = deque([start])
    while queue:
        i = queue.popleft()
        if arr[i] == 0:
            return True
        for j in (i + arr[i], i - arr[i]):
            if 0 <= j < n and not seen[j]:
                seen[j] = True
                queue.append(j)
    return False


def min_jumps_equal_values(arr: Sequence[int]) -> int:
    """V3: moves are i - 1, i + 1, or any j with arr[j] == arr[i].

    BFS from index 0. The key trick: after the first time a value's group is
    expanded, delete the group, so each group costs O(size) once overall.
    Time O(n), extra space O(n).
    """
    n = len(arr)
    if n <= 1:
        return 0
    groups: Dict[int, List[int]] = defaultdict(list)
    for idx, val in enumerate(arr):
        groups[val].append(idx)
    dist = [-1] * n
    dist[0] = 0
    queue = deque([0])
    while queue:
        i = queue.popleft()
        if i == n - 1:
            return dist[i]
        neighbors = groups.pop(arr[i], [])
        for j in (i - 1, i + 1, *neighbors):
            if 0 <= j < n and dist[j] == -1:
                dist[j] = dist[i] + 1
                queue.append(j)
    return dist[n - 1]


def can_reach_binary(s: str, min_jump: int, max_jump: int) -> bool:
    """V4: jump from i to j in [i + min_jump, i + max_jump] when s[j] == '0'.

    Sliding window count: index j is reachable when s[j] == '0' and at least
    one reachable index lies in [j - max_jump, j - min_jump]. A running count
    of reachable indices inside that window makes each step O(1).
    Time O(n), extra space O(n).
    """
    n = len(s)
    if n == 0 or s[0] != "0":
        return False
    reach = [False] * n
    reach[0] = True
    window = 0  # Number of reachable indices in [j - max_jump, j - min_jump].
    for j in range(1, n):
        enter = j - min_jump
        if enter >= 0 and reach[enter]:
            window += 1
        leave = j - max_jump - 1
        if leave >= 0 and reach[leave]:
            window -= 1
        reach[j] = s[j] == "0" and window > 0
    return reach[-1]


class StreamingJump:
    """Follow-up: answer V0 as values arrive one at a time.

    After each push, `reachable()` says whether the newest index (the current
    last index) is reachable from index 0. O(1) time per push, O(1) space.
    """

    def __init__(self) -> None:
        self._count = 0
        self._farthest = 0
        self._broken = False

    def push(self, value: int) -> bool:
        i = self._count
        self._count += 1
        if i > self._farthest:
            self._broken = True  # Once cut off, every later index is cut off.
        if not self._broken:
            self._farthest = max(self._farthest, i + value)
        return not self._broken

    def reachable(self) -> bool:
        return self._count > 0 and not self._broken
