"""Tests for g035. Run: practicebank test g035 --target solution"""

import random
import unittest

from solution import (
    AndFilter,
    AnyFile,
    ExtensionFilter,
    File,
    FileIndex,
    FileSearcher,
    NameFilter,
    NotFilter,
    OrFilter,
    SizeFilter,
    build_filter,
    example_tree,
    make_dir,
    make_file,
    top_k_largest,
)


def brute_all_files(root, depth=0, path=None, max_depth=None):
    """Recursive reference walk, independent of the iterative searcher."""
    path = path or root.name
    if not root.is_dir:
        return [(path, root)] if depth == 0 else []
    out = []
    for c in root.children:
        cp = f"{path}/{c.name}"
        if c.is_dir:
            if max_depth is None or depth + 1 < max_depth:
                out.extend(brute_all_files(c, depth + 1, cp, max_depth))
        else:
            out.append((cp, c))
    return out


def brute_ext(name):
    stem = name.lstrip(".")
    return stem.rsplit(".", 1)[1].lower() if "." in stem else ""


class TestExamples(unittest.TestCase):
    def setUp(self):
        self.root = example_tree()
        self.s = FileSearcher()

    def test_size_over_2000(self):
        self.assertEqual(
            self.s.search(self.root, SizeFilter(">", 2000)),
            ["root/b.log", "root/notes.TXT", "root/src/deep/big.txt"],
        )

    def test_txt_extension_case_insensitive(self):
        self.assertEqual(
            self.s.search(self.root, ExtensionFilter("txt")),
            ["root/a.txt", "root/notes.TXT", "root/src/deep/big.txt"],
        )

    def test_and_combination(self):
        f = ExtensionFilter(".txt") & SizeFilter(">", 2000)
        self.assertEqual(self.s.search(self.root, f), ["root/notes.TXT", "root/src/deep/big.txt"])

    def test_or_combination(self):
        f = ExtensionFilter("py") | SizeFilter("<", 60)
        self.assertEqual(
            self.s.search(self.root, f),
            ["root/src/main.py", "root/src/util.py", "root/src/README", "root/src/deep/.bashrc"],
        )

    def test_not_combination(self):
        f = ~ExtensionFilter("txt") & SizeFilter(">=", 1200)
        self.assertEqual(self.s.search(self.root, f), ["root/b.log", "root/src/main.py"])

    def test_non_recursive(self):
        self.assertEqual(
            self.s.search(self.root, None, recursive=False),
            ["root/a.txt", "root/b.log", "root/notes.TXT"],
        )

    def test_max_depth_two(self):
        got = self.s.search(self.root, None, max_depth=2)
        self.assertNotIn("root/src/deep/big.txt", got)
        self.assertIn("root/src/README", got)

    def test_spec_builder(self):
        spec = {"all": [{"ext": ["txt", "log"]}, {"not": {"name": "a"}}]}
        self.assertEqual(
            self.s.search(self.root, build_filter(spec)),
            ["root/b.log", "root/notes.TXT", "root/src/deep/big.txt"],
        )

    def test_glob(self):
        self.assertEqual(self.s.search(self.root, NameFilter("*.py", glob=True)),
                         ["root/src/main.py", "root/src/util.py"])

    def test_top_k(self):
        self.assertEqual(
            top_k_largest(self.root, None, 2),
            [(9000, "root/src/deep/big.txt"), (5000, "root/b.log")],
        )

    def test_index(self):
        idx = FileIndex(self.root)
        self.assertEqual(idx.query(["txt"], 1000, None), ["root/notes.TXT", "root/src/deep/big.txt"])
        self.assertEqual(idx.count(100, 1200), 3)
        self.assertEqual(idx.query([""]), ["root/src/README", "root/src/deep/.bashrc"])

    def test_include_dirs(self):
        got = self.s.search(self.root, NameFilter("e"), include_dirs=True)
        self.assertIn("root/src/deep", got)
        self.assertIn("root/empty", got)


class TestEdgeCases(unittest.TestCase):
    def test_empty_dir(self):
        self.assertEqual(FileSearcher().search(make_dir("r")), [])
        self.assertEqual(FileIndex(make_dir("r")).query(), [])
        self.assertEqual(top_k_largest(make_dir("r"), None, 3), [])

    def test_single_file_root(self):
        f = make_file("x.md", 7)
        self.assertEqual(FileSearcher().search(f, ExtensionFilter("md")), ["x.md"])
        self.assertEqual(FileSearcher().search(f, ExtensionFilter("txt")), [])

    def test_extension_rules(self):
        self.assertEqual(File("archive.tar.gz").extension, "gz")
        self.assertEqual(File(".bashrc").extension, "")
        self.assertEqual(File("README").extension, "")
        self.assertEqual(File("x.").extension, "")
        self.assertEqual(File(".env.local").extension, "local")

    def test_cycle_guard(self):
        a = make_dir("a", make_file("f.txt", 1))
        b = make_dir("b", a)
        a.add(b)  # cycle a -> b -> a
        root = make_dir("root", a)
        self.assertEqual(FileSearcher().search(root), ["root/a/f.txt"])

    def test_ties_in_top_k(self):
        root = make_dir("r", make_file("c", 5), make_file("a", 5), make_file("b", 5))
        self.assertEqual(top_k_largest(root, None, 2), [(5, "r/a"), (5, "r/b")])
        self.assertEqual(top_k_largest(root, None, 0), [])

    def test_large_values(self):
        big = 10**15
        root = make_dir("r", make_file("huge.bin", big), make_file("tiny.bin", 0))
        self.assertEqual(FileSearcher().search(root, SizeFilter(">", big - 1)), ["r/huge.bin"])
        self.assertEqual(FileIndex(root).count(big, big), 1)

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            SizeFilter("!=", 3)
        with self.assertRaises(ValueError):
            make_file("x", -1)
        with self.assertRaises(ValueError):
            make_file("x", 1).add(make_file("y", 1))
        with self.assertRaises(ValueError):
            build_filter({"size": [">", 1], "ext": "x"})
        with self.assertRaises(ValueError):
            build_filter({"color": "red"})

    def test_empty_all_matches_everything(self):
        root = example_tree()
        self.assertEqual(FileSearcher().search(root, build_filter({"all": []})),
                         FileSearcher().search(root, AnyFile()))

    def test_deep_chain_no_recursion_limit(self):
        root = node = make_dir("d0")
        for i in range(1, 5000):
            node = node.add(make_dir(f"d{i}"))
        node.add(make_file("leaf.txt", 1))
        self.assertEqual(len(FileSearcher().search(root, ExtensionFilter("txt"))), 1)


