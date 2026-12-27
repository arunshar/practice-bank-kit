"""g055: Nearest common manager for a set of employees (LCA of many nodes).

The tree is a binary reporting tree. Employee i has direct reports left[i] and
right[i], and -1 marks a missing report. All functions are iterative, so a
chain of 2 * 10^5 employees does not hit Python's recursion limit.
"""

from __future__ import annotations

from typing import Iterable, List, Sequence, Tuple


# ---------------------------------------------------------------------------
# Input handling
# ---------------------------------------------------------------------------

def parse_input(text: str) -> Tuple[List[int], List[int], List[int]]:
    """Parse "K, K lines of left right, M, M targets" into three lists."""
    tokens = list(map(int, text.split()))
    k = tokens[0]
    left: List[int] = []
    right: List[int] = []
    pos = 1
    for _ in range(k):
        left.append(tokens[pos])
        right.append(tokens[pos + 1])
        pos += 2
    m = tokens[pos]
    targets = tokens[pos + 1: pos + 1 + m]
    return left, right, targets


def find_root(left: Sequence[int], right: Sequence[int]) -> int:
    """Return the one employee who is nobody's direct report."""
    k = len(left)
    is_child = [False] * k
    for i in range(k):
        if left[i] != -1:
            is_child[left[i]] = True
        if right[i] != -1:
            is_child[right[i]] = True
    for i in range(k):
        if not is_child[i]:
            return i
    raise ValueError("the links do not form a rooted tree")


def build_parent(left: Sequence[int], right: Sequence[int]) -> List[int]:
    """Return parent[i] for every employee, with -1 for the root."""
    parent = [-1] * len(left)
    for i in range(len(left)):
        if left[i] != -1:
            parent[left[i]] = i
        if right[i] != -1:
            parent[right[i]] = i
    return parent


# ---------------------------------------------------------------------------
# Base problem: one query, O(K) time, O(H) extra stack
# ---------------------------------------------------------------------------

def lowest_common_manager(
    left: Sequence[int], right: Sequence[int], targets: Iterable[int]
) -> int:
    """Lowest common ancestor of all targets with one postorder pass.

    Each node learns how many distinct targets live in its subtree. Postorder
    finishes children before parents, so the first node whose count equals the
    number of distinct targets is the deepest node covering all of them.
    """
    wanted = set(targets)
    if not wanted:
        raise ValueError("targets must be non-empty")
    if len(wanted) == 1:
        only = next(iter(wanted))
        # Employees are 0..K-1, so any other ID is missing from the tree.
        if not 0 <= only < len(left):
            raise ValueError("some target is not in the tree")
        return only
    need = len(wanted)
    root = find_root(left, right)
    count = [0] * len(left)
    # Stack of (node, children_done). Space is O(H) for this explicit stack.
    stack: List[Tuple[int, bool]] = [(root, False)]
    while stack:
        node, done = stack.pop()
        if not done:
            stack.append((node, True))
            if right[node] != -1:
                stack.append((right[node], False))
            if left[node] != -1:
                stack.append((left[node], False))
            continue
        c = 1 if node in wanted else 0
        if left[node] != -1:
            c += count[left[node]]
        if right[node] != -1:
            c += count[right[node]]
        if c == need:
            return node
        count[node] = c
    raise ValueError("some target is not in the tree")


# ---------------------------------------------------------------------------
# Follow-up: many queries. Preorder + sparse table, O(1) per pair.
# ---------------------------------------------------------------------------

