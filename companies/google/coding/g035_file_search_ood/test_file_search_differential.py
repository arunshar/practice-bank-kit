"""The oracle walks a separate node model recursively and evaluates every filter with a small interpreter."""
from __future__ import annotations

import itertools
import operator
import random
import unittest

SEED = 20261211

SIZE_OPS = {">": operator.gt, ">=": operator.ge, "<": operator.lt, "<=": operator.le, "==": operator.eq}
EXT_ARGS = ["txt", ".txt", "TXT", ".Py", "py", "log", "md", "gz", "", "local", "LOCAL"]
SUBSTRINGS = ["a", "B", "b", "t", "x", ".", "1", "2", ".t", "tx", "", "T", "..", "xt"]
GLOBS = ["*.txt", "*.TXT", "*.py", "*", "?*", ".*", "*.", "a*", "*1*", "*.t?t", "??", "*.*.*", "B*"]
INDEX_EXTS = [None, ["txt"], ["TXT"], ["py", "log"], [""], ["txt", "TXT"], [], ["gz", "md", "local"]]


class Node:
    """This class is the oracle's own model of a file or a directory."""

    def __init__(self, name, size=0, is_dir=False, kids=()):
        self.name = name
        self.size = size
        self.is_dir = is_dir
        self.kids = list(kids)


def oracle_ext(name):
    """Return the text after the last dot, lowercased, or '' when only dots come before that dot."""
    i = name.rfind(".")
    if i == -1 or name[:i].strip(".") == "":
        return ""
    return name[i + 1:].lower()


def norm_ext(e):
    e = e.lower()
    return e[1:] if e.startswith(".") else e


def glob_match(pattern, name):
    """Return True when the name fits a shell-style pattern, where * is any run of characters and ? is one character."""
    if not pattern:
        return not name
    head = pattern[0]
    if head == "*":
        return any(glob_match(pattern[1:], name[i:]) for i in range(len(name) + 1))
    if not name:
        return False
    if head == "?" or head == name[0]:
        return glob_match(pattern[1:], name[1:])
    return False


def oracle_matches(expr, node):
    """Evaluate an expression tuple on one node, directly from the stated rules."""
    kind = expr[0]
    if kind == "any":
        return True
    if kind == "size":
        return SIZE_OPS[expr[1]](node.size, expr[2])
    if kind == "ext":
        return oracle_ext(node.name) in {norm_ext(e) for e in expr[1]}
    if kind in ("name", "glob"):
        pattern, name = expr[1], node.name
        if not expr[2]:
            pattern, name = pattern.lower(), name.lower()
        return glob_match(pattern, name) if kind == "glob" else pattern in name
    if kind == "and":
        return all(oracle_matches(e, node) for e in expr[1])
    if kind == "or":
        return any(oracle_matches(e, node) for e in expr[1])
    if kind == "not":
        return not oracle_matches(expr[1], node)
    raise AssertionError(kind)


def oracle_walk(root, max_depth, include_dirs, pred):
    """Return every (path, node) below root in pre-order, and skip a directory that was already entered."""
    if not root.is_dir:
        return [(root.name, root)] if pred(root) else []
    out = []
    entered = {id(root)}

    def visit(node, path, depth):
        if not node.is_dir:
            if pred(node):
                out.append((path, node))
            return
        if id(node) in entered:
            return
        entered.add(id(node))
        if include_dirs and pred(node):
            out.append((path, node))
        if max_depth is None or depth < max_depth:
            for kid in node.kids:
                visit(kid, f"{path}/{kid.name}", depth + 1)

    for kid in root.kids:
        visit(kid, f"{root.name}/{kid.name}", 1)
    return out


def oracle_top_k(root, pred, k):
    ranked = sorted(((n.size, p) for p, n in oracle_walk(root, None, False, pred)),
                    key=lambda t: (-t[0], t[1]))
    return ranked[:max(k, 0)]


