import inspect
import os
import random
import re
import subprocess
import sys
import unittest

from solution import DocumentStore, ShardedDocumentStore, split_words

FILES = {
    "f1.txt": "a b",
    "f2.txt": "a",
    "f3.txt": "c d",
    "f4.txt": "b",
    "f5.txt": "",
}


def build(files, allow_grouping=False):
    store = DocumentStore(files.__getitem__, allow_grouping)
    for name in files:
        store.insert_doc(name)
    return store


def brute_words(text):
    return {w.casefold() for w in re.findall(r"\w+", text)}


def random_tree(rng, depth, grouping):
    """Return (predicate text, function from a word set to bool, level)."""
    if depth == 0 or rng.random() < 0.25:
        term = rng.choice("abcdef")
        shown = rng.choice([term, term.upper()])
        return shown, (lambda words: term in words), 4
    kind = rng.choice(["and", "or", "not"] if grouping else ["and", "or"])
    if kind == "not":
        text, func, level = random_tree(rng, depth - 1, grouping)
        if level < 3:
            text = "(" + text + ")"
        return "!" + text, (lambda words: not func(words)), 3
    level = 2 if kind == "and" else 1
    parts = [random_tree(rng, depth - 1, grouping) for _ in range(rng.randint(2, 3))]
    texts, funcs = [], []
    for text, func, part_level in parts:
        if part_level < level:
            if not grouping:  # An OR below an AND needs parentheses.
                term = rng.choice("abcdef")
                text, func = term, (lambda words, t=term: t in words)
            else:
                text = "(" + text + ")"
        elif grouping and rng.random() < 0.1:
            text = "(" + text + ")"
        texts.append(text)
        funcs.append(func)
    gap = rng.choice(["", " ", "  "])
    joined = (gap + ("&&" if kind == "and" else "||") + gap).join(texts)
    combine = all if kind == "and" else any
    return joined, (lambda words: combine(f(words) for f in funcs)), level


class SplitWordsTest(unittest.TestCase):
    def test_rules(self):
        self.assertEqual(split_words(""), [])
        self.assertEqual(split_words(" ,.! "), [])
        self.assertEqual(split_words("Red, red"), ["red", "red"])
        self.assertEqual(split_words("don't re-use x_1"),
                         ["don", "t", "re", "use", "x_1"])
        self.assertEqual(split_words("Stra\u00dfe \u00c9T\u00c9"),
                         ["strasse", "\u00e9t\u00e9"])


