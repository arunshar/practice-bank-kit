from __future__ import annotations

import pytest

from conftest import add_question, edit_meta
from practicebank.bank import BankError, file_problems, find_bank, meta_problems


def test_find_bank_searches_upward(bank, monkeypatch):
    question = add_question(bank)
    monkeypatch.chdir(question.path)
    assert find_bank().root == bank.root


def test_find_bank_uses_the_argument_then_the_environment(bank, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    assert find_bank(bank.root).root == bank.root
    monkeypatch.setenv("PRACTICEBANK_ROOT", str(bank.root))
    assert find_bank().root == bank.root


def test_find_bank_reports_a_missing_bank(tmp_path, monkeypatch):
    monkeypatch.delenv("PRACTICEBANK_ROOT", raising=False)
    monkeypatch.chdir(tmp_path)
    with pytest.raises(BankError, match="no bank found"):
        find_bank()
    with pytest.raises(BankError, match="has no bank/ folder"):
        find_bank(tmp_path)


def test_get_needs_an_exact_and_unique_id(bank):
    add_question(bank)
    assert bank.get("c001").slug == "equal-pairs"
    with pytest.raises(BankError, match="no question has the id 'c00'"):
        bank.get("c00")
    with pytest.raises(BankError, match="no design question"):
        bank.get("c001", "design")
    add_question(bank, "c001_other")
    with pytest.raises(BankError, match="more than one folder"):
        bank.get("c001")


def test_questions_skips_a_missing_kind_and_hidden_folders(bank):
    (bank.questions_dir / "ml" / ".gitkeep").unlink()
    (bank.questions_dir / "ml").rmdir()
    (bank.questions_dir / "coding" / "__pycache__").mkdir()
    assert bank.questions() == []


def test_valid_question_has_no_problems(bank):
    question = add_question(bank)
    assert meta_problems(question) == []
    assert file_problems(question) == []


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        ({"title": " "}, '"title"'),
        ({"topic": 3}, '"topic"'),
        ({"one_line": "a\nb"}, "on one line"),
        ({"one_line": "TODO(practicebank)"}, "placeholder"),
        ({"minutes": 0}, "positive whole number"),
        ({"minutes": True}, "positive whole number"),
        ({"minutes": "15"}, "positive whole number"),
        ({"difficulty": "extreme"}, "must be one of easy"),
        ({"id": "c002"}, "the folder says 'c001'"),
        ({"slug": "other"}, "the folder says 'equal-pairs'"),
        ({"kind": "ml"}, "the folder says 'coding'"),
        ({"keep": "Node"}, '"keep" must be a list'),
        ({"keep": [1]}, '"keep" must be a list'),
    ],
)
def test_meta_problems(bank, change, expected):
    question = add_question(bank)
    edit_meta(question, **change)
    assert any(expected in problem for problem in meta_problems(question))


@pytest.mark.parametrize(
    ("text", "expected"), [("{", "not valid JSON"), ("[]", "must hold a JSON object"), (None, "missing")]
)
def test_unreadable_meta(bank, text, expected):
    question = add_question(bank)
    question.file("meta.json").unlink()
    if text is not None:
        question.file("meta.json").write_text(text)
    assert len(meta_problems(question)) == 1
    assert expected in meta_problems(question)[0]


def test_bad_folder_name(bank):
    question = add_question(bank, "C1_Bad")
    assert any("folder name" in problem for problem in meta_problems(question))


def test_keep_ignores_a_value_of_the_wrong_type(bank):
    question = add_question(bank)
    edit_meta(question, keep="Node")
    assert question.keep() == set()


def test_file_problems(bank):
    question = add_question(bank, solution_md="", question_md="TODO(practicebank)", ai_review_md="Look.\n")
    assert file_problems(question) == [
        "question.md still has a TODO(practicebank) marker",
        "solution.md is missing or empty",
        "ai_candidate.py is missing or empty",
        "ai_review_answers.md is missing or empty",
    ]