def oracle_index_query(root, exts, lo, hi):
    wanted = None if exts is None else {norm_ext(e) for e in exts}
    return sorted(
        p for p, n in oracle_walk(root, None, False, lambda n: True)
        if (wanted is None or oracle_ext(n.name) in wanted)
        and (lo is None or n.size >= lo) and (hi is None or n.size <= hi)
    )


def build(sol, node, memo):
    """Mirror the node model as library File objects, one object per node."""
    if id(node) in memo:
        return memo[id(node)]
    if not node.is_dir:
        memo[id(node)] = sol.make_file(node.name, node.size)
        return memo[id(node)]
    obj = sol.make_dir(node.name)
    memo[id(node)] = obj
    for kid in node.kids:
        obj.add(build(sol, kid, memo))
    return obj


def describe(node, path=()):
    """Return readable nested tuples for a failure message. A link back to an ancestor shows as ('link', name)."""
    if not node.is_dir:
        return (node.name, node.size)
    if any(node is a for a in path):
        return ("link", node.name)
    return (node.name, [describe(k, path + (node,)) for k in node.kids])


def to_direct(sol, e):
    kind = e[0]
    if kind == "any":
        return sol.AnyFile()
    if kind == "size":
        return sol.SizeFilter(e[1], e[2])
    if kind == "ext":
        return sol.ExtensionFilter(*e[1])
    if kind == "name":
        return sol.NameFilter(e[1]) if e[2] else sol.NameFilter(e[1], case_sensitive=False)
    if kind == "glob":
        return sol.NameFilter(e[1], glob=True) if e[2] else sol.NameFilter(e[1], glob=True, case_sensitive=False)
    if kind == "and":
        return sol.AndFilter(*[to_direct(sol, k) for k in e[1]])
    if kind == "or":
        return sol.OrFilter(*[to_direct(sol, k) for k in e[1]])
    return sol.NotFilter(to_direct(sol, e[1]))


def to_ops(sol, e):
    """Build the same expression with the &, | and ~ operators."""
    kind = e[0]
    if kind in ("and", "or") and e[1]:
        acc = to_ops(sol, e[1][0])
        for k in e[1][1:]:
            acc = (acc & to_ops(sol, k)) if kind == "and" else (acc | to_ops(sol, k))
        return acc
    if kind == "not":
        return ~to_ops(sol, e[1])
    return to_direct(sol, e)


def to_spec(e):
    """Return the same expression as a nested dict spec, or None when the spec cannot express it.

    The spec keys used here are the ones that question.md or test_solution.py show: all, any,
    not, name, ext (a list or one string) and size (an operator and a threshold). No visible
    file names a key for a glob pattern, so a glob leaf returns None and skips the spec form.
    """
    kind = e[0]
    if kind == "any":
        return {"all": []}
    if kind == "size":
        return {"size": [e[1], e[2]]}
    if kind == "ext":
        exts = [x[1:] if x.startswith(".") else x for x in e[1]]
        return {"ext": exts[0]} if len(exts) == 1 and e[2] else {"ext": exts}
    if kind == "name":
        return {"name": e[1]} if e[2] else None
    if kind == "glob":
        return None
    if kind in ("and", "or"):
        kids = [to_spec(k) for k in e[1]]
        if any(k is None for k in kids):
            return None
        return {"all" if kind == "and" else "any": kids}
    inner = to_spec(e[1])
    return None if inner is None else {"not": inner}


def rand_glob(rng):
    if rng.random() < 0.5:
        return rng.choice(GLOBS)
    return "".join(rng.choice("aBtx.1*?T") for _ in range(rng.randint(1, 5)))


