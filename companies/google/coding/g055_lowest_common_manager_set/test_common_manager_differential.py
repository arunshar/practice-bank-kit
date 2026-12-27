"""Tries every employee as the common manager by walking each target's manager chain, and keeps the deepest."""
from __future__ import annotations

import random
import unittest

SEED = 20261211

# The example tree from question.md, with the table of targets and answers.
EX_LEFT = [1, 3, 5, -1, 7, -1, -1, -1, -1]
EX_RIGHT = [2, 4, 6, -1, 8, -1, -1, -1, -1]
EX_TABLE = [([3, 7, 8], 1), ([7, 8], 4), ([7, 5], 0), ([4, 7, 8], 4), ([7], 7), ([7, 7, 8], 4)]


def oracle_parent(left, right):
    """For every employee, search all employees for the one who lists it as a report."""
    k = len(left)
    parent = []
    for c in range(k):
        managers = [i for i in range(k) if left[i] == c or right[i] == c]
        parent.append(managers[0] if managers else -1)
    return parent


def oracle_root(parent):
    roots = [v for v in range(len(parent)) if parent[v] == -1]
    assert len(roots) == 1, parent
    return roots[0]


def chain_up(parent, v):
    """The employee v followed by every manager above it, up to the root."""
    out = [v]
    while parent[v] != -1:
        v = parent[v]
        out.append(v)
    return out


def oracle_lca(parent, targets):
    """Try every employee, keep those whose subtree holds every target, return the deepest."""
    wanted = set(targets)
    best, best_depth = None, -1
    for v in range(len(parent)):
        if all(v in chain_up(parent, t) for t in wanted):
            depth = len(chain_up(parent, v)) - 1
            if depth > best_depth:
                best, best_depth = v, depth
    return best


def oracle_kth(parent, v, steps):
    """Step up one manager at a time, and stay at the root once it is reached."""
    for _ in range(steps):
        if parent[v] == -1:
            break
        v = parent[v]
    return v


def binary_tree(rng, k, shape):
    """A binary tree on shuffled labels 0..k-1, returned as (left, right)."""
    labels = list(range(k))
    rng.shuffle(labels)
    left = [-1] * k
    right = [-1] * k
    if shape == "complete":
        for i, lab in enumerate(labels):
            if 2 * i + 1 < k:
                left[lab] = labels[2 * i + 1]
            if 2 * i + 2 < k:
                right[lab] = labels[2 * i + 2]
        return left, right
    placed = [labels[0]]
    for lab in labels[1:]:
        if shape == "left":
            node, side = placed[-1], 0
        elif shape == "right":
            node, side = placed[-1], 1
        elif shape == "zigzag":
            node, side = placed[-1], rng.randrange(2)
        else:
            free = [(n, s) for n in placed for s in (0, 1) if (left, right)[s][n] == -1]
            node, side = rng.choice(free)
        (left, right)[side][node] = lab
        placed.append(lab)
    return left, right


def parent_tree(rng, k, shape):
    """A tree with any number of reports per employee, on shuffled labels."""
    labels = list(range(k))
    rng.shuffle(labels)
    parent = [-1] * k
    for i in range(1, k):
        if shape == "star":
            p = labels[0]
        elif shape == "chain":
            p = labels[i - 1]
        else:
            p = labels[rng.randrange(i)]
        parent[labels[i]] = p
    return parent


def to_text(left, right, targets, trailing=True):
    lines = [str(len(left))]
    lines += [f"{a} {b}" for a, b in zip(left, right)]
    lines += [str(len(targets)), " ".join(map(str, targets))]
    return "\n".join(lines) + ("\n" if trailing else "")


class CommonManagerDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def same(got, want, label, case):
            nonlocal checked
            checked += 1
            if got != want:
                self.fail(f"{label} seed {SEED} {case!r}: got {got!r}, want {want!r}")

        def raises_value_error(call, label, case):
            nonlocal checked
            checked += 1
            try:
                got = call()
            except ValueError:
                return
            self.fail(f"{label} seed {SEED} {case!r}: got {got!r}, want ValueError")

        def check_binary(left, right, target_lists, kth_steps):
            parent = oracle_parent(left, right)
            case = (left, right)
            same(solution.build_parent(left, right), parent, "build_parent", case)
            same(solution.find_root(left, right), oracle_root(parent), "find_root", case)
            idx = solution.LCAIndex(left, right)
            bl = solution.BinaryLifting(parent)
            for targets in target_lists:
                want = oracle_lca(parent, targets)
                case = (left, right, targets)
                same(solution.lowest_common_manager(left, right, targets), want, "single query", case)
                same(idx.lca_set(iter(targets)), want, "LCAIndex.lca_set", case)
                same(bl.lca_set(tuple(targets)), want, "BinaryLifting.lca_set", case)
                same(solution.lowest_common_manager_from_parents(parent, targets), want,
                     "from_parents", (parent, targets))
                text = to_text(left, right, targets, trailing=len(targets) % 2 == 0)
                same(tuple(solution.parse_input(text)), (left, right, targets), "parse_input", text)
                same(solution.solve(text), str(want), "solve", text)
            k = len(left)
            for u in range(k):
                for v in range(k):
                    want = oracle_lca(parent, [u, v])
                    same(idx.lca(u, v), want, "LCAIndex.lca", (left, right, u, v))
                    same(bl.lca(u, v), want, "BinaryLifting.lca", (parent, u, v))
            for v, steps in kth_steps:
                same(bl.kth_ancestor(v, steps), oracle_kth(parent, v, steps),
                     "kth_ancestor", (parent, v, steps))

        def check_parents(parent, target_lists, kth_steps):
            bl = solution.BinaryLifting(parent)
            for targets in target_lists:
                want = oracle_lca(parent, targets)
                case = (parent, targets)
                same(solution.lowest_common_manager_from_parents(parent, iter(targets)), want,
                     "from_parents", case)
                same(bl.lca_set(list(targets)), want, "BinaryLifting.lca_set", case)
            k = len(parent)
            for _ in range(3):
                u, v = rng.randrange(k), rng.randrange(k)
                same(bl.lca(u, v), oracle_lca(parent, [u, v]), "BinaryLifting.lca", (parent, u, v))
            for v, steps in kth_steps:
                same(bl.kth_ancestor(v, steps), oracle_kth(parent, v, steps),
                     "kth_ancestor", (parent, v, steps))

        # The oracle must reproduce the worked table in question.md.
        ex_parent = oracle_parent(EX_LEFT, EX_RIGHT)
        for targets, answer in EX_TABLE:
            self.assertEqual(oracle_lca(ex_parent, targets), answer, f"oracle {targets}")

        # Hand-picked edge samples, smallest trees first.
        all_steps = lambda k: [(v, s) for v in range(k) for s in range(2 * k + 6)]
        check_binary([-1], [-1], [[0], [0, 0]], all_steps(1))
        check_binary([1, -1], [-1, -1], [[0], [1], [0, 1], [1, 1]], all_steps(2))
        check_binary([-1, -1], [1, -1], [[1, 0], [1]], all_steps(2))
        check_binary([-1, -1, 0], [-1, -1, 1], [[0, 1], [2, 0], [0]], all_steps(3))
        check_binary([-1, 0, -1], [-1, -1, 1], [[0], [0, 2], [0, 1, 1]], all_steps(3))
        check_binary(EX_LEFT, EX_RIGHT,
                     [t for t, _ in EX_TABLE] + [[3, 8, 6], [1, 8], [0, 6], [0], [5, 5],
                                                 list(range(9)), [8, 7, 6, 5]],
                     all_steps(9))
        for shape in ("left", "right", "zigzag", "complete"):
            left, right = binary_tree(rng, 4, shape)
            subsets = [[v for v in range(4) if mask >> v & 1] for mask in range(1, 1 << 4)]
            check_binary(left, right, subsets, all_steps(4))
        check_parents([-1, 0, 0, 0, 3, 3], [[4, 5], [1, 2, 5], [3, 5], [5], [4, 4]], all_steps(6))
        for shape in ("star", "chain"):
            parent = parent_tree(rng, 6, shape)
            check_parents(parent, [[v] for v in range(6)] + [[0, 5], [1, 2, 3], list(range(6))],
                          all_steps(6))

        # An empty target list is invalid and every set query raises ValueError.
        ex_parent_list = oracle_parent(EX_LEFT, EX_RIGHT)
        for empty in ([], ()):
            raises_value_error(lambda: solution.lowest_common_manager(EX_LEFT, EX_RIGHT, empty),
                               "single query empty", empty)
            raises_value_error(lambda: solution.LCAIndex(EX_LEFT, EX_RIGHT).lca_set(iter(empty)),
                               "LCAIndex empty", empty)
            raises_value_error(lambda: solution.BinaryLifting(ex_parent_list).lca_set(empty),
                               "BinaryLifting empty", empty)
            raises_value_error(lambda: solution.lowest_common_manager_from_parents(ex_parent_list, empty),
                               "from_parents empty", empty)

        # question.md: the single-query code raises ValueError when a target is not in the tree.
        for left, right, targets in (
            (EX_LEFT, EX_RIGHT, [9, 3]),
            (EX_LEFT, EX_RIGHT, [3, 7, 12]),
            ([-1], [-1], [1, 0]),
            ([-1], [-1], [1]),
            (EX_LEFT, EX_RIGHT, [9]),
            (EX_LEFT, EX_RIGHT, [9, 9]),
        ):
            raises_value_error(lambda: solution.lowest_common_manager(left, right, targets),
                               "single query missing target", (left, right, targets))

        # The largest tree the constraints allow: a chain of 2 * 10^5 on shuffled labels.
        k = 200_000
        order = list(range(k))
        rng.shuffle(order)
        left = [-1] * k
        right = [-1] * k
        parent = [-1] * k
        for i in range(1, k):
            (left, right)[i % 2][order[i - 1]] = order[i]
            parent[order[i]] = order[i - 1]
        position = {v: i for i, v in enumerate(order)}
        targets = [order[-1], order[k // 2], order[123_456], order[-1]]
        shallowest = min(targets, key=position.get)
        case = ("chain", k, targets)
        same(solution.build_parent(left, right), parent, "build_parent max", case)
        same(solution.find_root(left, right), order[0], "find_root max", case)
        same(solution.lowest_common_manager(left, right, targets), shallowest, "single query max", case)
        same(solution.lowest_common_manager_from_parents(parent, targets), shallowest,
             "from_parents max", case)
        same(solution.lowest_common_manager(left, right, [order[-1]]), order[-1], "single query max one", case)

        # Random small trees until at least 1500 more comparisons are made.
        shapes = ("random", "random", "random", "left", "right", "zigzag", "complete")
        random_start = checked
        while checked - random_start < 1500:
            if rng.random() < 0.6:
                k = rng.randint(1, 9)
                left, right = binary_tree(rng, k, rng.choice(shapes))
                target_lists = [[rng.randrange(k) for _ in range(rng.randint(1, k))] for _ in range(3)]
                kth = [(rng.randrange(k), rng.randint(0, 2 * k + 4)) for _ in range(3)]
                check_binary(left, right, target_lists, kth)
            else:
                k = rng.randint(1, 12)
                parent = parent_tree(rng, k, rng.choice(("random", "random", "star", "chain")))
                target_lists = [[rng.randrange(k) for _ in range(rng.randint(1, k))] for _ in range(4)]
                kth = [(rng.randrange(k), rng.randint(0, 2 * k + 4)) for _ in range(3)]
                check_parents(parent, target_lists, kth)


if __name__ == "__main__":
    unittest.main()
