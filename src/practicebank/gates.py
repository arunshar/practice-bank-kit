"""The gates: checks that every question must pass before it enters a bank."""

from __future__ import annotations

import os
import re
import tempfile
from collections import Counter
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

from practicebank.bank import Bank, Question, file_problems, meta_problems
from practicebank.blank import blank_for, leaked_names
from practicebank.runner import DEFAULT_TIMEOUT, Outcome, run_file, run_target

_BUG_COUNT = re.compile(
    r"\b(\d+|one|two|three|four|five|six|seven)\s+(?:\w+\s+)?(bugs?|defects?|errors?|mistakes?)\b",
    re.IGNORECASE,
)


@dataclass
class Report:
    """What the gates found. Problems fail the run, and warnings do not."""

    questions: int = 0
    solutions: int = 0
    blanks: int = 0
    candidates: int = 0
    problems: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems


def check(
    bank: Bank,
    questions: Sequence[Question] | None = None,
    timeout: float = DEFAULT_TIMEOUT,
    jobs: int | None = None,
) -> Report:
    """Check the given questions, or the whole bank.

    `jobs` is the number of questions that run at one time. The default is one per processor,
    because a test that measures time can fail when the machine runs too many at once."""
    chosen = bank.questions() if questions is None else list(questions)
    report = Report()
    uses = Counter(q.id for q in bank.questions())
    with ThreadPoolExecutor(max_workers=jobs or os.cpu_count() or 4) as pool:
        parts = list(pool.map(lambda q: _check_question(q, timeout), chosen))
    for question, part in zip(chosen, parts):
        if uses[question.id] > 1:
            part.problems.append(f"the id {question.id} is used by more than one folder")
        report.questions += part.questions
        report.solutions += part.solutions
        report.blanks += part.blanks
        report.candidates += part.candidates
        report.problems += [f"{question.path.name}: {text}" for text in part.problems]
        report.warnings += [f"{question.path.name}: {text}" for text in part.warnings]
    return report


def _check_question(question: Question, timeout: float) -> Report:
    part = Report(questions=1, problems=meta_problems(question) + file_problems(question))
    if question.kind != "coding" or part.problems:
        return part  # running unfinished files would only repeat the same problem
    part.solutions = 1
    solution = run_target(question, "solution", timeout)
    if not solution.passed:
        part.problems.append(f"solution.py must pass every test: {solution.summary()}")
        part.problems += _failed_tests(solution)
        return part
    part.blanks = 1
    part.problems += _blank_problems(question, timeout)
    if question.file("ai_candidate.py").is_file():
        part.candidates = 1
        candidate = run_target(question, "candidate", timeout)
        part.problems += _must_fail("ai_candidate.py", candidate)
        found = _BUG_COUNT.search(question.read("ai_review.md"))
        if found:
            part.warnings.append(f'ai_review.md may give away the number of bugs ("{found.group(0)}")')
    return part


def _failed_tests(outcome: Outcome) -> list[str]:
    """Name each failed test with its last line, so that a log from another machine is enough."""
    if outcome.status != "ran":
        return []
    lines: list[str] = []
    for block in outcome.output.split("=" * 70 + "\n")[1:]:
        head, _, body = block.partition("\n" + "-" * 70 + "\n")
        trace = body.split("-" * 70)[0].strip().splitlines()
        lines.append(f"{head.splitlines()[0]}: {trace[-1][:300] if trace else 'no message'}")
    return lines[:5]


def _blank_problems(question: Question, timeout: float) -> list[str]:
    """Check a fresh blank in a temporary folder, so that a saved attempt never matters."""
    with tempfile.TemporaryDirectory() as folder:
        blank = Path(folder) / "exercise.py"
        blank.write_text(blank_for(question), encoding="utf-8")
        problems = _must_fail("the blank exercise", run_file(question, blank, timeout))
    if problems:
        problems[0] += '. A name that the tests need complete can go in "keep" in meta.json'
    leaks = leaked_names(question)
    if leaks:
        problems.append(
            f"the blank exercise shows helper names: {', '.join(leaks)}. "
            'Inline them in solution.py, name them in question.md, or list them in "keep"'
        )
    return problems


def _must_fail(label: str, outcome: Outcome) -> list[str]:
    if outcome.passed:
        return [f"{label} passes every test, so the tests do not see what is wrong with it"]
    if not outcome.failed_a_test:
        return [f"{label} must import and then fail a test: {outcome.summary()}"]
    return []
