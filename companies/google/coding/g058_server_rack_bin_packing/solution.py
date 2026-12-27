"""g058: Pack servers into the fewest racks under bandwidth and power limits.

Every function treats a server as a tuple of resource demands and a rack as a
tuple of capacities. The base problem has two resources (bandwidth, power), and
the general functions accept any number of resources.

Public API:
    min_racks(bw, power, B, P)            -> int        base problem, -1 if impossible
    pack_servers(bw, power, B, P)         -> list[list[int]] | None   one optimal assignment
    min_racks_multi(demands, caps)        -> int        d resources, exact frontier DP
    pack_multi(demands, caps)             -> list[list[int]] | None
    min_racks_backtracking(demands, caps) -> int        exact iterative deepening search
    min_racks_1d(sizes, cap)              -> int        single resource, O(2^n * n) DP
    first_fit_decreasing(demands, caps)   -> list[list[int]] | None   fast heuristic for large n
    lower_bound(demands, caps)            -> int        volume lower bound on the answer
"""

from __future__ import annotations

from typing import List, Optional, Sequence, Tuple

Vec = Tuple[int, ...]


def _validate(demands: Sequence[Sequence[int]], caps: Sequence[int]) -> Optional[List[Vec]]:
    """Return demands as tuples, or None when some server cannot fit an empty rack."""
    items = [tuple(d) for d in demands]
    for d in items:
        if len(d) != len(caps):
            raise ValueError("every server needs one demand per resource")
        if any(x > c for x, c in zip(d, caps)):
            return None
    return items


def _fits(load: Vec, item: Vec, caps: Sequence[int]) -> bool:
    return all(a + b <= c for a, b, c in zip(load, item, caps))


def _add(load: Vec, item: Vec) -> Vec:
    return tuple(a + b for a, b in zip(load, item))


def _dominates(a: Vec, b: Vec) -> bool:
    """True when load a is no larger than load b in every resource."""
    return all(x <= y for x, y in zip(a, b))


# ---------------------------------------------------------------------------
# Exact solver: bitmask DP with a Pareto frontier of open-rack loads.
# ---------------------------------------------------------------------------
#
# State: the set (mask) of servers already placed. Servers are placed rack by
# rack, so all racks are closed except the last, "open" rack. For each mask we
# keep the minimum rack count, and for that count every load vector of the open
# rack that no other load beats in all resources (the Pareto frontier).
#
# Why only the minimum count matters: a state with r racks can always open a
# fresh rack, which reaches any state that r + 1 racks could reach. Why only
# the frontier matters: a smaller open load accepts every server a larger one
# accepts. Each frontier entry stores a parent pointer for reconstruction.

_Entry = Tuple[Vec, int, int, bool]  # (open load, parent mask, parent entry index, opened new rack)


def _frontier_dp(items: List[Vec], caps: Sequence[int]):
    n = len(items)
    size = 1 << n
    inf = n + 1
    racks = [inf] * size
    front: List[Optional[List[_Entry]]] = [None] * size

    def offer(nm: int, r: int, load: Vec, parent: int, idx: int, new_rack: bool) -> None:
        if r > racks[nm]:
            return
        if r < racks[nm]:
            racks[nm] = r
            front[nm] = [(load, parent, idx, new_rack)]
            return
        cur = front[nm]
        assert cur is not None
        for e in cur:
            if _dominates(e[0], load):
                return
        kept = [e for e in cur if not _dominates(load, e[0])]
        kept.append((load, parent, idx, new_rack))
        front[nm] = kept

    for j in range(n):
        offer(1 << j, 1, items[j], 0, -1, True)

    for mask in range(1, size):
        entries = front[mask]
        if entries is None:
            continue
        r = racks[mask]
        for j in range(n):
            bit = 1 << j
            if mask & bit:
                continue
            nm = mask | bit
            item = items[j]
            # Option 1: put server j in the open rack (one try per frontier entry).
            for idx, (load, _, _, _) in enumerate(entries):
                if _fits(load, item, caps):
                    offer(nm, r, _add(load, item), mask, idx, False)
            # Option 2: close the open rack and start a new one with server j.
            offer(nm, r + 1, item, mask, 0, True)
    return racks, front


def min_racks_multi(demands: Sequence[Sequence[int]], caps: Sequence[int]) -> int:
    """Fewest racks for servers with any number of resources, or -1 if impossible."""
    items = _validate(demands, caps)
    if items is None:
        return -1
    if not items:
        return 0
    racks, _ = _frontier_dp(items, caps)
    return racks[(1 << len(items)) - 1]