def rand_expr(rng, depth, names_only):
    r = rng.random()
    if depth >= 3 or r < 0.45:
        kinds = ["name", "glob", "any"] if names_only else ["size", "size", "ext", "ext", "name", "glob", "any"]
        kind = rng.choice(kinds)
        if kind == "any":
            return ("any",)
        if kind == "size":
            t = rng.choice([rng.randint(-1, 13), 10**15 - 1, 10**15])
            return ("size", rng.choice(list(SIZE_OPS)), t)
        if kind == "ext":
            return ("ext", tuple(rng.choice(EXT_ARGS) for _ in range(rng.randint(1, 3))), rng.random() < 0.5)
        if kind == "name":
            return ("name", rng.choice(SUBSTRINGS), rng.random() < 0.7)
        return ("glob", rand_glob(rng), rng.random() < 0.7)
    if r < 0.6:
        return ("not", rand_expr(rng, depth + 1, names_only))
    if r < 0.82:
        return ("and", [rand_expr(rng, depth + 1, names_only) for _ in range(rng.randint(0, 3))])
    return ("or", [rand_expr(rng, depth + 1, names_only) for _ in range(rng.randint(1, 3))])


def rand_file_name(rng, i):
    base = rng.choice(["a", "B", "t", "x", "ab", "Tx"])
    ext = rng.choice(["txt", "TXT", "Txt", "py", "PY", "log", "md", "gz", "local", ""])
    shape = rng.choice([0, 1, 2, 3, 4, 5, 6, 6, 6, 6])
    if shape == 0:
        return f"{base}{i}"
    if shape == 1:
        return f".{base}{i}"
    if shape == 2:
        return f".{base}{i}.{ext}"
    if shape == 3:
        return f"{base}{i}.tar.{ext}"
    if shape == 4:
        return f"..{base}{i}"
    if shape == 5:
        return f"{base}{i}..{ext}"
    return f"{base}{i}.{ext}"


def rand_tree(rng, with_cycles):
    """Return a random tree with unique names.

    With cycles, some directories also link back to an ancestor. Each linked ancestor
    then starts with a file, so a walk with no cycle guard keeps producing output and
    the capped walk in check_search stops it.
    """
    counter = [0]
    root = Node(rng.choice(["r", "root", "Top"]), is_dir=True)
    dirs = [(root, [root])]

    def grow(d, anc, depth):
        for _ in range(rng.randint(1 if depth == 0 else 0, 5)):
            counter[0] += 1
            if depth < 4 and rng.random() < 0.3:
                sub = Node(rng.choice(["d", "src", "Docs", "x.y", ".git", "tmp"]) + str(counter[0]), is_dir=True)
                d.kids.append(sub)
                dirs.append((sub, anc + [sub]))
                grow(sub, anc + [sub], depth + 1)
            else:
                size = 10**15 if rng.random() < 0.04 else rng.randint(0, 12)
                d.kids.append(Node(rand_file_name(rng, counter[0]), size))

    grow(root, [root], 0)
    if with_cycles:
        targets = []
        for _ in range(rng.randint(1, 2)):
            d, anc = rng.choice(dirs)
            targets.append(rng.choice(anc))
            d.kids.insert(rng.randint(0, len(d.kids)), targets[-1])
        for target in targets:
            if target.kids[0].is_dir:
                counter[0] += 1
                target.kids.insert(0, Node(rand_file_name(rng, counter[0]), rng.randint(0, 12)))
    return root


def files_of(root):
    return [n for _, n in oracle_walk(root, None, False, lambda n: True)]


def example_model():
    """Return the tree from question.md, written out by hand."""
    deep = Node("deep", is_dir=True, kids=[Node("big.txt", 9000), Node(".bashrc", 10)])
    src = Node("src", is_dir=True, kids=[Node("main.py", 1200), Node("util.py", 300), Node("README", 50), deep])
    return Node("root", is_dir=True, kids=[Node("a.txt", 100), Node("b.log", 5000), Node("notes.TXT", 2500),
                                           src, Node("empty", is_dir=True)])


