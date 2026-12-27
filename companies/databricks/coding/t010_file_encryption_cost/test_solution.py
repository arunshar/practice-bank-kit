import random
import unittest
from fractions import Fraction

from solution import (
    DirectoryNode,
    FileNode,
    count_encrypted_in_directory,
    count_files,
    min_encryption_plan,
    min_encryption_time,
    min_encryption_time_from_paths,
    min_encryption_time_skipping_encrypted,
)

E, U = "E", "U"  # an encrypted and an unencrypted file


def tree(spec):
    """Build nodes from nested lists: "E" and "U" are files, and a list is a directory."""
    if isinstance(spec, list):
        return DirectoryNode([tree(child) for child in spec])
    return FileNode(spec == E)


def files_below(node):
    """Every file at or below node. Recursive, so use it only on shallow trees."""
    if isinstance(node, FileNode):
        return [node]
    return [f for child in node.children for f in files_below(child)]


def all_nodes(node):
    found = [node]
    if isinstance(node, DirectoryNode):
        for child in node.children:
            found += all_nodes(child)
    return found


def call_cost(node, t_req, t_file):
    return t_req + len(files_below(node)) * t_file


def brute_force(root, t_req, t_file):
    """Try every subset of calls. Return the smallest (cost, number of calls) that covers all."""
    files = files_below(root)
    bit = {id(f): 1 << i for i, f in enumerate(files)}
    need = sum(bit[id(f)] for f in files if not f.is_encrypted)
    states = [(0, 0, 0)]  # (cost, calls, covered files)
    for node in all_nodes(root):
        mask = sum(bit[id(f)] for f in files_below(node))
        cost = call_cost(node, t_req, t_file)
        states += [(c + cost, k + 1, m | mask) for c, k, m in states]
    return min((c, k) for c, k, m in states if m & need == need)


def random_spec(rng, budget, depth=0):
    """A random directory spec that uses at most budget nodes below it."""
    children = []
    while budget > 0 and rng.random() < 0.95:
        if depth < 4 and rng.random() < 0.4:
            inner = rng.randint(0, budget - 1)
            children.append(random_spec(rng, inner, depth + 1))
            budget -= inner + 1
        else:
            children.append(rng.choice([E, U]))
            budget -= 1
    return children


MIXED = [[U] * 5, [E] * 10 + [U]]


class CountTests(unittest.TestCase):
    def test_source_example(self):
        self.assertEqual(count_files(tree([E, U, [U, E]])), (2, 2))

    def test_order_of_the_pair(self):
        self.assertEqual(count_files(tree([E, E, E, [U]])), (3, 1))

    def test_empty_directories(self):
        self.assertEqual(count_files(tree([])), (0, 0))
        self.assertEqual(count_files(tree([[], [[]]])), (0, 0))

    def test_root_may_be_a_file(self):
        self.assertEqual(count_files(FileNode(True)), (1, 0))
        self.assertEqual(count_files(FileNode(False)), (0, 1))

    def test_bad_nodes(self):
        with self.assertRaises(TypeError):
            count_files(DirectoryNode([None]))
        shared = FileNode(False)
        with self.assertRaises(ValueError):
            count_files(DirectoryNode([shared, shared]))
        loop = DirectoryNode([])
        loop.children.append(loop)
        with self.assertRaises(ValueError):
            count_files(loop)


