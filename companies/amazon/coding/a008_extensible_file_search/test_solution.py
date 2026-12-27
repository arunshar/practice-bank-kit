import os
import random
import shutil
import tempfile
import unittest
from pathlib import Path

from solution import (
    NOT_A_FOLDER,
    NOT_FOUND_PREFIX,
    AllOf,
    Document,
    DocumentTypeIs,
    FileFilter,
    FileInfo,
    Folder,
    HasSuffix,
    MinSize,
    NameContains,
    NameEquals,
    SizeAbove,
    find_by_name_part,
    find_exact,
    search_files,
    search_library,
)


class Everything(FileFilter):
    """A filter written outside the library, which shows that callers can add their own."""

    def matches(self, file):
        return True


class Recorder(FileFilter):
    def __init__(self, answer):
        self.answer = answer
        self.seen = []

    def matches(self, file):
        self.seen.append(file.name)
        return self.answer


class CallOnMatch(FileFilter):
    def __init__(self, action):
        self.action = action

    def matches(self, file):
        self.action()
        return True


def info(name="a.txt", size=10, doc_type="txt"):
    return FileInfo("dir/" + name, name, size, doc_type)


def paths(files):
    return [f.path for f in files]


def sample_library():
    return Folder("library", [Document("readme.txt", 40, "text")], [
        Folder("reports", [Document("q1.pdf", 500, "pdf"), Document("q2.pdf", 100, "pdf")], [
            Folder("drafts", [Document("q3.pdf", 101, "pdf"), Document("notes.txt", 900, "text")]),
        ]),
        Folder("empty"),
    ])


class FilterTests(unittest.TestCase):
    def test_size_above_is_strict(self):
        self.assertFalse(SizeAbove(10).matches(info(size=9)))
        self.assertFalse(SizeAbove(10).matches(info(size=10)))
        self.assertTrue(SizeAbove(10).matches(info(size=11)))
        self.assertFalse(SizeAbove(0).matches(info(size=0)))

    def test_min_size_is_inclusive(self):
        self.assertFalse(MinSize(10).matches(info(size=9)))
        self.assertTrue(MinSize(10).matches(info(size=10)))
        self.assertTrue(MinSize(0).matches(info(size=0)))

    def test_name_policies_differ(self):
        file = info(name="q1.pdf.bak")
        self.assertTrue(NameContains("q1.pdf").matches(file))
        self.assertFalse(NameEquals("q1.pdf").matches(file))
        self.assertFalse(HasSuffix(".pdf").matches(file))
        self.assertTrue(HasSuffix(".bak").matches(file))
        self.assertTrue(NameEquals("q1.pdf.bak").matches(file))

    def test_name_filters_ignore_the_rest_of_the_path(self):
        self.assertFalse(NameContains("dir").matches(info(name="a.txt")))

    def test_names_are_case_sensitive_and_types_are_not(self):
        file = info(name="A.PDF", doc_type="PDF")
        self.assertFalse(NameContains("a").matches(file))
        self.assertFalse(NameEquals("a.pdf").matches(file))
        self.assertFalse(HasSuffix(".pdf").matches(file))
        self.assertTrue(DocumentTypeIs("pdf").matches(file))
        self.assertTrue(DocumentTypeIs("PDF").matches(info(doc_type="pdf")))
        self.assertFalse(DocumentTypeIs("pdf").matches(info(doc_type="")))

    def test_all_of(self):
        both = AllOf(SizeAbove(5), HasSuffix(".txt"))
        self.assertTrue(both.matches(info(size=6)))
        self.assertFalse(both.matches(info(size=5)))
        self.assertFalse(both.matches(info(name="a.pdf", size=6)))
        self.assertTrue(AllOf(both, NameContains("a")).matches(info(size=6)))
        self.assertFalse(AllOf(both, NameContains("z")).matches(info(size=6)))

    def test_all_of_nothing_accepts_every_file(self):
        self.assertTrue(AllOf().matches(info()))

    def test_all_of_stops_at_the_first_rejection(self):
        first, second, third = Recorder(True), Recorder(False), Recorder(True)
        self.assertFalse(AllOf(first, second, third).matches(info()))
        self.assertEqual([len(r.seen) for r in (first, second, third)], [1, 1, 0])

    def test_bad_arguments(self):
        for bad in (-1, True, 1.5, "10", None):
            with self.subTest(size=bad):
                with self.assertRaises(ValueError):
                    SizeAbove(bad)
                with self.assertRaises(ValueError):
                    MinSize(bad)
                with self.assertRaises(ValueError):
                    Document("a", bad)
        for bad in ("", None, 3):
            with self.subTest(text=bad):
                for kind in (NameContains, HasSuffix, DocumentTypeIs):
                    with self.assertRaises(ValueError):
                        kind(bad)
        with self.assertRaises(ValueError):
            DocumentTypeIs(".pdf")
        with self.assertRaises(ValueError):
            NameEquals(None)
        with self.assertRaises(TypeError):
            AllOf([SizeAbove(1), SizeAbove(2)])