class FileSearchDifferential(unittest.TestCase):
    def check_search(self, sol, model, expr, kwargs, eff_depth, include_dirs, label, cyclic=False):
        """Compare search and iter_search on every way of building the filter, and return the comparison count.

        On a graph with cycles, a capped unfiltered walk runs first, so a walk with no
        cycle guard fails here and never loops forever.

        question.md does not say whether include_dirs reports the search root itself. So when
        the root directory passes the filter, a result list that starts with the root path is
        also accepted, and every other entry must still match the oracle.
        """
        memo = {}
        sroot = build(sol, model, memo)
        searcher = sol.FileSearcher()
        pred = (lambda n: True) if expr is None else (lambda n: oracle_matches(expr, n))
        want = oracle_walk(model, eff_depth, include_dirs, pred)
        want_paths = [p for p, _ in want]
        root_ok = include_dirs and model.is_dir and pred(model)
        case = (describe(model), expr, kwargs)

        def drop_root(paths, objs=None):
            """Remove a leading root entry when the contract leaves it open."""
            if root_ok and paths and paths[0] == model.name and paths[1:] == want_paths:
                if objs is None or objs[0] is memo[id(model)]:
                    return paths[1:], (None if objs is None else objs[1:])
            return paths, objs

        extra = 0
        if cyclic:
            every = [p for p, _ in oracle_walk(model, eff_depth, False, lambda n: True)]
            capped = [p for p, _ in itertools.islice(searcher.iter_search(sroot, None, **kwargs), len(every) + 1)]
            if capped != every:
                self.fail(f"{label} capped cycle walk got {capped} want {every} seed {SEED} {case!r}")
            extra = 1
        forms = [("none", None)] if expr is None else [("direct", to_direct(sol, expr)), ("operators", to_ops(sol, expr))]
        if expr is not None:
            spec = to_spec(expr)
            if spec is not None:
                forms.append(("spec", sol.build_filter(spec)))
        for name, flt in forms:
            got, _ = drop_root(searcher.search(sroot, flt, **kwargs))
            if got != want_paths:
                self.fail(f"{label} search {name} got {got} want {want_paths} seed {SEED} {case!r}")
        pairs = list(searcher.iter_search(sroot, forms[0][1], **kwargs))
        paths, objs = drop_root([p for p, _ in pairs], [obj for _, obj in pairs])
        if paths != want_paths or any(obj is not memo[id(n)] for obj, (_, n) in zip(objs, want)):
            self.fail(f"{label} iter_search got {paths} want {want_paths} seed {SEED} {case!r}")
        return len(forms) + 1 + extra

    def test_five_hundred_cases(self):
        import solution as sol

        rng = random.Random(SEED)
        checked = 0

        # These are hand edge samples. The oracle is first checked against the table in question.md.
        table = [
            (("size", ">", 2000), {}, ["root/b.log", "root/notes.TXT", "root/src/deep/big.txt"]),
            (("ext", ("txt",), True), {}, ["root/a.txt", "root/notes.TXT", "root/src/deep/big.txt"]),
            (("and", [("ext", ("txt",), True), ("size", ">", 2000)]), {}, ["root/notes.TXT", "root/src/deep/big.txt"]),
            (("or", [("ext", ("py",), True), ("size", "<", 60)]), {},
             ["root/src/main.py", "root/src/util.py", "root/src/README", "root/src/deep/.bashrc"]),
            (("and", [("not", ("ext", ("txt",), True)), ("size", ">=", 1200)]), {}, ["root/b.log", "root/src/main.py"]),
            (None, {"recursive": False}, ["root/a.txt", "root/b.log", "root/notes.TXT"]),
            (("glob", "*.py", True), {}, ["root/src/main.py", "root/src/util.py"]),
        ]
        model = example_model()
        for expr, kwargs, expected in table:
            pred = (lambda n: True) if expr is None else (lambda n, e=expr: oracle_matches(e, n))
            depth = 1 if kwargs.get("recursive") is False else None
            self.assertEqual([p for p, _ in oracle_walk(model, depth, False, pred)], expected, ("oracle", expr))
            checked += self.check_search(sol, model, expr, kwargs, depth, False, "table")
        self.assertEqual(oracle_top_k(model, lambda n: True, 2), [(9000, "root/src/deep/big.txt"), (5000, "root/b.log")])
        self.assertEqual(sol.top_k_largest(build(sol, model, {}), None, 2),
                         [(9000, "root/src/deep/big.txt"), (5000, "root/b.log")],
                         f"top_k_largest k=2 on example_tree seed {SEED}")
        everything = [p for p, _ in oracle_walk(model, None, True, lambda n: True)]
        got = sol.FileSearcher().search(sol.example_tree(), None, include_dirs=True)
        # The root entry is optional here for the reason given in check_search.
        if got not in (everything, ["root"] + everything):
            self.fail(f"example_tree include_dirs got {got} want {everything} seed {SEED}")
        checked += 2

        # This block checks the extension rules by hand and through the oracle.
        names = {"archive.tar.gz": "gz", ".bashrc": "", "README": "", "x.": "", ".env.local": "local",
                 "...": "", ".hidden.TXT": "txt", "noext": "", "a..TXT": "txt", "..a": "", "..a.B": "b"}
        for name, ext in names.items():
            self.assertEqual(oracle_ext(name), ext, name)
            self.assertEqual(sol.File(name).extension, ext, name)
            self.assertEqual(sol.make_file(name, 3).extension, ext, name)
            checked += 2

        # These cases use small roots, such as an empty directory, a single file, and directories with no files.
        searcher = sol.FileSearcher()
        empty = sol.make_dir("r")
        for kwargs in ({}, {"recursive": False}, {"max_depth": 1}, {"include_dirs": True}):
            got = searcher.search(empty, None, **kwargs)
            # With include_dirs the root entry is optional, for the reason given in check_search.
            allowed = ([], ["r"]) if kwargs.get("include_dirs") else ([],)
            if got not in allowed:
                self.fail(f"empty dir 'r' search {kwargs} got {got} want [] seed {SEED}")
            checked += 1
        self.assertEqual(sol.top_k_largest(empty, None, 3), [], f"top_k_largest empty dir 'r' k=3 seed {SEED}")
        self.assertEqual(sol.FileIndex(empty).query(), [], f"FileIndex(empty dir 'r').query() seed {SEED}")
        self.assertEqual(sol.FileIndex(empty).count(), 0, f"FileIndex(empty dir 'r').count() seed {SEED}")
        single = sol.make_file("x.md", 7)
        tag = f"single file root x.md size 7 seed {SEED}"
        self.assertEqual(searcher.search(single, sol.ExtensionFilter("MD")), ["x.md"], f"ext MD {tag}")
        self.assertEqual(searcher.search(single, sol.ExtensionFilter("txt")), [], f"ext txt {tag}")
        self.assertEqual(searcher.search(single, None, recursive=False), ["x.md"], f"recursive=False {tag}")
        self.assertEqual(sol.top_k_largest(single, None, 3), [(7, "x.md")], f"top_k_largest k=3 {tag}")
        self.assertEqual(sol.FileIndex(single).query(["md"]), ["x.md"], f"FileIndex query ['md'] {tag}")
        checked += 8
        dirs_only = Node("r", is_dir=True, kids=[Node("e1", is_dir=True), Node("e2", is_dir=True,
                                                 kids=[Node("e3", is_dir=True)])])
        for expr in (("name", "", True), ("name", "e", True), ("glob", "*2", True), ("not", ("name", "3", True))):
            for depth in (None, 1, 2):
                kwargs = {"include_dirs": True} if depth is None else {"include_dirs": True, "max_depth": depth}
                checked += self.check_search(sol, dirs_only, expr, kwargs, depth, True, "dirs only")
        checked += self.check_search(sol, dirs_only, None, {}, None, False, "dirs only no files")

        # add returns the child, and every empty AND matches every file.
        d = sol.make_dir("d")
        f = sol.make_file("f", 1)
        self.assertIs(d.add(f), f)
        for label, flt in (("AndFilter()", sol.AndFilter()), ("build_filter all []", sol.build_filter({"all": []})),
                           ("AnyFile()", sol.AnyFile())):
            self.assertEqual(searcher.search(build(sol, model, {}), flt),
                             [p for p, _ in oracle_walk(model, None, False, lambda n: True)],
                             f"{label} on example tree seed {SEED}")
            checked += 1

        # These graphs have cycles, such as a self link, a two-step loop, and a link back to the root.
        loop = Node("a", is_dir=True, kids=[Node("f.txt", 1)])
        loop.kids.append(loop)
        a = Node("a", is_dir=True, kids=[Node("f.txt", 1)])
        b = Node("b", is_dir=True, kids=[a])
        a.kids.append(b)
        top = Node("top", is_dir=True, kids=[Node("g.py", 4)])
        top.kids.append(Node("s", is_dir=True, kids=[top, Node("h.py", 2)]))
        for root in (Node("root", is_dir=True, kids=[loop]), Node("root", is_dir=True, kids=[a]), top):
            for depth in (None, 1, 2, 3):
                kwargs = {} if depth is None else {"max_depth": depth}
                checked += self.check_search(sol, root, None, kwargs, depth, False, "cycle", cyclic=True)
                checked += self.check_search(sol, root, ("ext", ("py",), True), kwargs, depth, False, "cycle",
                                             cyclic=True)

        # Ties on size break by path, and very large sizes compare exactly.
        ties = Node("r", is_dir=True, kids=[Node("c", 5), Node("a", 5), Node("b", 5), Node("d", 1),
                                           Node("a", is_dir=True, kids=[Node("z", 5)])])
        for k in range(0, 7):
            self.assertEqual(sol.top_k_largest(build(sol, ties, {}), None, k), oracle_top_k(ties, lambda n: True, k),
                             f"top_k_largest k={k} seed {SEED} {describe(ties)!r}")
            checked += 1
        big = 10**15
        huge = Node("r", is_dir=True, kids=[Node("huge.bin", big), Node("tiny.bin", 0), Node("near.bin", big - 1)])
        for expr in (("size", ">", big - 1), ("size", ">=", big - 1), ("size", "==", big), ("size", "<", big)):
            checked += self.check_search(sol, huge, expr, {}, None, False, "large")
        idx = sol.FileIndex(build(sol, huge, {}))
        self.assertEqual(idx.count(big, big), 1, f"FileIndex count({big}, {big}) seed {SEED} {describe(huge)!r}")
        self.assertEqual(idx.query(None, big - 1, None), ["r/huge.bin", "r/near.bin"],
                         f"FileIndex query(None, {big - 1}, None) seed {SEED} {describe(huge)!r}")
        checked += 2

        # A deep chain of directories is checked by hand against the path it must produce.
        chain = node = sol.make_dir("d0")
        for i in range(1, 1500):
            node = node.add(sol.make_dir(f"d{i}"))
        node.add(sol.make_file("leaf.txt", 1))
        leaf = "/".join([f"d{i}" for i in range(1500)] + ["leaf.txt"])
        tag = f"chain d0/.../d1499/leaf.txt seed {SEED}"
        self.assertEqual(searcher.search(chain, sol.ExtensionFilter("txt")), [leaf], f"ext txt {tag}")
        self.assertEqual(searcher.search(chain, None, max_depth=1500), [leaf], f"max_depth 1500 {tag}")
        self.assertEqual(searcher.search(chain, None, max_depth=1499), [], f"max_depth 1499 {tag}")
        self.assertEqual(sol.top_k_largest(chain, None, 1), [(1, leaf)], f"top_k_largest k=1 {tag}")
        self.assertEqual(sol.FileIndex(chain).count(), 1, f"FileIndex count {tag}")
        checked += 5

        # These calls must raise the errors that the contract names.
        bad = [
            ("SizeFilter('!=', 3)", lambda: sol.SizeFilter("!=", 3)),
            ("make_file('x', -1)", lambda: sol.make_file("x", -1)),
            ("file.add(child)", lambda: sol.make_file("x", 1).add(sol.make_file("y", 1))),
            ("build_filter two keys", lambda: sol.build_filter({"size": [">", 1], "ext": "x"})),
            ("build_filter {}", lambda: sol.build_filter({})),
            ("build_filter color", lambda: sol.build_filter({"color": "red"})),
            ("build_filter size !=", lambda: sol.build_filter({"size": ["!=", 1]})),
            ("build_filter any []", lambda: sol.build_filter({"any": []})),
            ("OrFilter()", lambda: sol.OrFilter()),
            ("search max_depth=0", lambda: searcher.search(build(sol, model, {}), None, max_depth=0)),
            ("search max_depth=-2", lambda: searcher.search(build(sol, model, {}), None, max_depth=-2)),
            ("iter_search max_depth=0", lambda: list(searcher.iter_search(build(sol, model, {}), None, max_depth=0))),
            ("single file search max_depth=0", lambda: searcher.search(single, None, max_depth=0)),
        ]
        for what, call in bad:
            with self.assertRaises(ValueError, msg=f"bad input {what} seed {SEED}"):
                call()
            checked += 1

        # The loop below uses random trees, random filter expressions and random walk options.
        while checked < 6000:
            with_cycles = rng.random() < 0.2
            model = rand_tree(rng, with_cycles)
            include_dirs = (not with_cycles) and rng.random() < 0.25
            kwargs = {}
            if rng.random() < 0.15:
                kwargs["recursive"] = False
                eff_depth = 1
            else:
                eff_depth = rng.choice([None, None, 1, 2, 3])
                if eff_depth is not None or rng.random() < 0.3:
                    kwargs["max_depth"] = eff_depth
                if rng.random() < 0.2:
                    kwargs["recursive"] = True
            if include_dirs or rng.random() < 0.2:
                kwargs["include_dirs"] = include_dirs
            expr = None if rng.random() < 0.08 else rand_expr(rng, 0, include_dirs)
            checked += self.check_search(sol, model, expr, kwargs, eff_depth, include_dirs, "random",
                                         cyclic=with_cycles)

            memo = {}
            sroot = build(sol, model, memo)
            files = files_of(model)
            case = (describe(model), expr)
            if [memo[id(n)].extension for n in files] != [oracle_ext(n.name) for n in files]:
                self.fail(f"extension seed {SEED} {case!r}")
            checked += 1
            if with_cycles:
                # Only the searcher documents a cycle guard, so top k and the index run on trees.
                continue
            k = rng.randint(0, 7)
            pred = (lambda n: True) if expr is None else (lambda n: oracle_matches(expr, n))
            flt = None if expr is None else to_direct(sol, expr)
            if sol.top_k_largest(sroot, flt, k) != oracle_top_k(model, pred, k):
                self.fail(f"top_k k={k} seed {SEED} {case!r}")
            idx = sol.FileIndex(sroot)
            for _ in range(2):
                exts = rng.choice(INDEX_EXTS)
                lo = rng.choice([None, rng.randint(-1, 13), 10**15])
                hi = rng.choice([None, rng.randint(-1, 13), 10**15])
                want = oracle_index_query(model, exts, lo, hi)
                if idx.query(extensions=exts, min_size=lo, max_size=hi) != want:
                    self.fail(f"index query {(exts, lo, hi)} seed {SEED} {case!r}")
                want_count = len(oracle_index_query(model, None, lo, hi))
                if idx.count(min_size=lo, max_size=hi) != want_count:
                    self.fail(f"index count {(lo, hi)} seed {SEED} {case!r}")
                checked += 2
            checked += 1


if __name__ == "__main__":
    unittest.main()
