import random
import unittest

from solution import (
    CachedFileSystem,
    Dir,
    File,
    entity_total,
    parse_entities,
    solve_text,
    total_size,
    total_size_iterative,
    total_size_records,
    total_size_shared,
    validate_file_system,
)

ENTITY_LINES = [
    "root D 2 docs photo",
    "docs D 2 a b",
    "a F 10",
    "b F 20",
    "photo F 7",
]


def brute_entity(entities, target):
    """Reference: recursion over the entity map."""
    kind, size, children = entities[target]
    if kind == "F":
        return size
    return sum(brute_entity(entities, c) for c in children)


def random_tree(rng, n):
    """Random entity tree with n entities, root id 'e0'."""
    ids = [f"e{i}" for i in range(n)]
    kinds = {"e0": "D"}
    children = {i: [] for i in ids}
    for i in range(1, n):
        dirs = [x for x in ids[:i] if kinds[x] == "D"]
        par = rng.choice(dirs)
        children[par].append(ids[i])
        kinds[ids[i]] = rng.choice("DFF")
    entities = {}
    for i in ids:
        if kinds[i] == "F":
            entities[i] = ("F", rng.randint(0, 10**9), [])
        else:
            entities[i] = ("D", 0, children[i])
    return entities


def to_lines(entities):
    out = []
    for eid, (k, s, ch) in entities.items():
        out.append(f"{eid} F {s}" if k == "F" else f"{eid} D {len(ch)} {' '.join(ch)}".rstrip())
    return out


class TestTree(unittest.TestCase):
    def setUp(self):
        self.tree = Dir(Dir(File(10), File(20)), File(5), Dir(File(30)))

    def test_example(self):
        self.assertEqual(total_size(self.tree), 65)
        self.assertEqual(total_size_iterative(self.tree), 65)
        self.assertEqual(total_size_shared(self.tree), 65)

    def test_empty_and_single(self):
        for f in (total_size, total_size_iterative, total_size_shared):
            self.assertEqual(f(None), 0)
            self.assertEqual(f(Dir()), 0)
            self.assertEqual(f(File(42)), 42)
            self.assertEqual(f(Dir(Dir(Dir()))), 0)

    def test_large_values(self):
        t = Dir(*[File(10**9) for _ in range(10)])
        self.assertEqual(total_size_iterative(t), 10**10)

    def test_deep_chain_iterative(self):
        root = Dir()
        cur = root
        for _ in range(200_000):
            nxt = Dir()
            cur.children.append(nxt)
            cur = nxt
        cur.children.append(File(7))
        self.assertEqual(total_size_iterative(root), 7)
        self.assertEqual(total_size_shared(root), 7)

    def test_hard_link_shared_and_cycle(self):
        shared = File(100)
        a = Dir(shared)
        b = Dir(shared)
        root = Dir(a, b, File(1))
        self.assertEqual(total_size_shared(root), 101)
        a.children.append(root)  # cycle back to root
        self.assertEqual(total_size_shared(root), 101)

    def test_records(self):
        rec = {
            "class": "directory",
            "contains": [
                {"class": "directory", "contains": [
                    {"class": "file", "size": 10}, {"class": "file", "size": 20}]},
                {"class": "file", "size": 5},
                {"class": "directory", "contains": [{"class": "file", "size": 30}]},
                {"class": "directory"},
            ],
        }
        self.assertEqual(total_size_records(rec), 65)
        self.assertEqual(total_size_records(None), 0)


class TestEntities(unittest.TestCase):
    def setUp(self):
        self.ent = parse_entities(ENTITY_LINES)

    def test_examples(self):
        self.assertEqual(entity_total(self.ent, "root"), 37)
        self.assertEqual(entity_total(self.ent, "docs"), 30)
        self.assertEqual(entity_total(self.ent, "photo"), 7)
        text = "5\n" + "\n".join(ENTITY_LINES) + "\nroot\n"
        self.assertEqual(solve_text(text), 37)

    def test_single_and_empty_dir(self):
        self.assertEqual(entity_total(parse_entities(["x F 0"]), "x"), 0)
        self.assertEqual(entity_total(parse_entities(["d D 0"]), "d"), 0)

    def test_unknown_target(self):
        with self.assertRaises(KeyError):
            entity_total(self.ent, "nope")

    def test_randomized_vs_brute(self):
        rng = random.Random(11)
        for _ in range(200):
            ent = random_tree(rng, rng.randint(1, 60))
            ent2 = parse_entities(to_lines(ent))
            for eid in ent:
                self.assertEqual(entity_total(ent2, eid), brute_entity(ent, eid))


class TestValidity(unittest.TestCase):
    def test_valid(self):
        self.assertTrue(validate_file_system(ENTITY_LINES)[0])
        self.assertTrue(validate_file_system(["x F 3"])[0])

    def test_invalid_cases(self):
        cases = [
            [],
            ["a F 1", "a F 2"],                       # duplicate id
            ["r D 1 ghost"],                          # missing child
            ["r D 2 a b", "a D 1 c", "b D 1 c", "c F 1"],  # two parents
            ["r D 1 a", "a F 1", "s D 0"],            # two roots
            ["r D 1 a", "a D 1 r"],                   # cycle, no root
            ["r D 1 a", "a F 1", "x D 1 y", "y D 1 x"],  # detached cycle
            ["r D 2 a"],                              # count mismatch
            ["a Q 1"],                                # unknown kind
            ["a F -1"],                               # negative size
        ]
        for c in cases:
            self.assertFalse(validate_file_system(c)[0], c)

    def test_random_trees_valid(self):
        rng = random.Random(5)
        for _ in range(50):
            self.assertTrue(validate_file_system(to_lines(random_tree(rng, rng.randint(1, 40))))[0])