class LibraryTests(unittest.TestCase):
    def test_question_examples(self):
        root = sample_library()
        self.assertEqual(paths(search_library(root, SizeAbove(100))),
                         ["reports/q1.pdf", "reports/drafts/q3.pdf", "reports/drafts/notes.txt"])
        self.assertEqual(paths(search_library(root, AllOf(SizeAbove(100), DocumentTypeIs("pdf")))),
                         ["reports/q1.pdf", "reports/drafts/q3.pdf"])
        self.assertEqual(paths(search_library(root, HasSuffix(".txt"))),
                         ["readme.txt", "reports/drafts/notes.txt"])
        self.assertEqual(search_library(root, SizeAbove(900)), [])

    def test_result_carries_the_file_facts(self):
        self.assertEqual(search_library(sample_library(), NameEquals("q1.pdf")),
                         [FileInfo("reports/q1.pdf", "q1.pdf", 500, "pdf")])

    def test_caller_defined_filter(self):
        self.assertEqual(len(search_library(sample_library(), Everything())), 5)

    def test_empty_folder(self):
        self.assertEqual(search_library(Folder("x"), Everything()), [])

    def test_order_is_own_documents_then_subfolders_in_list_order(self):
        root = Folder("r", [Document("z", 1), Document("a", 1)], [
            Folder("s2", [Document("m", 1)], [Folder("deep", [Document("n", 1)])]),
            Folder("s1", [Document("b", 1)]),
        ])
        self.assertEqual(paths(search_library(root, Everything())),
                         ["z", "a", "s2/m", "s2/deep/n", "s1/b"])

    def test_folder_cycle_and_shared_folder(self):
        shared = Folder("shared", [Document("s", 1)])
        child = Folder("child", [Document("c", 1)], [shared])
        root = Folder("r", [Document("d", 1)], [child, shared])
        child.subfolders.append(root)
        self.assertEqual(paths(search_library(root, Everything())), ["d", "child/c", "child/shared/s"])

    def test_one_document_in_two_folders_is_reported_twice(self):
        doc = Document("d", 1)
        root = Folder("r", [doc], [Folder("x", [doc])])
        self.assertEqual(paths(search_library(root, Everything())), ["d", "x/d"])

    def test_filter_does_not_prune_folders(self):
        root = Folder("r", [], [Folder("plain", [], [Folder("q", [Document("report.pdf", 5, "pdf")])])])
        self.assertEqual(paths(search_library(root, NameContains("report"))), ["plain/q/report.pdf"])

    def test_non_ascii_names(self):
        root = Folder("r", [Document("报告.PDF", 5, "PDF"), Document("q\u0661.pdf", 5, "pdf")])
        self.assertEqual(paths(search_library(root, NameContains("报告"))), ["报告.PDF"])
        self.assertEqual(search_library(root, NameContains("q1")), [])

    def test_equal_looking_folders_are_different_folders(self):
        root = Folder("r", [], [Folder("x", [Document("d", 1)]), Folder("x", [Document("d", 1)])])
        self.assertEqual(paths(search_library(root, Everything())), ["x/d", "x/d"])

    def test_deep_library(self):
        root = node = Folder("0")
        for _ in range(3000):
            node.subfolders.append(Folder("k"))
            node = node.subfolders[0]
        node.documents.append(Document("bottom", 7))
        found = search_library(root, SizeAbove(6))
        self.assertEqual([f.name for f in found], ["bottom"])
        self.assertEqual(found[0].path, "k/" * 3000 + "bottom")

    def test_bad_arguments(self):
        with self.assertRaises(ValueError):
            search_library(None, Everything())
        with self.assertRaises(TypeError):
            search_library(Folder("r"), None)

    def test_random_graphs_against_brute_force(self):
        def brute(root, keep):
            seen, out = [], []

            def visit(folder, prefix):
                if any(folder is old for old in seen):
                    return
                seen.append(folder)
                out.extend(prefix + d.name for d in folder.documents if keep(d))
                for sub in folder.subfolders:
                    visit(sub, prefix + sub.name + "/")

            visit(root, "")
            return out

        rng = random.Random(8)
        for _ in range(400):
            folders = [Folder(f"f{i}") for i in range(rng.randint(1, 7))]
            for folder in folders:
                for _ in range(rng.randint(0, 3)):
                    name = rng.choice("ab") + rng.choice([".pdf", ".txt"])
                    folder.documents.append(Document(name, rng.randint(0, 4), name[-3:]))
                folder.subfolders.extend(rng.choice(folders) for _ in range(rng.randint(0, 3)))
            limit = rng.randint(0, 4)
            got = search_library(folders[0], AllOf(SizeAbove(limit), DocumentTypeIs("pdf")))
            want = brute(folders[0], lambda d: d.size > limit and d.name.endswith(".pdf"))
            self.assertEqual(paths(got), want)