def pack_multi(demands: Sequence[Sequence[int]], caps: Sequence[int]) -> Optional[List[List[int]]]:
    """One optimal assignment as a list of racks (lists of server indices), or None."""
    items = _validate(demands, caps)
    if items is None:
        return None
    n = len(items)
    if n == 0:
        return []
    _, front = _frontier_dp(items, caps)
    mask = (1 << n) - 1
    entries = front[mask]
    assert entries is not None
    idx = 0
    result: List[List[int]] = []
    current: List[int] = []
    while mask:
        entries = front[mask]
        assert entries is not None
        _, parent, pidx, new_rack = entries[idx]
        server = (mask ^ parent).bit_length() - 1
        current.append(server)
        if new_rack:
            result.append(sorted(current))
            current = []
        mask, idx = parent, max(pidx, 0)
    result.reverse()
    return result


def min_racks(bw: Sequence[int], power: Sequence[int], B: int, P: int) -> int:
    """Base problem: fewest racks under bandwidth cap B and power cap P, or -1."""
    if len(bw) != len(power):
        raise ValueError("bw and power must have the same length")
    return min_racks_multi(list(zip(bw, power)), (B, P))


def pack_servers(bw: Sequence[int], power: Sequence[int], B: int, P: int) -> Optional[List[List[int]]]:
    """Base problem with reconstruction: one optimal grouping of server indices."""
    if len(bw) != len(power):
        raise ValueError("bw and power must have the same length")
    return pack_multi(list(zip(bw, power)), (B, P))


# ---------------------------------------------------------------------------
# Exact solver 2: iterative deepening backtracking (the backtracking view).
# ---------------------------------------------------------------------------

def lower_bound(demands: Sequence[Sequence[int]], caps: Sequence[int]) -> int:
    """Volume bound: max over resources of ceil(total demand / capacity)."""
    if not demands:
        return 0
    return max(-(-sum(d[k] for d in demands) // caps[k]) for k in range(len(caps)))


def min_racks_backtracking(demands: Sequence[Sequence[int]], caps: Sequence[int]) -> int:
    """Try k = lower bound, lower bound + 1, ... and search for a packing into k racks."""
    items = _validate(demands, caps)
    if items is None:
        return -1
    if not items:
        return 0
    # Place the hardest servers first so dead ends show up early.
    order = sorted(items, key=lambda d: max(x / c for x, c in zip(d, caps)), reverse=True)
    n = len(order)

    def can_pack(k: int) -> bool:
        loads: List[List[int]] = [[0] * len(caps) for _ in range(k)]

        def place(i: int) -> bool:
            if i == n:
                return True
            item = order[i]
            seen = set()
            for r in range(k):
                key = tuple(loads[r])
                if key in seen:  # racks with equal loads are interchangeable
                    continue
                seen.add(key)
                if _fits(key, item, caps):
                    for t in range(len(caps)):
                        loads[r][t] += item[t]
                    if place(i + 1):
                        return True
                    for t in range(len(caps)):
                        loads[r][t] -= item[t]
            return False

        return place(0)

    k = max(1, lower_bound(order, caps))
    while not can_pack(k):
        k += 1
    return k


# ---------------------------------------------------------------------------
# Variant: a single resource. The (racks, load) trick is exact in one dimension.
# ---------------------------------------------------------------------------

def min_racks_1d(sizes: Sequence[int], cap: int) -> int:
    """Classic bin packing for n <= 20 in O(2^n * n): dp[mask] = min (racks, open load)."""
    if any(s > cap for s in sizes):
        return -1
    n = len(sizes)
    if n == 0:
        return 0
    size = 1 << n
    inf = (n + 1, 0)
    dp: List[Tuple[int, int]] = [inf] * size
    dp[0] = (1, 0)  # one empty open rack
    for mask in range(size):
        r, load = dp[mask]
        if r > n:
            continue
        for j in range(n):
            bit = 1 << j
            if mask & bit:
                continue
            s = sizes[j]
            cand = (r, load + s) if load + s <= cap else (r + 1, s)
            if cand < dp[mask | bit]:
                dp[mask | bit] = cand
    return dp[size - 1][0]


# ---------------------------------------------------------------------------
# Variant: large n. First Fit Decreasing gives a fast valid packing (not exact).
# ---------------------------------------------------------------------------

def first_fit_decreasing(demands: Sequence[Sequence[int]], caps: Sequence[int]) -> Optional[List[List[int]]]:
    """Sort by largest normalized demand, then put each server in the first rack it fits."""
    items = _validate(demands, caps)
    if items is None:
        return None
    order = sorted(range(len(items)),
                   key=lambda i: max(x / c for x, c in zip(items[i], caps)), reverse=True)
    loads: List[Vec] = []
    groups: List[List[int]] = []
    for i in order:
        for r, load in enumerate(loads):
            if _fits(load, items[i], caps):
                loads[r] = _add(load, items[i])
                groups[r].append(i)
                break
        else:
            loads.append(items[i])
            groups.append([i])
    return [sorted(g) for g in groups]
