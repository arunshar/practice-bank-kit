"""Run the tests of a question in a child process, with a time limit."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from practicebank.bank import TARGETS, Question

DEFAULT_TIMEOUT = 60.0


@dataclass(frozen=True)
class Outcome:
    """The result of one run.

    `status` is "ran", "target_error" (the target did not import), "tests_error" (the test
    file did not import), "timeout", "crashed" or "missing"."""

    status: str
    ran: int = 0
    failed: int = 0
    output: str = ""

    @property
    def passed(self) -> bool:
        return self.status == "ran" and self.ran > 0 and self.failed == 0

    @property
    def failed_a_test(self) -> bool:
        return self.status == "ran" and self.failed > 0

    def summary(self) -> str:
        if self.status == "ran":
            return f"{max(0, self.ran - self.failed)}/{self.ran} tests pass"
        if self.status == "target_error":
            return f"the file does not import ({self.output})"
        if self.status == "tests_error":
            return f"test_solution.py does not import ({self.output})"
        return self.output


def run_target(question: Question, target: str, timeout: float = DEFAULT_TIMEOUT) -> Outcome:
    """Run the tests against solution.py, exercise.py or ai_candidate.py."""
    return run_file(question, question.file(TARGETS[target]), timeout)


def run_file(question: Question, target: Path, timeout: float = DEFAULT_TIMEOUT) -> Outcome:
    """Run the tests of `question` against any file."""
    tests = question.file("test_solution.py")
    for path in (target, tests):
        if not path.is_file():
            return Outcome("missing", output=f"{path.name} does not exist")
    worker = Path(__file__).with_name("worker.py")
    with tempfile.TemporaryDirectory() as folder:
        report = Path(folder) / "report.json"
        command = [sys.executable, "-B", str(worker), str(target), str(tests), str(report)]
        try:
            done = subprocess.run(  # noqa: S603
                command,
                cwd=question.path,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                errors="replace",
                timeout=timeout,
                check=False,
            )
        except subprocess.TimeoutExpired:
            return Outcome("timeout", output=f"stopped after {timeout:g} seconds")
        if not report.is_file():
            last = (done.stderr.strip().splitlines() or ["no output"])[-1]
            return Outcome("crashed", output=f"the test process ended early ({last})")
        return Outcome(**json.loads(report.read_text(encoding="utf-8")))