class DiskCase(unittest.TestCase):
    def setUp(self):
        self.base = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.base, ignore_errors=True)
        self.root = self.base / "root"
        self.root.mkdir()

    def write(self, relative, size=1):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"x" * size)
        return path

    def link(self, relative, target):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            os.symlink(target, path)
        except (OSError, NotImplementedError) as error:
            self.skipTest(f"no symbolic links here: {error}")

    def relative(self, files):
        return [os.path.relpath(f.path, self.root).replace(os.sep, "/") for f in files]


class DiskTests(DiskCase):
    def test_nested_search_order_and_facts(self):
        self.write("b.txt", 5)
        self.write("a/z.PDF", 7)
        self.write("a/inner/k.txt", 9)
        self.write("c/m.txt", 2)
        found = search_files(str(self.root), Everything())
        self.assertEqual(self.relative(found), ["b.txt", "a/z.PDF", "a/inner/k.txt", "c/m.txt"])
        self.assertEqual(found[1], FileInfo(os.path.join(str(self.root), "a", "z.PDF"), "z.PDF", 7, "pdf"))

    def test_filter_does_not_prune_folders(self):
        self.write("plain/deep/report.pdf", 50)
        found = search_files(self.root, AllOf(NameContains("report"), SizeAbove(10)))
        self.assertEqual(self.relative(found), ["plain/deep/report.pdf"])

    def test_document_type_on_disk(self):
        for name in ("a.tar.gz", ".gz", "gz", "b.GZ"):
            self.write(name)
        self.assertEqual(self.relative(search_files(self.root, DocumentTypeIs("gz"))), ["a.tar.gz", "b.GZ"])
        self.assertEqual(self.relative(search_files(self.root, HasSuffix(".gz"))), [".gz", "a.tar.gz"])

    def test_folder_names_are_not_results(self):
        self.write("report/x.txt")
        self.assertEqual(search_files(self.root, NameContains("report")), [])

    def test_invalid_start(self):
        file = self.write("a.txt")
        for bad in (None, "", str(file), str(self.root / "missing")):
            with self.subTest(start=bad), self.assertRaises(NotADirectoryError):
                search_files(bad, Everything())
        with self.assertRaises(TypeError):
            search_files(self.root, None)

    def test_vanished_folder_is_reported_and_skipped(self):
        self.write("a.txt")
        self.write("gone/b.txt")
        self.write("stay/c.txt")
        errors = []
        action = CallOnMatch(lambda: shutil.rmtree(self.root / "gone", ignore_errors=True))
        found = search_files(self.root, action, on_error=lambda path, error: errors.append((path, type(error))))
        self.assertEqual(self.relative(found), ["a.txt", "stay/c.txt"])
        self.assertEqual(errors, [(str(self.root / "gone"), FileNotFoundError)])

    def test_unreadable_folder(self):
        self.write("locked/a.txt")
        self.write("open/b.txt")
        locked = self.root / "locked"
        locked.chmod(0)
        self.addCleanup(locked.chmod, 0o700)
        if os.access(locked, os.R_OK):
            self.skipTest("this user can read every folder")
        errors = []
        found = search_files(self.root, Everything(), on_error=lambda path, error: errors.append(path))
        self.assertEqual(self.relative(found), ["open/b.txt"])
        self.assertEqual(errors, [str(locked)])
        self.assertEqual(self.relative(search_files(self.root, Everything())), ["open/b.txt"])
        with self.assertRaises(PermissionError):
            search_files(locked, Everything())


