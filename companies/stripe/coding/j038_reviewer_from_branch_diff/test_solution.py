"""Tests for j038. Run with: practicebank test j038 --target solution"""

import os
import random
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from solution import (
    changed_files,
    changed_files_git,
    changed_files_with_renames,
    owner_of,
    parse_owners,
    pick_reviewer,
    pick_reviewer_with_folders,
    pick_reviewer_with_renames,
    rank_reviewers,
)

BASE = {"api/pay.py": "v1", "api/refund.py": "v1", "web/home.js": "v1", "README.md": "v1"}
HEAD = {"api/pay.py": "v2", "web/home.js": "v2", "README.md": "v1", "api/tax.py": "v1"}
OWNERS = """path,owner
api/pay.py,alice
api/refund.py,alice
api/tax.py,bob
web/home.js,bob
README.md,carol
"""


def to_csv(rules):
    return "path,owner\n" + "".join(f"{path},{owner}\n" for path, owner in rules.items())


# Slow references, written straight from the rules in question.md.


def slow_changed(base, head):
    return [p for p in sorted(set(base) | set(head))
            if (p in base) != (p in head) or base.get(p) != head.get(p)]


def slow_top(credited):
    best = None
    for name in sorted({c for c in credited if c is not None}):
        if best is None or credited.count(name) > credited.count(best):
            best = name
    return best


def slow_owner(path, rules):
    if path in rules:
        return rules[path]
    matches = [r for r in rules if r == "/" or (r.endswith("/") and path.startswith(r))]
    return rules[max(matches, key=lambda r: 0 if r == "/" else len(r))] if matches else None


def slow_renames(base, head):
    removed = [p for p in sorted(base) if p not in head]
    result = [(p, p) for p in base if p in head and base[p] != head[p]]
    for new in sorted(p for p in head if p not in base):
        old = next((p for p in removed if base[p] == head[new]), None)
        if old is not None:
            removed.remove(old)
        result.append((old, new))
    result += [(p, None) for p in removed]
    return sorted(result, key=lambda c: c[0] if c[1] is None else c[1])