class TestCache(unittest.TestCase):
    def test_file_as_root(self):
        fs = CachedFileSystem.from_entities({"f": ("F", 42, [])}, "f")
        self.assertEqual(fs.size("f"), 42)
        with self.assertRaises(ValueError):
            fs.add_file("x", "f", 1)

    def test_build_rejects_bad_entities(self):
        with self.assertRaises(ValueError):
            CachedFileSystem.from_entities({"r": ("D", 0, ["a"]), "a": ("F", -1, [])}, "r")
        with self.assertRaises(ValueError):
            CachedFileSystem.from_entities({"r": ("D", 0, ["a", "a"]), "a": ("F", 1, [])}, "r")

    def test_deep_build(self):
        n = 3000
        entities = {f"d{i}": ("D", 0, [f"d{i + 1}", f"f{i}"]) for i in range(n)}
        entities.update({f"f{i}": ("F", 1, []) for i in range(n)})
        entities[f"d{n}"] = ("D", 0, [])
        fs = CachedFileSystem.from_entities(entities, "d0")
        self.assertEqual((fs.size("d0"), fs.size(f"d{n - 1}")), (n, 1))

    def test_example_and_updates(self):
        fs = CachedFileSystem.from_entities(parse_entities(ENTITY_LINES), "root")
        self.assertEqual(fs.size("root"), 37)
        self.assertEqual(fs.size("docs"), 30)
        fs.add_file("c", "docs", 5)
        self.assertEqual((fs.size("docs"), fs.size("root")), (35, 42))
        fs.resize_file("a", 1)
        self.assertEqual((fs.size("docs"), fs.size("root")), (26, 33))
        fs.remove("docs")
        self.assertEqual(fs.size("root"), 7)
        with self.assertRaises(KeyError):
            fs.size("a")
        with self.assertRaises(ValueError):
            fs.add_file("z", "photo", 1)

    def test_randomized_ops_vs_recompute(self):
        rng = random.Random(23)
        fs = CachedFileSystem("r")
        counter = 0
        for _ in range(1500):
            dirs = [k for k, v in fs.kind.items() if v == "D"]
            files = [k for k, v in fs.kind.items() if v == "F"]
            op = rng.random()
            if op < 0.35 or not files:
                counter += 1
                fs.add_file(f"f{counter}", rng.choice(dirs), rng.randint(0, 10**9))
            elif op < 0.55:
                counter += 1
                fs.add_dir(f"d{counter}", rng.choice(dirs))
            elif op < 0.8:
                fs.resize_file(rng.choice(files), rng.randint(0, 10**9))
            else:
                victims = [k for k in fs.kind if k != "r"]
                fs.remove(rng.choice(victims))
            # Recompute every directory from scratch and compare.
            ent = {k: (fs.kind[k], fs.total[k] if fs.kind[k] == "F" else 0,
                       list(fs.children.get(k, ()))) for k in fs.kind}
            for d in rng.sample(list(fs.kind), min(5, len(fs.kind))):
                self.assertEqual(fs.size(d), brute_entity(ent, d))



class TestAdversarial(unittest.TestCase):
    """Added by adversarial review."""

    def test_validate_rejects_non_integer_fields(self):
        from solution import validate_file_system
        ok, _ = validate_file_system(["root D 1 a", "a F ten"])
        self.assertFalse(ok)
        ok, _ = validate_file_system(["root D x a"])
        self.assertFalse(ok)

    def test_validate_child_listed_twice_and_self_loop(self):
        from solution import validate_file_system
        self.assertFalse(validate_file_system(["root D 2 a a", "a F 1"])[0])
        self.assertFalse(validate_file_system(["root D 1 d", "d D 1 d"])[0])
        # A detached two-cycle beside a valid tree.
        self.assertFalse(validate_file_system(
            ["root D 1 f", "f F 3", "x D 1 y", "y D 1 x"])[0])

    def test_wide_entity_list_large_sum(self):
        from solution import solve_text
        n = 200_000
        lines = [str(n), "root D %d %s" % (n - 1, " ".join(f"f{i}" for i in range(n - 1)))]
        lines += [f"f{i} F 1000000000" for i in range(n - 1)]
        lines.append("root")
        self.assertEqual(solve_text("\n".join(lines)), (n - 1) * 10**9)
        self.assertGreater((n - 1) * 10**9, 2**31)

    def test_cache_remove_then_readd_same_id(self):
        from solution import CachedFileSystem
        fs = CachedFileSystem("/")
        fs.add_dir("d", "/")
        fs.add_file("a", "d", 5)
        fs.add_file("b", "d", 7)
        fs.remove("d")
        self.assertEqual(fs.size("/"), 0)
        fs.add_dir("d", "/")
        fs.add_file("a", "d", 1)
        fs.resize_file("a", 0)
        self.assertEqual((fs.size("/"), fs.size("d")), (0, 0))
        with self.assertRaises(ValueError):
            fs.add_file("x", "a", 3)  # a file cannot be a parent

if __name__ == "__main__":
    unittest.main()