class LinkTests(DiskCase):
    def test_link_to_ancestor(self):
        self.write("a/b/f.txt")
        self.link("a/b/up", self.root)
        self.link("a/self", ".")
        for follow in (False, True):
            with self.subTest(follow=follow):
                found = search_files(self.root, Everything(), follow_links=follow)
                self.assertEqual(self.relative(found), ["a/b/f.txt"])

    def test_two_links_to_one_folder_outside(self):
        outside = self.base / "outside"
        outside.mkdir()
        (outside / "f.txt").write_bytes(b"123")
        self.link("one", outside)
        self.link("two", outside)
        self.assertEqual(search_files(self.root, Everything()), [])
        found = search_files(self.root, Everything(), follow_links=True)
        self.assertEqual(self.relative(found), ["one/f.txt"])

    def test_first_path_in_visit_order_wins(self):
        self.write("a/x.txt")
        self.write("z/f.txt")
        self.link("a/inner", self.root / "z")
        found = search_files(self.root, Everything(), follow_links=True)
        self.assertEqual(self.relative(found), ["a/x.txt", "a/inner/f.txt"])

    def test_file_aliases(self):
        self.write("real.txt", 4)
        self.link("alias.log", "real.txt")
        os.link(self.root / "real.txt", self.root / "twin.txt")
        self.assertEqual(self.relative(search_files(self.root, Everything())), ["real.txt", "twin.txt"])
        self.assertEqual(self.relative(search_files(self.root, Everything(), unique_files=True)), ["real.txt"])
        found = search_files(self.root, Everything(), follow_links=True)
        self.assertEqual(self.relative(found), ["alias.log", "real.txt", "twin.txt"])
        self.assertEqual([f.size for f in found], [4, 4, 4])
        once = search_files(self.root, Everything(), follow_links=True, unique_files=True)
        self.assertEqual(self.relative(once), ["alias.log"])

    def test_rejected_alias_does_not_hide_a_match(self):
        self.write("real.txt")
        self.link("alias.log", "real.txt")
        found = search_files(self.root, HasSuffix(".txt"), follow_links=True, unique_files=True)
        self.assertEqual(self.relative(found), ["real.txt"])

    def test_broken_links(self):
        self.write("ok.txt")
        self.link("broken", "missing-target")
        self.link("loop", "loop")
        errors = []
        found = search_files(self.root, Everything(), follow_links=True,
                             on_error=lambda path, error: errors.append(os.path.basename(path)))
        self.assertEqual(self.relative(found), ["ok.txt"])
        self.assertEqual(errors, ["broken", "loop"])
        errors.clear()
        search_files(self.root, Everything(), on_error=lambda path, error: errors.append(path))
        self.assertEqual(errors, [])

    def test_start_may_be_a_link(self):
        self.write("f.txt")
        entry = self.base / "entry"
        os.symlink(self.root, entry)
        self.assertEqual(paths(search_files(entry, Everything())), [os.path.join(str(entry), "f.txt")])

    def test_random_trees_against_brute_force(self):
        def brute(start, follow, keep):
            seen, out = set(), []

            def visit(folder):
                real = os.path.realpath(folder)
                if real in seen:
                    return
                seen.add(real)
                names = [n for n in sorted(os.listdir(folder))
                         if follow or not os.path.islink(os.path.join(folder, n))]
                full = [os.path.join(folder, n) for n in names]
                out.extend(p for p in full if os.path.isfile(p) and keep(p))
                for p in full:
                    if os.path.isdir(p):
                        visit(p)

            visit(start)
            return out

        rng = random.Random(80)
        for trial in range(40):
            top = self.root / f"t{trial}"
            top.mkdir()
            folders = [top]
            for i in range(rng.randint(0, 6)):
                folder = rng.choice(folders) / f"{rng.choice('dxm')}{i}"
                folder.mkdir()
                folders.append(folder)
            for i in range(rng.randint(0, 8)):
                (rng.choice(folders) / f"{rng.choice('afz')}{i}{rng.choice(['.txt', '.pdf'])}").write_bytes(
                    b"x" * rng.randint(0, 4))
            for i in range(rng.randint(0, 5)):
                os.symlink(rng.choice(folders), rng.choice(folders) / f"{rng.choice('cny')}{i}")
            limit = rng.randint(0, 3)
            file_filter = AllOf(MinSize(limit), HasSuffix(".txt"))
            for follow in (False, True):
                want = brute(str(top), follow, lambda p: os.path.getsize(p) >= limit and p.endswith(".txt"))
                self.assertEqual(paths(search_files(top, file_filter, follow_links=follow)), want)


