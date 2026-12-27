"""Shared fixtures. Every test builds its own bank in a temporary folder."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from practicebank.bank import Bank, Question
from practicebank.scaffold import init_bank

SOLUTION = '''\
"""Count pairs with a hash map."""
from collections import Counter


def _pairs_in_group(size):
    return size * (size - 1) // 2


def count_equal_pairs(values: list[int]) -> int:
    """Group equal values, then count the pairs in each group."""
    return sum(_pairs_in_group(n) for n in Counter(values).values())
'''
TESTS = """\
import unittest

from solution import count_equal_pairs


class PairTest(unittest.TestCase):
    def test_pairs(self):
        self.assertEqual(count_equal_pairs([1, 1, 1, 2]), 3)

    def test_empty(self):
        self.assertEqual(count_equal_pairs([]), 0)
"""
CANDIDATE = """\
def count_equal_pairs(values):
    return sum(1 for a, b in zip(values, values[1:]) if a == b)
"""


def add_question(bank: Bank, name: str = "c001_equal-pairs", kind: str = "coding", **files: str) -> Question:
    """Write a complete, valid question. A keyword such as solution_py replaces solution.py."""
    folder = bank.questions_dir / kind / name
    folder.mkdir(parents=True)
    question_id, _, slug = name.partition("_")
    meta = {
        "id": question_id,
        "slug": slug,
        "kind": kind,
        "title": "Equal pairs",
        "topic": "hashing",
        "difficulty": "easy",
        "minutes": 15,
        "one_line": "Count each value, then add n(n-1)/2.",
    }
    texts = {"meta.json": json.dumps(meta), "question.md": "# Equal pairs\n\nWrite `count_equal_pairs`.\n"}
    if kind == "coding":
        texts |= {"solution.md": "Count.\n", "solution.py": SOLUTION, "test_solution.py": TESTS}
    else:
        texts["answer.md"] = "An answer.\n"
    for key, text in files.items():
        stem, _, suffix = key.rpartition("_")
        texts[f"{stem}.{suffix}"] = text
    for file_name, text in texts.items():
        (folder / file_name).write_text(text, encoding="utf-8")
    return Question(folder, kind)


def edit_meta(question: Question, **changes: object) -> None:
    question.file("meta.json").write_text(json.dumps(question.meta() | changes), encoding="utf-8")


@pytest.fixture
def bank(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Bank:
    monkeypatch.delenv("PRACTICEBANK_ROOT", raising=False)
    made = init_bank(tmp_path / "demo")
    monkeypatch.chdir(made.root)
    return made
