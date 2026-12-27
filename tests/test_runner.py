from __future__ import annotations

import json
import sys
import unittest.case

import pytest

from conftest import CANDIDATE, SOLUTION, TESTS, add_question
from practicebank import worker
from practicebank.runner import run_target


@pytest.fixture(autouse=True)
def clean_modules():
    yield
    for name in ("solution", "test_solution"):
        sys.modules.pop(name, None)


def test_solution_passes_and_candidate_fails(bank):
    question = add_question(bank, ai_candidate_py=CANDIDATE)
    good = run_target(question, "solution")
    assert good.passed
    assert not good.failed_a_test
    assert good.summary() == "2/2 tests pass"
    bad = run_target(question, "candidate")
    assert bad.failed_a_test
    assert bad.summary() == "1/2 tests pass"


def test_missing_target(bank):
    outcome = run_target(add_question(bank), "exercise")
    assert outcome.status == "missing"
    assert outcome.summary() == "exercise.py does not exist"


def test_a_broken_target_never_falls_back_to_the_solution(bank):
    outcome = run_target(add_question(bank, exercise_py="import nothing_here\n"), "exercise")
    assert outcome.status == "target_error"
    assert "ModuleNotFoundError" in outcome.summary()


def test_broken_tests(bank):
    outcome = run_target(add_question(bank, test_solution_py="from solution import nope\n"), "solution")
    assert outcome.status == "tests_error"
    assert outcome.summary().startswith("a test file does not import")


def test_endless_loop_is_stopped(bank):
    outcome = run_target(add_question(bank, solution_py="while True:\n    pass\n"), "solution", timeout=1)
    assert outcome.status == "timeout"
    assert outcome.summary() == "stopped after 1 seconds"


def test_early_exit_is_reported(bank):
    outcome = run_target(add_question(bank, solution_py="import os\nos._exit(3)\n"), "solution")
    assert outcome.status == "crashed"
    assert "ended early" in outcome.summary()


def test_no_tests_is_not_a_pass(bank):
    outcome = run_target(add_question(bank, test_solution_py="import solution\n"), "solution")
    assert outcome.ran == 0
    assert not outcome.passed


def test_printing_does_not_break_the_report(bank):
    assert run_target(add_question(bank, solution_py="print('hello')\n" + SOLUTION), "solution").passed


def test_worker_counts_subtests_skips_and_unexpected_successes(tmp_path):
    (tmp_path / "solution.py").write_text(SOLUTION)
    (tmp_path / "tests.py").write_text(
        "import unittest\n\nclass T(unittest.TestCase):\n"
        "    def test_sub(self):\n"
        "        for i in range(3):\n            with self.subTest(i=i):\n                self.fail()\n"
        "    @unittest.skip('later')\n    def test_skip(self):\n        pass\n"
        "    @unittest.expectedFailure\n    def test_expected(self):\n        pass\n"
        "    def test_ok(self):\n        pass\n"
    )
    report = worker.run(tmp_path / "solution.py", [tmp_path / "tests.py"])
    assert (report["ran"], report["failed"]) == (3, 2)


def test_worker_main_writes_a_report(tmp_path):
    (tmp_path / "solution.py").write_text(SOLUTION)
    (tmp_path / "tests.py").write_text(TESTS)
    out = tmp_path / "report.json"
    assert worker.main([str(tmp_path / "solution.py"), str(out), str(tmp_path / "tests.py")]) == 0
    assert json.loads(out.read_text())["failed"] == 0


def test_worker_reports_an_exit_during_import(tmp_path):
    (tmp_path / "solution.py").write_text("raise SystemExit(1)\n")
    assert worker.run(tmp_path / "solution.py", [tmp_path / "tests.py"])["status"] == "target_error"


def test_worker_counts_a_test_class_with_its_own_test_case_attribute(tmp_path):
    (tmp_path / "solution.py").write_text("X = 1\n")
    (tmp_path / "tests.py").write_text(
        "import unittest\n"
        "def helper():\n    pass\n"
        "class T(unittest.TestCase):\n"
        "    test_case = staticmethod(helper)\n"
        "    def test_fails(self):\n        self.fail()\n"
        "    def test_ok(self):\n        pass\n"
    )
    report = worker.run(tmp_path / "solution.py", [tmp_path / "tests.py"])
    assert (report["status"], report["failed"]) == ("ran", 1)


def test_worker_leaves_out_a_diff_that_is_too_long(tmp_path):
    # Before Python 3.14, unittest needs minutes to diff two long lists of similar lines.
    (tmp_path / "solution.py").write_text("def evens(n):\n    return [2 * i + 1 for i in range(n)]\n")
    (tmp_path / "tests.py").write_text(
        "import unittest\nfrom solution import evens\n\nclass T(unittest.TestCase):\n"
        "    def test_long(self):\n        self.assertEqual(evens(20000), [2 * i for i in range(20000)])\n"
        "    def test_short(self):\n        self.assertEqual(evens(3), [0, 2, 4])\n"
    )
    before = unittest.case.difflib
    report = worker.run(tmp_path / "solution.py", [tmp_path / "tests.py"])
    assert (report["status"], report["ran"], report["failed"]) == ("ran", 2, 2)
    assert "no line-by-line diff, because the values have 20000 and 20000 lines" in report["output"]
    assert "First differing element 0" in report["output"]
    assert "- [1, 3, 5]" in report["output"]  # a short diff is still shown
    assert unittest.case.difflib is before
    assert worker._BoundedDifflib().SequenceMatcher is before.SequenceMatcher


POOL_SOLUTION = "def double(value):\n    return 2 * value\n"
POOL_TESTS = """\
import multiprocessing
import unittest

from solution import double


def triple(value):
    return 3 * value


class PoolTest(unittest.TestCase):
    def test_workers_import_the_modules_by_name(self):
        with multiprocessing.get_context("spawn").Pool(1) as pool:
            self.assertEqual(pool.map(double, [1, 2]), [2, 4])
            self.assertEqual(pool.map(triple, [1]), [3])
"""


def test_a_spawned_process_can_import_the_solution_and_the_tests(bank):
    question = add_question(bank, solution_py=POOL_SOLUTION, test_solution_py=POOL_TESTS)
    outcome = run_target(question, "solution")
    assert outcome.summary() == "1/1 tests pass", outcome.output


def test_worker_copies_the_files_when_it_cannot_link(tmp_path, monkeypatch):
    (tmp_path / "solution.py").write_text(SOLUTION)
    (tmp_path / "tests.py").write_text(TESTS)

    def refuse(*args):
        raise OSError("no links here")

    monkeypatch.setattr(worker.os, "symlink", refuse)
    before = list(sys.path)
    with worker.importable_by_name(tmp_path / "solution.py", [tmp_path / "tests.py"]):
        folder = sys.path[-1]
        assert (worker.Path(folder) / "solution.py").read_text() == SOLUTION
        sys.path.remove(folder)  # a test that edits sys.path must not break the cleanup
    assert sys.path == before
    assert not worker.Path(folder).exists()