class TestRandomized(unittest.TestCase):
    EXTS = ["txt", "TXT", "py", "log", "", "md"]

    def rand_tree(self, rng, depth=0, counter=[0]):
        node = make_dir(f"d{counter[0]}")
        counter[0] += 1
        for _ in range(rng.randint(0, 5)):
            if depth < 4 and rng.random() < 0.3:
                node.add(self.rand_tree(rng, depth + 1))
            else:
                counter[0] += 1
                ext = rng.choice(self.EXTS)
                name = f"f{counter[0]}" + (f".{ext}" if ext else "")
                node.add(make_file(name, rng.randint(0, 100)))
        return node

    def rand_filter(self, rng, depth=0):
        """Return (Filter, brute predicate) pairs built in parallel."""
        r = rng.random()
        if depth >= 3 or r < 0.4:
            kind = rng.choice(["size", "ext", "name"])
            if kind == "size":
                op, t = rng.choice([">", ">=", "<", "<=", "=="]), rng.randint(0, 100)
                fn = {">": lambda s: s > t, ">=": lambda s: s >= t, "<": lambda s: s < t,
                      "<=": lambda s: s <= t, "==": lambda s: s == t}[op]
                return SizeFilter(op, t), lambda f, fn=fn: fn(f.size)
            if kind == "ext":
                e = rng.choice(["txt", "py", "log", "md"])
                return ExtensionFilter(e), lambda f, e=e: brute_ext(f.name) == e
            sub = str(rng.randint(0, 9))
            return NameFilter(sub), lambda f, sub=sub: sub in f.name
        a, pa = self.rand_filter(rng, depth + 1)
        if r < 0.55:
            return NotFilter(a), lambda f: not pa(f)
        b, pb = self.rand_filter(rng, depth + 1)
        if r < 0.8:
            return AndFilter(a, b), lambda f: pa(f) and pb(f)
        return OrFilter(a, b), lambda f: pa(f) or pb(f)

    def test_random_against_brute(self):
        rng = random.Random(35)
        s = FileSearcher()
        for _ in range(300):
            root = self.rand_tree(rng)
            flt, pred = self.rand_filter(rng)
            md = rng.choice([None, 1, 2, 3])
            expect = [p for p, f in brute_all_files(root, max_depth=md) if pred(f)]
            self.assertEqual(s.search(root, flt, max_depth=md), expect)

            k = rng.randint(0, 6)
            ranked = sorted(((f.size, p) for p, f in brute_all_files(root) if pred(f)),
                            key=lambda t: (-t[0], t[1]))
            self.assertEqual(top_k_largest(root, flt, k), ranked[:k])

            idx = FileIndex(root)
            lo = rng.choice([None, rng.randint(0, 100)])
            hi = rng.choice([None, rng.randint(0, 100)])
            exts = rng.choice([None, ["txt"], ["py", "log"], [""]])
            want = sorted(
                p for p, f in brute_all_files(root)
                if (exts is None or brute_ext(f.name) in exts)
                and (lo is None or f.size >= lo) and (hi is None or f.size <= hi)
            )
            self.assertEqual(idx.query(exts, lo, hi), want)
            self.assertEqual(idx.count(lo, hi), len(idx.query(None, lo, hi)))


class TestAdversarial(unittest.TestCase):
    def test_depth_below_one_rejected(self):
        with self.assertRaises(ValueError):
            FileSearcher().search(example_tree(), max_depth=0)

    def test_dotfile_edge_extensions(self):
        names = {"...": "", "file.": "", ".hidden.TXT": "txt", "x.tar.gz": "gz", "noext": ""}
        for name, ext in names.items():
            with self.subTest(name=name):
                self.assertEqual(make_file(name, 1).extension, ext)

    def test_top_k_ties_break_by_path(self):
        root = make_dir("r", make_file("c", 5), make_file("a", 5), make_file("b", 5), make_file("d", 1))
        self.assertEqual(top_k_largest(root, None, 2), [(5, "r/a"), (5, "r/b")])
        self.assertEqual(top_k_largest(root, None, 10)[-1], (1, "r/d"))

    def test_very_deep_chain_no_recursion_error(self):
        root = make_dir("d0")
        cur = root
        for i in range(1, 5000):
            cur = cur.add(make_dir(f"d{i}"))
        cur.add(make_file("leaf.txt", 1))
        out = FileSearcher().search(root, ExtensionFilter("txt"))
        self.assertEqual(len(out), 1)
        self.assertTrue(out[0].endswith("/d4999/leaf.txt"))


if __name__ == "__main__":
    unittest.main()