class LCAIndex:
    """Preprocess once in O(K log K), then answer pair LCA in O(1).

    Key facts used:
    1. In preorder, a subtree occupies a contiguous range of positions.
    2. For u != v with tin[u] < tin[v], the LCA is the parent of the
       shallowest node in preorder positions tin[u]+1 .. tin[v], unless u is
       an ancestor of v, which the same formula also covers.
    3. The LCA of a set equals the LCA of its members with the smallest and
       largest preorder positions, so a set query costs O(M).
    """

    def __init__(self, left: Sequence[int], right: Sequence[int]) -> None:
        k = len(left)
        self.k = k
        self.parent = build_parent(left, right)
        self.depth = [0] * k
        self.tin = [0] * k
        self.order: List[int] = []  # order[pos] = node at preorder position pos
        root = find_root(left, right)
        stack = [root]
        while stack:
            node = stack.pop()
            self.tin[node] = len(self.order)
            self.order.append(node)
            for child in (right[node], left[node]):  # left is visited first
                if child != -1:
                    self.depth[child] = self.depth[node] + 1
                    stack.append(child)
        # Sparse table of the shallowest node over power-of-two ranges.
        self.log = [0] * (k + 1)
        for i in range(2, k + 1):
            self.log[i] = self.log[i // 2] + 1
        depth = self.depth
        table = [self.order[:]]
        j = 1
        while (1 << j) <= k:
            prev = table[-1]
            half = 1 << (j - 1)
            row = []
            for i in range(k - (1 << j) + 1):
                a, b = prev[i], prev[i + half]
                row.append(a if depth[a] <= depth[b] else b)
            table.append(row)
            j += 1
        self.table = table

    def _shallowest(self, lo: int, hi: int) -> int:
        """Shallowest node among preorder positions lo..hi inclusive."""
        j = self.log[hi - lo + 1]
        a = self.table[j][lo]
        b = self.table[j][hi - (1 << j) + 1]
        return a if self.depth[a] <= self.depth[b] else b

    def lca(self, u: int, v: int) -> int:
        """Pair LCA in O(1)."""
        # Employees are 0..K-1. Negative IDs would wrap around in Python lists.
        if not (0 <= u < self.k and 0 <= v < self.k):
            raise ValueError("some target is not in the tree")
        if u == v:
            return u
        a, b = self.tin[u], self.tin[v]
        if a > b:
            a, b = b, a
        return self.parent[self._shallowest(a + 1, b)]

    def lca_set(self, targets: Iterable[int]) -> int:
        """Set LCA in O(M): pair LCA of the min and max preorder positions."""
        lo_node = hi_node = -1
        lo = self.k
        hi = -1
        for t in targets:
            if not 0 <= t < self.k:
                raise ValueError("some target is not in the tree")
            p = self.tin[t]
            if p < lo:
                lo, lo_node = p, t
            if p > hi:
                hi, hi_node = p, t
        if hi_node == -1:
            raise ValueError("targets must be non-empty")
        return self.lca(lo_node, hi_node)


# ---------------------------------------------------------------------------
# Variant: binary lifting (O(K log K) build, O(log K) per pair)
# ---------------------------------------------------------------------------

class BinaryLifting:
    """Classic jump-pointer LCA. Also supports k-th manager queries."""

    def __init__(self, parent: Sequence[int]) -> None:
        k = len(parent)
        self.k = k
        self.levels = max(1, k.bit_length())
        root = parent.index(-1)
        self.root = root
        self.depth = [0] * k
        # Children lists so we can compute depth with a BFS, iteratively.
        children: List[List[int]] = [[] for _ in range(k)]
        for i, p in enumerate(parent):
            if p != -1:
                children[p].append(i)
        queue = [root]
        for node in queue:
            for c in children[node]:
                self.depth[c] = self.depth[node] + 1
                queue.append(c)
        # up[j][v] = 2^j-th ancestor of v, with the root mapping to itself.
        up0 = [p if p != -1 else i for i, p in enumerate(parent)]
        self.up = [up0]
        for _ in range(1, self.levels):
            prev = self.up[-1]
            self.up.append([prev[prev[v]] for v in range(k)])

    def kth_ancestor(self, v: int, steps: int) -> int:
        """Ancestor `steps` levels above v (the root if steps is too large)."""
        if not 0 <= v < self.k:
            raise ValueError("some target is not in the tree")
        if steps < 0:
            raise ValueError("steps must be non-negative")
        # No ancestor lies above the root, so cap steps at the depth of v. The
        # depth is below K < 2^levels, so the table covers every remaining bit.
        steps = min(steps, self.depth[v])
        j = 0
        while steps and j < self.levels:
            if steps & 1:
                v = self.up[j][v]
            steps >>= 1
            j += 1
        return v

    def lca(self, u: int, v: int) -> int:
        """Pair LCA in O(log K)."""
        if not (0 <= u < self.k and 0 <= v < self.k):
            raise ValueError("some target is not in the tree")
        if self.depth[u] < self.depth[v]:
            u, v = v, u
        u = self.kth_ancestor(u, self.depth[u] - self.depth[v])
        if u == v:
            return u
        for j in range(self.levels - 1, -1, -1):
            if self.up[j][u] != self.up[j][v]:
                u, v = self.up[j][u], self.up[j][v]
        return self.up[0][u]

    def lca_set(self, targets: Iterable[int]) -> int:
        """Fold pairwise. O(M log K), and folding stops once it reaches the root."""
        it = iter(targets)
        try:
            acc = next(it)
        except StopIteration:
            raise ValueError("targets must be non-empty") from None
        if not 0 <= acc < self.k:
            raise ValueError("some target is not in the tree")
        for t in it:
            if not 0 <= t < self.k:
                raise ValueError("some target is not in the tree")
            if acc != self.root:  # the root covers every remaining target
                acc = self.lca(acc, t)
        return acc


# ---------------------------------------------------------------------------
# Variant: general org chart given by parent pointers (any number of reports)
# ---------------------------------------------------------------------------

def lowest_common_manager_from_parents(
    parent: Sequence[int], targets: Iterable[int]
) -> int:
    """One-shot set LCA when only parent links are given (N-ary tree).

    Count, for every node, how many distinct targets sit in its subtree by
    walking each target upward. Walks stop at nodes already visited, so the
    total work is O(K). The answer is the deepest node whose count is M.
    """
    wanted = list(dict.fromkeys(targets))
    if not wanted:
        raise ValueError("targets must be non-empty")
    k = len(parent)
    for t in wanted:
        if not 0 <= t < k:
            raise ValueError("some target is not in the tree")
    # Depth via memoized upward walks, iterative.
    depth = [-1] * k
    for start in range(k):
        path = []
        v = start
        while v != -1 and depth[v] == -1:
            path.append(v)
            v = parent[v]
        base = -1 if v == -1 else depth[v]
        for node in reversed(path):
            base += 1
            depth[node] = base
    # Mark the ancestor chain of the first target. Every LCA(first, t) lies on
    # this chain, so the set LCA is the shallowest meeting point.
    meet = [-2] * k  # -2 means unvisited; otherwise the chain node reached
    v = wanted[0]
    while v != -1:
        meet[v] = v
        v = parent[v]
    best = wanted[0]
    for t in wanted[1:]:
        path = []
        v = t
        while meet[v] == -2:
            path.append(v)
            v = parent[v]
        point = meet[v]
        for node in path:  # memoize so later walks stop here: O(K) total
            meet[node] = point
        if depth[point] < depth[best]:
            best = point
    return best


def solve(text: str) -> str:
    """Practice-page entry point: parse the input and print the answer."""
    left, right, targets = parse_input(text)
    return str(lowest_common_manager(left, right, targets))


if __name__ == "__main__":
    import sys

    print(solve(sys.stdin.read()))