class ExampleTests(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(changed_files(BASE, HEAD),
                         ["api/pay.py", "api/refund.py", "api/tax.py", "web/home.js"])
        self.assertEqual(pick_reviewer(BASE, HEAD, OWNERS), "alice")

    def test_example_2(self):
        base = {"a.txt": "1", "b.txt": "1", "c.txt": "1"}
        head = {"a.txt": "2", "b.txt": "2", "c.txt": "2"}
        rules = {"a.txt": "zoe", "b.txt": "zoe", "c.txt": "amy"}
        self.assertEqual(pick_reviewer(base, head, to_csv(rules)), "zoe")

    def test_example_3_equal_branches(self):
        self.assertEqual(changed_files(BASE, dict(BASE)), [])
        self.assertIsNone(pick_reviewer(BASE, dict(BASE), OWNERS))

    def test_example_4_no_owner(self):
        self.assertIsNone(pick_reviewer({}, {"notes.txt": "x"}, OWNERS))


class ChangedFilesTests(unittest.TestCase):
    def test_empty_file_is_not_a_missing_file(self):
        self.assertEqual(changed_files({}, {"a": ""}), ["a"])
        self.assertEqual(changed_files({"a": ""}, {}), ["a"])
        self.assertEqual(changed_files({"a": ""}, {"a": ""}), [])

    def test_white_space_and_case_count(self):
        self.assertEqual(changed_files({"a": "x"}, {"a": "x "}), ["a"])
        self.assertEqual(changed_files({"A": "x"}, {"a": "x"}), ["A", "a"])

    def test_both_empty_and_inputs_unchanged(self):
        self.assertEqual(changed_files({}, {}), [])
        base, head = dict(BASE), dict(HEAD)
        changed_files(base, head)
        self.assertEqual((base, head), (BASE, HEAD))


class ParseOwnersTests(unittest.TestCase):
    def test_details(self):
        text = '\ufeff\r\n Path , OWNER \r\n\r\n"a,b.py", alice \r\n   \r\nmy file.py,Bob Lee\r\n'
        self.assertEqual(parse_owners(text), {"a,b.py": "alice", "my file.py": "Bob Lee"})

    def test_spaces_in_a_path_are_kept(self):
        self.assertEqual(parse_owners("path,owner\na.py ,al\n"), {"a.py ": "al"})

    def test_quoted_line_break_and_accent_forms(self):
        text = 'path,owner\n"a\nb",x\ncaf\u00e9,y\ncafe\u0301,z\n'
        self.assertEqual(parse_owners(text), {"a\nb": "x", "caf\u00e9": "y", "cafe\u0301": "z"})

    def test_header_only_and_no_final_newline(self):
        self.assertEqual(parse_owners("path,owner"), {})
        self.assertEqual(parse_owners("path,owner\na,b"), {"a": "b"})

    def test_repeated_path(self):
        self.assertEqual(parse_owners("path,owner\na,x\na,x\n"), {"a": "x"})
        with self.assertRaises(ValueError):
            parse_owners("path,owner\na,x\na,y\n")

    def test_root_rule_is_allowed(self):
        self.assertEqual(parse_owners("path,owner\n/,x\n"), {"/": "x"})

    def test_bad_files(self):
        for text in ("", "\n\n", "a.py,alice\n", "owner,path\n", "path\n",
                     "path,owner\na\n", "path,owner\na,b,c\n", "path,owner\n,b\n",
                     "path,owner\n  ,b\n", "path,owner\na,\n", "path,owner\na,  \n",
                     "path,owner\n/a,b\n", 'path,owner\n"a,b\n', 'path,owner\n"a"x,b\n'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_owners(text)


class PickReviewerTests(unittest.TestCase):
    def test_tie_goes_to_first_name_in_any_file_order(self):
        head = {"a": "1", "b": "1"}
        self.assertEqual(pick_reviewer({}, head, to_csv({"a": "zed", "b": "amy"})), "amy")
        self.assertEqual(pick_reviewer({}, head, to_csv({"a": "amy", "b": "zed"})), "amy")
        self.assertEqual(pick_reviewer({}, head, to_csv({"a": "amy", "b": "Zed"})), "Zed")

    def test_only_changed_files_count(self):
        base = {"a": "1", "b": "1", "c": "1"}
        rules = to_csv({"a": "amy", "b": "amy", "c": "zed", "gone": "amy"})
        self.assertEqual(pick_reviewer(base, {"a": "1", "b": "1", "c": "2"}, rules), "zed")

    def test_unowned_majority_is_ignored(self):
        self.assertEqual(pick_reviewer({}, {"a": "", "b": "", "c": ""}, to_csv({"c": "zed"})), "zed")

    def test_base_problem_has_no_folder_rules(self):
        self.assertIsNone(pick_reviewer({}, {"api/a.py": "1"}, to_csv({"api/": "x", "/": "y"})))

    def test_quoted_path_and_three_way_tie(self):
        text = 'path,owner\n"a,1",bob\n"say ""hi""",Zed\nc,amy\nunchanged,amy\n'
        base = {"a,1": "", "unchanged": "x"}
        head = {'say "hi"': "", "c": "", "unchanged": "x"}
        self.assertEqual(pick_reviewer(base, head, text), "Zed")  # upper case sorts first
        self.assertEqual(pick_reviewer(base, {"unchanged": "y"}, text), "amy")

    def test_bad_csv_is_reported_even_without_changes(self):
        with self.assertRaises(ValueError):
            pick_reviewer({}, {}, "nonsense")

    def test_move_counts_twice(self):
        rules = to_csv({"old": "zed", "new": "zed", "x": "amy"})
        self.assertEqual(pick_reviewer({"old": "1"}, {"new": "1", "x": "2"}, rules), "zed")

    def test_random_against_brute_force(self):
        rng = random.Random(38)
        paths = [f"{d}{f}" for d in ("", "a/", "a/b/", "ab/") for f in "xyz"]
        folders = ["/", "a/", "a/b/", "ab/"]
        for _ in range(3000):
            base = {p: rng.choice("012") for p in paths if rng.random() < 0.5}
            head = {p: rng.choice("012") for p in paths if rng.random() < 0.5}
            for p in base:
                if rng.random() < 0.4:
                    head[p] = base[p]
            rules = {p: rng.choice(["amy", "bob", "Cy", "dee"])
                     for p in paths + folders if rng.random() < 0.6}
            text = to_csv(rules)
            changed = slow_changed(base, head)
            self.assertEqual(changed_files(base, head), changed)
            exact = [rules.get(p) for p in changed]
            self.assertEqual(pick_reviewer(base, head, text), slow_top(exact))
            deep = [slow_owner(p, rules) for p in changed]
            self.assertEqual([owner_of(p, rules) for p in changed], deep)
            self.assertEqual(pick_reviewer_with_folders(base, head, text), slow_top(deep))
            pairs = slow_renames(base, head)
            self.assertEqual(changed_files_with_renames(base, head), pairs)
            credited = [rules.get(old) or rules.get(new) for old, new in pairs]
            self.assertEqual(pick_reviewer_with_renames(base, head, text), slow_top(credited))
            ranked = rank_reviewers(changed, rules, author="bob")
            names = [c for c in exact if c not in (None, "bob")]
            self.assertEqual(ranked, sorted(((n, names.count(n)) for n in set(names)),
                                            key=lambda item: (-item[1], item[0])))


class FolderTests(unittest.TestCase):
    RULES = {"/": "root", "api/": "alice", "api/pay.py": "bob", "api/v2/deep/": "dan"}

    def test_most_specific_rule(self):
        for path, owner in (("api/pay.py", "bob"), ("api/v2/x.py", "alice"), ("apis/x.py", "root"),
                            ("api/v2/deep/er/x.py", "dan"), ("top.txt", "root"), ("api", "root")):
            with self.subTest(path=path):
                self.assertEqual(owner_of(path, self.RULES), owner)

    def test_no_match(self):
        self.assertIsNone(owner_of("src2/a.py", {"src/": "x"}))
        self.assertIsNone(owner_of("a/src/b.py", {"src/": "x"}))
        self.assertIsNone(owner_of("a.py", {}))

    def test_rule_without_slash_is_a_file(self):
        self.assertIsNone(owner_of("api/x.py", {"api": "x"}))

    def test_empty_path(self):
        with self.assertRaises(ValueError):
            owner_of("", self.RULES)

    def test_very_deep_path(self):
        self.assertEqual(owner_of("d/" * 3000 + "f", {"d/": "x"}), "x")

    def test_pick(self):
        head = {"api/a": "1", "api/b": "1", "api/pay.py": "1", "z": "1"}
        self.assertEqual(pick_reviewer_with_folders({}, head, to_csv(self.RULES)), "alice")


class RankTests(unittest.TestCase):
    OWNERS = {"a": "zed", "b": "zed", "c": "bob", "d": "amy", "e": "amy", "f": "cat"}

    def test_order_author_and_limit(self):
        files = ["a", "b", "c", "d", "e", "f", "unowned"]
        full = [("amy", 2), ("zed", 2), ("bob", 1), ("cat", 1)]
        self.assertEqual(rank_reviewers(files, self.OWNERS), full)
        self.assertEqual(rank_reviewers(files, self.OWNERS, author="amy", limit=2),
                         [("zed", 2), ("bob", 1)])
        self.assertEqual(rank_reviewers(files, self.OWNERS, author="nobody"), full)
        self.assertEqual(rank_reviewers(files, self.OWNERS, limit=99), full)

    def test_limits(self):
        self.assertEqual(rank_reviewers(["a"], self.OWNERS, limit=0), [])
        with self.assertRaises(ValueError):
            rank_reviewers(["a"], self.OWNERS, limit=-1)

    def test_only_the_author_and_repeated_paths(self):
        self.assertEqual(rank_reviewers(["a"], self.OWNERS, author="zed"), [])
        self.assertEqual(rank_reviewers(["a", "a"], self.OWNERS), [("zed", 1)])


class RenameTests(unittest.TestCase):
    def test_kinds_of_change(self):
        base = {"mod": "1", "old": "body", "gone": "g", "same": "s"}
        head = {"mod": "2", "new": "body", "add": "n", "same": "s"}
        self.assertEqual(changed_files_with_renames(base, head),
                         [(None, "add"), ("gone", None), ("mod", "mod"), ("old", "new")])

    def test_equal_contents_pair_in_sorted_order(self):
        self.assertEqual(changed_files_with_renames({"b": "", "a": "", "c": ""}, {"z": "", "y": ""}),
                         [("c", None), ("a", "y"), ("b", "z")])
        self.assertEqual(changed_files_with_renames({"a": "1"}, {"z": "1", "y": "1"}),
                         [("a", "y"), (None, "z")])

    def test_swapped_contents_are_two_edits(self):
        self.assertEqual(changed_files_with_renames({"a": "1", "b": "2"}, {"a": "2", "b": "1"}),
                         [("a", "a"), ("b", "b")])

    def test_edited_file_is_not_a_move_source(self):
        # "a" still exists in the head branch, so its old content did not move to "b".
        self.assertEqual(changed_files_with_renames({"a": "1"}, {"a": "2", "b": "1"}),
                         [("a", "a"), (None, "b")])

    def test_chain_of_moves_is_not_guessed(self):
        # "a" moved onto "b", and the old "b" moved to "c". Path "b" exists on both sides.
        self.assertEqual(changed_files_with_renames({"a": "1", "b": "2"}, {"b": "1", "c": "2"}),
                         [("a", None), ("b", "b"), (None, "c")])

    def test_copy_is_not_a_move(self):
        self.assertEqual(changed_files_with_renames({"a": "1"}, {"a": "1", "b": "1"}), [(None, "b")])

    def test_move_counts_once_for_the_old_owner(self):
        base, head = {"old": "1"}, {"new": "1", "x": "2"}
        rules = {"old": "zed", "new": "zed", "x": "amy"}
        self.assertEqual(pick_reviewer(base, head, to_csv(rules)), "zed")
        self.assertEqual(pick_reviewer_with_renames(base, head, to_csv(rules)), "amy")
        self.assertEqual(pick_reviewer_with_renames({"old": "1"}, {"new": "1"},
                                                    to_csv({"old": "zed", "new": "amy"})), "zed")
        self.assertEqual(pick_reviewer_with_renames({"old": "1"}, {"new": "1"},
                                                    to_csv({"new": "amy"})), "amy")


@unittest.skipUnless(shutil.which("git"), "git is not installed")
class GitTests(unittest.TestCase):
    """main gets a commit after feature splits off, so the two comparisons differ."""

    @classmethod
    def setUpClass(cls):
        clean = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        clean.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        patcher = mock.patch.dict(os.environ, clean, clear=True)
        patcher.start()
        cls.addClassCleanup(patcher.stop)
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.repo = folder.name
        cls.git("init", "-q")
        cls.git("checkout", "-q", "-b", "main")
        cls.commit({"keep.txt": "k", "edit.txt": "1", "old.txt": "a long enough body\n" * 5})
        cls.git("checkout", "-q", "-b", "feature")
        cls.git("mv", "old.txt", "new.txt")
        cls.commit({"edit.txt": "2", "dir/caf\u00e9 menu.txt": "x"})
        cls.git("checkout", "-q", "main")
        cls.commit({"main_only.txt": "m"})
        cls.git("checkout", "-q", "--orphan", "island")
        cls.commit({"island.txt": "i"})

    @classmethod
    def git(cls, *args):
        subprocess.run(["git", "-C", cls.repo, "-c", "user.name=T", "-c", "user.email=t@example.com",
                        *args], check=True, capture_output=True)

    @classmethod
    def commit(cls, files):
        for path, body in files.items():
            full = os.path.join(cls.repo, path)
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as handle:
                handle.write(body)
        cls.git("add", "-A")
        cls.git("commit", "-q", "-m", "c")

    FEATURE = ["dir/caf\u00e9 menu.txt", "edit.txt", "new.txt", "old.txt"]

    def test_tip_to_tip(self):
        self.assertEqual(changed_files_git(self.repo, "main", "feature"),
                         sorted(self.FEATURE + ["main_only.txt"]))
        self.assertEqual(changed_files_git(self.repo, "main", "main"), [])

    def test_from_split_point(self):
        self.assertEqual(changed_files_git(self.repo, "main", "feature", from_merge_base=True),
                         self.FEATURE)
        self.assertEqual(changed_files_git(self.repo, "feature", "main", from_merge_base=True),
                         ["main_only.txt"])

    def test_bad_references(self):
        for ref in ("", "--stat", "main..feature", "no-such-branch", "^main", "main^!",
                    "main^@", "main:keep.txt", "main:"):
            with self.subTest(ref=ref):
                with self.assertRaises(ValueError):
                    changed_files_git(self.repo, ref, "feature")
                with self.assertRaises(ValueError):
                    changed_files_git(self.repo, "main", ref)

    def test_unrelated_history_has_no_split_point(self):
        self.assertIn("island.txt", changed_files_git(self.repo, "main", "island"))
        with self.assertRaises(ValueError):
            changed_files_git(self.repo, "main", "island", from_merge_base=True)


if __name__ == "__main__":
    unittest.main()