class DocumentStoreTest(unittest.TestCase):
    def test_question_examples(self):
        store = build(FILES)
        for name, want in [("f1.txt", True), ("f2.txt", False), ("f3.txt", True),
                           ("f4.txt", False), ("f5.txt", False)]:
            self.assertIs(store.check_contains(name, "a && b || c"), want)
        self.assertEqual(store.get_all_files("a && b || c"), ["f1.txt", "f3.txt"])
        self.assertEqual(store.get_all_files("a || b && c"), ["f1.txt", "f2.txt"])
        self.assertEqual(store.get_all_files("c||a&&b"), ["f1.txt", "f3.txt"])
        self.assertEqual(store.get_all_files("a && zebra"), [])

    def test_whole_words_only_and_case(self):
        store = build({"x": "The Catalog, 2026!"})
        self.assertFalse(store.check_contains("x", "cat"))
        self.assertTrue(store.check_contains("x", "CATALOG && 2026"))
        self.assertFalse(store.check_contains("x", "202"))

    def test_case_folding_that_changes_the_length(self):
        store = build({"x": "Stra\u00dfe", "y": "\u0130stanbul \u0663"})
        self.assertEqual(store.get_all_files("STRASSE"), ["x"])
        self.assertEqual(store.get_all_files("stra\u00dfe && strasse"), ["x"])
        self.assertEqual(store.get_all_files("\u0130STANBUL && \u0663"), ["y"])
        self.assertEqual(store.get_all_files("3"), [])  # Another digit character.

    def test_or_on_both_sides_of_and(self):
        store = build(FILES)
        self.assertEqual(store.get_all_files("d || a && b || c && zebra"),
                         ["f1.txt", "f3.txt"])
        self.assertEqual(store.get_all_files("a && a || a"), ["f1.txt", "f2.txt"])

    def test_malformed_predicates(self):
        store = build(FILES)
        bad = ["", "   ", "&&", "a &&", "|| a", "a b", "a & b", "a | b", "a &&& b",
               "a && || b", "a-b", "a ||| b", "a & & b", "(a)", "!a", "a)", "a &"]
        for predicate in bad:
            with self.subTest(predicate=predicate):
                with self.assertRaises(ValueError):
                    store.check_contains("f1.txt", predicate)
                with self.assertRaises(ValueError):
                    store.get_all_files(predicate)

    def test_error_after_a_deciding_term(self):
        with self.assertRaises(ValueError):
            build(FILES).check_contains("f1.txt", "a || b &&")

    def test_unknown_file(self):
        store = build(FILES)
        with self.assertRaises(KeyError):
            store.check_contains("missing", "a")
        with self.assertRaises(ValueError):
            store.check_contains("missing", "a &&")

    def test_empty_name(self):
        with self.assertRaises(ValueError):
            DocumentStore(lambda name: "a").insert_doc("")

    def test_empty_store(self):
        self.assertEqual(DocumentStore(FILES.__getitem__).get_all_files("a"), [])
        self.assertEqual(
            DocumentStore(FILES.__getitem__, True).get_all_files("!a"), [])

    def test_reinsert_replaces(self):
        files = {"x": "old both", "y": "old"}
        store = build(files)
        files["x"] = "new both"
        self.assertEqual(store.get_all_files("old"), ["x", "y"])
        store.insert_doc("x")
        self.assertEqual(store.get_all_files("old"), ["y"])
        self.assertEqual(store.get_all_files("new"), ["x"])
        self.assertEqual(store.get_all_files("both"), ["x"])
        self.assertFalse(store.check_contains("x", "old"))
        files["y"] = ""
        store.insert_doc("y")
        self.assertEqual(store.get_all_files("old"), [])
        files["y"] = "old"
        store.insert_doc("y")
        self.assertEqual(store.get_all_files("old"), ["y"])

    def test_failed_read_changes_nothing(self):
        files = {"x": "a"}
        store = build(files)
        del files["x"]
        with self.assertRaises(KeyError):
            store.insert_doc("x")
        with self.assertRaises(KeyError):
            store.insert_doc("never")
        self.assertEqual(store.get_all_files("a"), ["x"])
        with self.assertRaises(KeyError):
            store.check_contains("never", "a")

    def test_queries_do_not_change_the_store(self):
        store = build(FILES)
        store.get_all_files("a").clear()
        store.get_all_files("a || c || b")
        store.get_all_files("a && c")
        self.assertEqual(store.get_all_files("a"), ["f1.txt", "f2.txt"])
        self.assertEqual(store.get_all_files("c"), ["f3.txt"])

    def test_long_predicate(self):
        store = build(FILES)
        chain = " || ".join(["zz"] * 20000 + ["d"])
        self.assertTrue(store.check_contains("f3.txt", chain))
        self.assertEqual(store.get_all_files(chain), ["f3.txt"])

    def test_random_against_brute_force(self):
        rng = random.Random(35)
        for round_number in range(250):
            grouping = round_number % 2 == 1
            files = {}
            store = DocumentStore(files.__getitem__, grouping)
            sharded = ShardedDocumentStore(
                files.__getitem__, rng.randint(1, 5), grouping)
            for _ in range(rng.randint(0, 14)):
                name = f"n{rng.randint(0, 8)}"
                words = [rng.choice("abcdefABCDEF") for _ in range(rng.randint(0, 5))]
                files[name] = rng.choice([" ", ", ", "-"]).join(words)
                store.insert_doc(name)
                sharded.insert_doc(name)
            for _ in range(8):
                text, func, _ = random_tree(rng, 3, grouping)
                want = [n for n in sorted(files) if func(brute_words(files[n]))]
                self.assertEqual(store.get_all_files(text), want, text)
                self.assertEqual(sharded.get_all_files(text), want, text)
                for name in files:
                    self.assertIs(store.check_contains(name, text), name in want)
                    self.assertIs(sharded.check_contains(name, text), name in want)