class MinTimeTests(unittest.TestCase):
    def test_source_example_batch(self):
        self.assertEqual(min_encryption_time(tree([U, U, U]), 10, 1), 13)

    def test_source_example_single_file(self):
        self.assertEqual(min_encryption_time(tree([E, E, U]), 10, 1), 11)

    def test_source_example_mixed(self):
        self.assertEqual(min_encryption_time(tree(MIXED), 5, 1), 16)

    def test_nothing_to_encrypt_is_free(self):
        for spec in ([], [[], []], [E], [E, [E, E]]):
            self.assertEqual(min_encryption_time(tree(spec), 10, 1), 0)

    def test_encrypted_subdirectory_is_not_charged(self):
        # An encrypted sibling directory must add 0, not a request charge.
        self.assertEqual(min_encryption_time(tree([[E] * 20, [U]]), 3, 1), 4)

    def test_zero_request_charge(self):
        self.assertEqual(min_encryption_time(tree([E, U, [U, E, U]]), 0, 7), 21)

    def test_zero_file_charge(self):
        self.assertEqual(min_encryption_time(tree([E, U, [U, E, U]]), 7, 0), 7)

    def test_lone_file(self):
        self.assertEqual(min_encryption_time(tree([U]), 10, 1), 11)
        self.assertEqual(min_encryption_time(tree([[[U]]]), 10, 1), 11)

    def test_root_may_be_a_file(self):
        self.assertEqual(min_encryption_time(FileNode(False), 10, 1), 11)
        self.assertEqual(min_encryption_time(FileNode(True), 10, 1), 0)

    def test_flat_crossover(self):
        # Two unencrypted files: file calls cost 12, and the directory costs 5 + total.
        self.assertEqual(min_encryption_time(tree([U, U] + [E] * 4), 5, 1), 11)
        self.assertEqual(min_encryption_time(tree([U, U] + [E] * 5), 5, 1), 12)
        self.assertEqual(min_encryption_time(tree([U, U] + [E] * 6), 5, 1), 12)

    def test_batch_above_beats_two_batches_below(self):
        self.assertEqual(min_encryption_time(tree([[U, U], [U, U]]), 10, 1), 14)

    def test_bad_costs(self):
        root = tree([E])
        for pair in ((-1, 1), (1, -1), (float("nan"), 1), (1, float("inf"))):
            with self.assertRaises(ValueError):
                min_encryption_time(root, *pair)

    def test_flags_are_not_changed(self):
        root = tree([E, U, [U, E]])
        min_encryption_time(root, 1, 1)
        self.assertEqual(count_files(root), (2, 2))

    def test_very_deep_tree(self):
        node = DirectoryNode([FileNode(False), FileNode(True)])
        for _ in range(20_000):
            node = DirectoryNode([node])
        self.assertEqual(count_files(node), (1, 1))
        self.assertEqual(min_encryption_time(node, 10, 1), 11)

    def test_random_against_brute_force(self):
        rng = random.Random(10)
        for _ in range(500):
            root = tree(random_spec(rng, 9))
            t_req, t_file = rng.randint(0, 6), rng.randint(0, 3)
            expected = brute_force(root, t_req, t_file)[0]
            self.assertEqual(min_encryption_time(root, t_req, t_file), expected)


class PlanTests(unittest.TestCase):
    def same_nodes(self, actual, expected):
        self.assertEqual([id(n) for n in actual], [id(n) for n in expected])

    def test_mixed_plan(self):
        root = tree(MIXED)
        busy, clean = root.children
        total, plan = min_encryption_plan(root, 5, 1)
        self.assertEqual(total, 16)
        self.same_nodes(plan, [busy, clean.children[-1]])

    def test_empty_plan(self):
        self.assertEqual(min_encryption_plan(tree([E, []]), 5, 1), (0, []))

    def test_tie_goes_to_the_directory(self):
        root = tree([U, U] + [E] * 5)  # both choices cost 12
        total, plan = min_encryption_plan(root, 5, 1)
        self.assertEqual(total, 12)
        self.same_nodes(plan, [root])

    def test_tie_goes_to_the_highest_directory(self):
        root = tree([[[U]]])
        self.same_nodes(min_encryption_plan(root, 5, 1)[1], [root])

    def test_calls_run_left_to_right(self):
        root = tree([U, [E] * 9 + [U], U, [E] * 9])
        expected = [root.children[0], root.children[1].children[-1], root.children[2]]
        self.same_nodes(min_encryption_plan(root, 1, 1)[1], expected)

    def test_random_plans_are_valid_and_use_the_fewest_calls(self):
        rng = random.Random(11)
        for _ in range(300):
            root = tree(random_spec(rng, 9))
            t_req, t_file = rng.randint(0, 6), rng.randint(0, 3)
            total, plan = min_encryption_plan(root, t_req, t_file)
            self.assertEqual((total, len(plan)), brute_force(root, t_req, t_file))
            self.assertEqual(total, sum(call_cost(n, t_req, t_file) for n in plan))
            covered = [id(f) for n in plan for f in files_below(n)]
            self.assertEqual(len(covered), len(set(covered)))
            needed = {id(f) for f in files_below(root) if not f.is_encrypted}
            self.assertTrue(needed <= set(covered))


