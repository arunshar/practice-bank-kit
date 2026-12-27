from __future__ import annotations

from conftest import CANDIDATE, SOLUTION, TESTS, add_question, edit_meta
from practicebank.gates import check

REVIEW = {
    "ai_candidate_py": CANDIDATE,
    "ai_review_md": "Review this code.\n",
    "ai_review_answers_md": "It only compares neighbors.\n",
}


def test_a_complete_bank_passes(bank):
    add_question(bank, **REVIEW)
    add_question(bank, "d001_cache", "design")
    report = check(bank)
    assert report.ok, report.problems
    assert (report.questions, report.solutions, report.blanks, report.candidates) == (2, 1, 1, 1)
    assert report.warnings == []


def test_a_saved_attempt_does_not_change_the_result(bank):
    question = add_question(bank, exercise_py=SOLUTION)
    assert check(bank).ok
    assert question.read("exercise.py") == SOLUTION


def problems_of(bank, **files):
    question = add_question(bank, **files)
    return "\n".join(check(bank, [question]).problems)


def test_failing_solution(bank):
    problems = problems_of(bank, solution_py=CANDIDATE)
    assert "solution.py must pass every test: 1/2" in problems
    # The report names the test that failed, with the reason.
    assert "FAIL: test_" in problems
    assert "AssertionError" in problems


def test_tests_that_cannot_fail(bank):
    tests = "import unittest\nfrom solution import count_equal_pairs\n\nclass T(unittest.TestCase):\n"
    tests += "    def test_nothing(self):\n        pass\n"
    assert "the blank exercise passes every test" in problems_of(bank, test_solution_py=tests)


def test_blank_that_does_not_import_suggests_keep(bank):
    source = SOLUTION + "\n\ndef make_input():\n    return [1, 1, 1, 2]\n"
    tests = TESTS.replace(
        "import count_equal_pairs", "import count_equal_pairs, make_input\nDATA = make_input()"
    )
    question = add_question(bank, solution_py=source, test_solution_py=tests)
    text = "\n".join(check(bank).problems)
    assert "must import and then fail a test" in text
    assert '"keep" in meta.json' in text
    edit_meta(question, keep=["make_input"])
    assert check(bank).ok


def test_leaked_helper(bank):
    source = SOLUTION.replace("values: list[int]", "values, pick=_pairs_in_group")
    assert "shows helper names: _pairs_in_group" in problems_of(bank, solution_py=source)


def test_candidate_that_passes_and_candidate_that_does_not_import(bank):
    assert "ai_candidate.py passes every test" in problems_of(bank, **REVIEW | {"ai_candidate_py": SOLUTION})
    other = add_question(bank, "c002_other", **REVIEW | {"ai_candidate_py": "import nope\n"})
    assert "ai_candidate.py must import" in "\n".join(check(bank, [other]).problems)


def test_a_brief_that_counts_the_bugs_draws_a_warning(bank):
    add_question(bank, **REVIEW | {"ai_review_md": "This code has three planted bugs.\n"})
    report = check(bank)
    assert report.ok
    assert "three planted bugs" in report.warnings[0]


def test_broken_meta_stops_the_question_and_duplicate_ids_fail(bank):
    question = add_question(bank)
    question.file("meta.json").write_text("{")
    add_question(bank, "c001_again")
    report = check(bank)
    assert report.solutions == 1
    assert any("not valid JSON" in p for p in report.problems)
    assert sum("used by more than one folder" in p for p in report.problems) == 2