class GroupingTest(unittest.TestCase):
    def test_examples(self):
        store = build(FILES, True)
        self.assertEqual(store.get_all_files("a && (b || c)"), ["f1.txt"])
        self.assertEqual(store.get_all_files("!a && !c"), ["f4.txt", "f5.txt"])
        self.assertEqual(store.get_all_files("!(a || b)"), ["f3.txt", "f5.txt"])
        self.assertEqual(store.get_all_files("!a || b"),
                         ["f1.txt", "f3.txt", "f4.txt", "f5.txt"])
        self.assertEqual(store.get_all_files("!!a"), ["f1.txt", "f2.txt"])

    def test_malformed(self):
        store = build(FILES, True)
        for predicate in ["()", "(a", "a)", "a!", "a (b)", "(a)b", "!", "a && !",
                          "(a &&)", "a ! b", ")a(", "((a)"]:
            with self.subTest(predicate=predicate):
                with self.assertRaises(ValueError):
                    store.get_all_files(predicate)

    def test_deep_nesting(self):
        store = build(FILES, True)
        deep = "(" * 50000 + "a" + ")" * 50000
        self.assertEqual(store.get_all_files(deep), ["f1.txt", "f2.txt"])
        self.assertFalse(store.check_contains("f1.txt", "!" * 50001 + "a"))


class ShardedTest(unittest.TestCase):
    def test_bad_shard_count(self):
        for count in (0, -1):
            with self.assertRaises(ValueError):
                ShardedDocumentStore(FILES.__getitem__, count)

    def test_unusual_file_names(self):
        files = {name: "a" for name in ("x\udce9", "\u96ea.txt", " ", "a && b")}
        store = ShardedDocumentStore(files.__getitem__, 3)
        for name in files:
            store.insert_doc(name)
            self.assertTrue(store.check_contains(name, "a"))
        self.assertEqual(store.get_all_files("a"), sorted(files))
        with self.assertRaises(ValueError):
            store.insert_doc("")

    def test_shard_numbers(self):
        store = ShardedDocumentStore(FILES.__getitem__, 4)
        seen = {store.shard_of(f"doc{i}") for i in range(400)}
        self.assertEqual(seen, {0, 1, 2, 3})

    def test_shard_is_the_same_in_every_process(self):
        folder = os.path.dirname(os.path.abspath(inspect.getfile(ShardedDocumentStore)))
        code = ("from solution import ShardedDocumentStore as S; "
                "s = S(str, 97); print([s.shard_of(f'doc{i}') for i in range(20)])")
        outputs = []
        for seed in ("1", "2"):
            env = dict(os.environ, PYTHONHASHSEED=seed, PYTHONPATH=folder,
                       PYTHONDONTWRITEBYTECODE="1")
            outputs.append(subprocess.run(
                [sys.executable, "-c", code], env=env, check=True,
                capture_output=True, text=True).stdout)
        self.assertEqual(outputs[0], outputs[1])

    def test_errors_and_order(self):
        files = {f"doc{i}": "a" for i in range(30)}
        store = ShardedDocumentStore(files.__getitem__, 4)
        for name in files:
            store.insert_doc(name)
        self.assertEqual(store.get_all_files("a"), sorted(files))
        with self.assertRaises(KeyError):
            store.check_contains("missing", "a")
        with self.assertRaises(ValueError):
            store.get_all_files("a &&")


if __name__ == "__main__":
    unittest.main()
