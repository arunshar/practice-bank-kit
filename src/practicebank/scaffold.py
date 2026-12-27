"""Create a new bank, and add an unfinished question to a bank."""

from __future__ import annotations

import json
import re
from pathlib import Path

from practicebank.bank import (
    KINDS,
    MARKER,
    PLACEHOLDER,
    Bank,
    BankError,
    Question,
    valid_id,
    valid_slug,
)
from practicebank.review import LOG_NAME

_ID_PREFIX = {"coding": "c", "design": "d", "ml": "m"}

_GITIGNORE = f"""\
# Your practice files, which `practicebank blank` generates.
exercise.py
# Your own review log.
{LOG_NAME}
__pycache__/
"""

_README = """\
# Practice bank

This bank was created with `practicebank init`.

1. Add a question with `practicebank new coding "Your title"`.
2. Replace every placeholder in the new folder.
3. Run `practicebank gates` until it reports no problem.
4. Run `practicebank index` to update INDEX.md.
"""

_QUESTION = f"""\
# {{title}}

{PLACEHOLDER} State the problem in your own words.

## Interface

{PLACEHOLDER} Name each function or class in backticks, with its inputs and its result.

## Example

{PLACEHOLDER} Show one input and its result.

## Constraints

{PLACEHOLDER} Give input sizes, edge cases and the behavior on bad input.
"""

_ANSWER = f"""\
# Answer: {{title}}

{PLACEHOLDER} Give the short answer first, then the reasons and the trade-offs.
"""

_SOLUTION_MD = f"""\
# Solution: {{title}}

{PLACEHOLDER} Explain the approach, why it is correct, and its time and space cost.
"""

_SOLUTION_PY = f"""\
# {PLACEHOLDER} Replace this function with a complete solution.
def solve(values: list[int]) -> int:
    raise NotImplementedError
"""

_TESTS = f"""\
import unittest

from solution import solve


class SolveTest(unittest.TestCase):
    # {PLACEHOLDER} Cover the example, the edge cases and one large input.
    def test_example(self):
        self.assertEqual(solve([1, 2, 3]), 6)


if __name__ == "__main__":
    unittest.main()
"""

_CANDIDATE = f"""\
# {PLACEHOLDER} Write a plausible version with planted bugs. It must import and fail a test.
def solve(values: list[int]) -> int:
    raise NotImplementedError
"""

_REVIEW = f"""\
# Review: {{title}}

{PLACEHOLDER} Say what the code should do. Do not say how many bugs it has or where they are.
"""

_REVIEW_ANSWERS = f"""\
# Review answers: {{title}}

{PLACEHOLDER} For each planted bug, give the line, an input that shows it, and the fix.
"""


def init_bank(folder: Path, *, flat: bool = False, name: str = "") -> Bank:
    """Create an empty bank in `folder`. Refuse a folder that already has files in it.

    A flat bank has a bank.json file and keeps coding/, design/ and ml/ next to it."""
    folder = folder.expanduser().resolve()
    if folder.exists() and (not folder.is_dir() or any(p.name != ".git" for p in folder.iterdir())):
        raise BankError(f"{folder} already exists and is not an empty folder")
    questions = folder if flat else folder / "bank"
    for kind in KINDS:
        (questions / kind).mkdir(parents=True)
        (questions / kind / ".gitkeep").touch()
    if flat:
        marker = json.dumps({"name": name or folder.name}, indent=2, ensure_ascii=False)
        (folder / MARKER).write_text(marker + "\n", encoding="utf-8")
    (folder / ".gitignore").write_text(_GITIGNORE, encoding="utf-8")
    (folder / "README.md").write_text(_README, encoding="utf-8")
    return Bank(folder)


def next_id(bank: Bank, kind: str) -> str:
    """Return the id after the highest one of this kind, such as c008 after c007."""
    prefix, highest, width = _ID_PREFIX[kind], 0, 3
    for question in bank.questions(kind):
        if valid_id(question.id):
            digits = question.id.lstrip("abcdefghijklmnopqrstuvwxyz")
            if int(digits) >= highest:
                prefix, highest, width = question.id[: -len(digits)], int(digits), len(digits)
    return f"{prefix}{highest + 1:0{width}d}"


def new_question(
    bank: Bank,
    kind: str,
    title: str,
    *,
    question_id: str | None = None,
    slug: str | None = None,
    topic: str = PLACEHOLDER,
    difficulty: str = "medium",
    minutes: int | str = 30,
    with_review: bool = False,
) -> Question:
    """Create a folder whose files hold placeholders. The gates fail until all are replaced."""
    if with_review and kind != "coding":
        raise BankError("only a coding question can have a review drill")
    question_id = question_id or next_id(bank, kind)
    slug = slug or re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    if not valid_id(question_id):
        raise BankError(f"the id {question_id!r} must be lowercase letters and then digits, such as c001")
    if not valid_slug(slug):
        raise BankError(f"the slug {slug!r} must be lowercase words joined by hyphens")
    if any(q.id == question_id for q in bank.questions()):
        raise BankError(f"the id {question_id!r} is already in use")
    meta = {
        "id": question_id,
        "slug": slug,
        "kind": kind,
        "title": title,
        "topic": topic,
        "difficulty": difficulty,
        "minutes": minutes,
        "one_line": PLACEHOLDER,
    }
    files = {"meta.json": json.dumps(meta, indent=2, ensure_ascii=False) + "\n"}
    files["question.md"] = _QUESTION.format(title=title)
    if kind == "coding":
        files["solution.md"] = _SOLUTION_MD.format(title=title)
        files["solution.py"] = _SOLUTION_PY
        files["test_solution.py"] = _TESTS
    else:
        files["answer.md"] = _ANSWER.format(title=title)
    if with_review:
        files["ai_candidate.py"] = _CANDIDATE
        files["ai_review.md"] = _REVIEW.format(title=title)
        files["ai_review_answers.md"] = _REVIEW_ANSWERS.format(title=title)
    folder = bank.questions_dir / kind / f"{question_id}_{slug}"
    folder.mkdir(parents=True)
    for name, text in files.items():
        (folder / name).write_text(text, encoding="utf-8")
    return Question(folder, kind)
