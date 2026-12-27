from __future__ import annotations

import json
import sys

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
    assert outcome.summary().startswith("test_solution.py does not import")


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
    report = worker.run(tmp_path / "solution.py", tmp_path / "tests.py")
    assert (report["ran"], report["failed"]) == (3, 2)


def test_worker_main_writes_a_report(tmp_path):
    (tmp_path / "solution.py").write_text(SOLUTION)
    (tmp_path / "tests.py").write_text(TESTS)
    out = tmp_path / "report.json"
    assert worker.main([str(tmp_path / "solution.py"), str(tmp_path / "tests.py"), str(out)]) == 0
    assert json.loads(out.read_text())["failed"] == 0


def test_worker_reports_an_exit_during_import(tmp_path):
    (tmp_path / "solution.py").write_text("raise SystemExit(1)\n")
    assert worker.run(tmp_path / "solution.py", tmp_path / "tests.py")["status"] == "target_error"