class PathTests(unittest.TestCase):
    FILES = [("/a/x", True), ("/a/b/y", True), ("/a/b/z", False), ("/ab/w", True), ("/top", True)]

    def test_count(self):
        for directory, expected in (("/", 4), ("/a", 2), ("/a/", 2), ("/a/b", 1), ("/ab", 1)):
            self.assertEqual(count_encrypted_in_directory(self.FILES, directory), expected)

    def test_count_with_no_match(self):
        self.assertEqual(count_encrypted_in_directory(self.FILES, "/missing"), 0)
        self.assertEqual(count_encrypted_in_directory(self.FILES, "/a/x"), 0)  # this is a file
        self.assertEqual(count_encrypted_in_directory([], "/"), 0)

    def test_min_time_mixed_example(self):
        files = [(f"/busy_dir/{name}.txt", False) for name in "pqrst"]
        files += [(f"/clean_dir/e{i}.txt", True) for i in range(1, 11)]
        files.append(("/clean_dir/x.txt", False))
        self.assertEqual(min_encryption_time_from_paths(files, 5, 1), 16)
        random.Random(3).shuffle(files)
        self.assertEqual(min_encryption_time_from_paths(files, 5, 1), 16)

    def test_min_time_small_cases(self):
        self.assertEqual(min_encryption_time_from_paths([], 5, 1), 0)
        self.assertEqual(min_encryption_time_from_paths([("/a", False), ("/b", False)], 5, 1), 7)

    def test_same_name_under_two_parents(self):
        files = [("/p/s/f", False), ("/p/s/g", False)]
        files += [("/q/s/f", False), ("/q/s/g", False)] + [(f"/e{i}", True) for i in range(20)]
        self.assertEqual(min_encryption_time_from_paths(files, 5, 1), 14)

    def test_bad_paths(self):
        bad = [
            [("a/b", True)], [("", True)], [("/", True)], [("/a/", True)], [("/a//b", True)],
            [("/a/../b", True)], [("/./b", True)],
            [("/a", True), ("/a", True)],
            [("/a", True), ("/a/b", True)],
            [("/a/b", True), ("/a", True)],
        ]
        for files in bad:
            with self.assertRaises(ValueError, msg=str(files)):
                min_encryption_time_from_paths(files, 1, 1)
        for directory in ("", "a", "//", "/a//", "/a/.."):
            with self.assertRaises(ValueError, msg=directory):
                count_encrypted_in_directory(self.FILES, directory)
        with self.assertRaises(ValueError):
            count_encrypted_in_directory([("a/b", True)], "/")

    def test_random_paths_match_the_node_form(self):
        rng = random.Random(12)

        def to_paths(spec, prefix):
            for i, child in enumerate(spec):
                if isinstance(child, list):
                    yield from to_paths(child, f"{prefix}/n{i}")
                else:
                    yield (f"{prefix}/n{i}", child == E)

        for _ in range(200):
            spec = random_spec(rng, 25)
            t_req, t_file = rng.randint(0, 9), rng.randint(0, 3)
            files = list(to_paths(spec, ""))
            rng.shuffle(files)
            self.assertEqual(min_encryption_time_from_paths(files, t_req, t_file),
                             min_encryption_time(tree(spec), t_req, t_file))
            self.assertEqual(count_encrypted_in_directory(files, "/"), count_files(tree(spec))[0])


class SkippingEncryptedTests(unittest.TestCase):
    def test_values(self):
        self.assertEqual(min_encryption_time_skipping_encrypted(tree(MIXED), 5, 1), 11)
        self.assertEqual(min_encryption_time_skipping_encrypted(tree([E, E, U]), 10, 1), 11)

    def test_nothing_to_encrypt_is_free(self):
        self.assertEqual(min_encryption_time_skipping_encrypted(tree([E, []]), 5, 1), 0)

    def test_bad_costs(self):
        with self.assertRaises(ValueError):
            min_encryption_time_skipping_encrypted(tree([E]), -1, 1)


class AdversarialTests(unittest.TestCase):
    def test_huge_integer_costs(self):
        # These integers are too large for a float.
        big = 10**400
        self.assertEqual(min_encryption_time(tree([U, U]), big, 1), big + 2)
        self.assertEqual(min_encryption_time(tree([U, U] + [E] * 3), 1, big), 2 + 2 * big)

    def test_exact_fractions_keep_the_tie_rule(self):
        root = tree([U] * 10)
        total, plan = min_encryption_plan(root, 0, Fraction(1, 10))
        self.assertEqual(total, 1)
        self.assertEqual([id(n) for n in plan], [id(root)])

    def test_batch_in_the_middle_of_three_levels(self):
        # The middle directory costs 4 + 3 = 7. The root call costs 4 + 13 = 17, and
        # calls on single files cost 15.
        root = tree([[[U, U], U], [E] * 10])
        total, plan = min_encryption_plan(root, 4, 1)
        self.assertEqual(total, 7)
        self.assertEqual([id(n) for n in plan], [id(root.children[0])])

    def test_non_ascii_names(self):
        files = [("/\u00e9/x", True), ("/e/x", True), ("/\u0661/y", False)]
        self.assertEqual(count_encrypted_in_directory(files, "/\u00e9"), 1)
        self.assertEqual(min_encryption_time_from_paths(files, 5, 1), 6)

    def test_very_deep_path(self):
        files = [("/d" * 20_000 + "/f", False)]
        self.assertEqual(min_encryption_time_from_paths(files, 5, 1), 6)


if __name__ == "__main__":
    unittest.main()
