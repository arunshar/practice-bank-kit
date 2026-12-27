"""The layout of a bank on disk: where questions live and what meta.json must hold."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

KINDS = {"coding": "Coding", "design": "System design", "ml": "Machine learning"}
DIFFICULTIES = ("easy", "medium", "hard")
TARGETS = {
    "solution": "solution.py",
    "exercise": "exercise.py",
    "candidate": "ai_candidate.py",
}
REQUIRED_FILES = {
    "coding": ("question.md", "solution.md", "solution.py", "test_solution.py"),
    "design": ("question.md", "answer.md"),
    "ml": ("question.md", "answer.md"),
}
REVIEW_FILES = ("ai_candidate.py", "ai_review.md", "ai_review_answers.md")
# `practicebank new` writes this marker, and the gates refuse a question that still has it.
PLACEHOLDER = "TODO(practicebank)"

_ID = re.compile(r"[a-z]+[0-9]+")
_SLUG = re.compile(r"[a-z0-9]+(?:[-_][a-z0-9]+)*")
_TEXT_KEYS = ("id", "slug", "kind", "title", "topic", "difficulty", "one_line")


class BankError(Exception):
    """A problem that the user can fix, shown without a traceback."""


@dataclass(frozen=True)
class Question:
    """One question folder. The id and the slug come from the folder name."""

    path: Path
    kind: str

    @property
    def id(self) -> str:
        return self.path.name.partition("_")[0]

    @property
    def slug(self) -> str:
        return self.path.name.partition("_")[2]

    def file(self, name: str) -> Path:
        return self.path / name

    def read(self, name: str) -> str:
        """Return the text of a file in the folder, or an empty string when it is missing."""
        path = self.path / name
        return path.read_text(encoding="utf-8") if path.is_file() else ""

    def meta(self) -> dict[str, Any]:
        """Load meta.json. Raise BankError when it is missing or is not a JSON object."""
        try:
            data = json.loads(self.file("meta.json").read_text(encoding="utf-8"))
        except FileNotFoundError:
            raise BankError(f"{self.path.name}: meta.json is missing") from None
        except ValueError as exc:
            raise BankError(f"{self.path.name}: meta.json is not valid JSON ({exc})") from None
        if not isinstance(data, dict):
            raise BankError(f"{self.path.name}: meta.json must hold a JSON object")
        return data

    def keep(self) -> set[str]:
        """Names that the blank exercise shows complete, from the optional "keep" key."""
        value = self.meta().get("keep", [])
        return {str(name) for name in value} if isinstance(value, list) else set()


@dataclass(frozen=True)
class Bank:
    """A project folder that holds ``bank/coding``, ``bank/design`` and ``bank/ml``."""

    root: Path

    @property
    def questions_dir(self) -> Path:
        return self.root / "bank"

    def questions(self, kind: str | None = None) -> list[Question]:
        """Return the questions in folder order, for one kind or for all of them."""
        found = []
        for name in KINDS if kind is None else (kind,):
            folder = self.questions_dir / name
            if folder.is_dir():
                found += [
                    Question(path, name)
                    for path in sorted(folder.iterdir())
                    if path.is_dir() and not path.name.startswith((".", "__"))
                ]
        return found

    def get(self, question_id: str, kind: str | None = None) -> Question:
        """Find one question by its exact id."""
        matches = [q for q in self.questions(kind) if q.id == question_id]
        if len(matches) == 1:
            return matches[0]
        if matches:
            names = ", ".join(q.path.name for q in matches)
            raise BankError(f"the id {question_id!r} is used by more than one folder: {names}")
        label = f"{kind} question" if kind else "question"
        raise BankError(f"no {label} has the id {question_id!r}")


def find_bank(start: str | Path | None = None) -> Bank:
    """Find the bank at `start`, in $PRACTICEBANK_ROOT, or in the closest parent folder."""
    given = start or os.environ.get("PRACTICEBANK_ROOT")
    if given:
        root = Path(given).expanduser().resolve()
        if not _is_root(root):
            raise BankError(f"{root} has no bank/ folder with {', '.join(KINDS)} inside")
        return Bank(root)
    here = Path.cwd().resolve()
    for folder in (here, *here.parents):
        if _is_root(folder):
            return Bank(folder)
    raise BankError("no bank found here or in a parent folder. Create one with: practicebank init DIR")


def _is_root(folder: Path) -> bool:
    return any((folder / "bank" / kind).is_dir() for kind in KINDS)


def valid_slug(slug: str) -> bool:
    return bool(_SLUG.fullmatch(slug))


def valid_id(question_id: str) -> bool:
    return bool(_ID.fullmatch(question_id))


def meta_problems(question: Question) -> list[str]:
    """List every way in which the meta.json of a question breaks the format."""
    try:
        meta = question.meta()
    except BankError as exc:
        return [str(exc).partition(": ")[2]]
    problems = []
    for key in _TEXT_KEYS:
        value = meta.get(key)
        if not isinstance(value, str) or not value.strip():
            problems.append(f'meta.json needs a non-empty text value for "{key}"')
        elif PLACEHOLDER in value:
            problems.append(f'meta.json still has a placeholder in "{key}"')
        elif "\n" in value:
            problems.append(f'meta.json must keep "{key}" on one line')
    minutes = meta.get("minutes")
    if isinstance(minutes, bool) or not isinstance(minutes, int) or minutes <= 0:
        problems.append('meta.json needs a positive whole number for "minutes"')
    if meta.get("difficulty") not in DIFFICULTIES:
        problems.append(f'"difficulty" must be one of {", ".join(DIFFICULTIES)}')
    for key, expected in (("id", question.id), ("slug", question.slug), ("kind", question.kind)):
        if meta.get(key) != expected:
            problems.append(f'"{key}" is {meta.get(key)!r}, but the folder says {expected!r}')
    if not valid_id(question.id) or not valid_slug(question.slug):
        problems.append("the folder name must look like c001_short-name")
    keep = meta.get("keep", [])
    if not isinstance(keep, list) or not all(isinstance(name, str) for name in keep):
        problems.append('"keep" must be a list of names from solution.py')
    return problems


def file_problems(question: Question) -> list[str]:
    """List missing, empty and unfinished files, including half of a review drill."""
    needed = list(REQUIRED_FILES[question.kind])
    if any(question.file(name).exists() for name in REVIEW_FILES):
        needed += REVIEW_FILES
    problems = []
    for name in needed:
        text = question.read(name)
        if not text.strip():
            problems.append(f"{name} is missing or empty")
        elif PLACEHOLDER in text:
            problems.append(f"{name} still has a {PLACEHOLDER} marker")
    return problems