class NameVariantTests(DiskCase):
    def test_name_part_with_and_without_minimum_size(self):
        self.write("report.txt", 3)
        self.write("x/old-report.pdf", 5)
        self.write("x/report", 4)
        self.write("x/other.txt", 9)
        self.assertEqual(self.relative(find_by_name_part(self.root, "report")),
                         ["report.txt", "x/old-report.pdf", "x/report"])
        self.assertEqual(self.relative(find_by_name_part(self.root, "report", 4)),
                         ["x/old-report.pdf", "x/report"])
        self.assertEqual(find_by_name_part(self.root, "nothing"), [])

    def test_name_part_arguments(self):
        self.write("report.txt", 0)
        self.assertEqual(self.relative(find_by_name_part(self.root, "report", 0)), ["report.txt"])
        with self.assertRaises(ValueError):
            find_by_name_part(self.root, "report", -1)
        with self.assertRaises(ValueError):
            find_by_name_part(self.root, "")
        with self.assertRaises(NotADirectoryError):
            find_by_name_part(None, "report")

    def test_exact_name_not_a_folder(self):
        file = self.write("a.txt")
        self.assertEqual(NOT_A_FOLDER, "当前搜索的位置不是文件夹")
        for bad in (None, str(file), str(self.root / "missing")):
            with self.subTest(start=bad):
                self.assertEqual(find_exact(bad, "a.txt"), "当前搜索的位置不是文件夹")

    def test_exact_name_not_found(self):
        self.assertEqual(NOT_FOUND_PREFIX, "没找到文件：")
        self.assertEqual(find_exact(self.root, "a.txt"), "没找到文件：a.txt")  # empty directory
        (self.root / "a.txt").mkdir()  # a folder with that name, and still no files
        self.assertEqual(find_exact(self.root, "a.txt"), "没找到文件：a.txt")
        self.write("sub/a.txt.bak")
        self.assertEqual(find_exact(self.root, "a.txt"), "没找到文件：a.txt")
        self.assertEqual(find_exact(self.root, ""), "没找到文件：")

    def test_exact_name_found_at_every_level(self):
        self.write("a.txt")
        self.write("p/q/a.txt")
        self.write("p/ba.txt")
        self.assertEqual(find_exact(self.root, "a.txt"),
                         [str(self.root / "a.txt"), str(self.root / "p" / "q" / "a.txt")])

    def test_exact_name_must_be_text(self):
        with self.assertRaises(ValueError):
            find_exact(self.root, None)


if __name__ == "__main__":
    unittest.main()
