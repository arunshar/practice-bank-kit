"""Tests of flat banks, of a project with many banks, and of the values that say "unknown"."""

from __future__ import annotations

import json
import sys

import pytest

from conftest import SOLUTION, TESTS, add_question, edit_meta
from practicebank import index
from practicebank.bank import Bank, BankError, find_bank, find_banks, meta_problems
from practicebank.blank import blank_for, find_mentions
from practicebank.cli import main
from practicebank.runner import run_target
from practicebank.scaffold import init_bank, new_question

EXTRA_TESTS = """\
import unittest

from solution import count_equal_pairs, pair_limit


class ExtraTest(unittest.TestCase):
    def test_limit(self):
        self.assertEqual(pair_limit(), 3)

    def test_one_value(self):
        self.assertEqual(count_equal_pairs([5]), 0)
"""
SOLUTION_WITH_LIMIT = SOLUTION + "\n\ndef pair_limit() -> int:\n    return 3\n"


@pytest.fixture(autouse=True)
def clean_modules():
    yield
    for name in ("solution", "test_solution", "test_extra"):
        sys.modules.pop(name, None)


@pytest.fixture
def project(tmp_path, monkeypatch):
    """A project with its own bank and with two flat banks in companies/."""
    monkeypatch.delenv("PRACTICEBANK_ROOT", raising=False)
    root = tmp_path / "project"
    init_bank(root)
    add_question(Bank(root))
    for slug, name in (("acme", "Acme Corp"), ("zeta", "")):
        made = init_bank(root / "companies" / slug, flat=True, name=name)
        add_question(made, f"{slug[0]}001_equal-pairs")
    monkeypatch.chdir(root)
    return root


def run(capsys, *args: str) -> tuple[int, str]:
    code = main(list(args))
    captured = capsys.readouterr()
    return code, captured.out + captured.err


def test_flat_bank_keeps_questions_next_to_the_marker(project):
    bank = find_bank(project / "companies" / "acme")
    assert bank.flat
    assert bank.name == "Acme Corp"
    assert bank.questions_dir == bank.root
    assert [q.id for q in bank.questions()] == ["a001"]
    assert not find_bank(project).flat
    assert find_bank(project).name == ""


def test_flat_bank_is_found_from_a_question_folder(project, monkeypatch):
    monkeypatch.chdir(project / "companies" / "acme" / "coding" / "a001_equal-pairs")
    assert find_bank().root == project / "companies" / "acme"


def test_classic_bank_wins_inside_its_own_bank_folder(project, monkeypatch):
    monkeypatch.chdir(project / "bank" / "coding")
    assert find_bank().root == project


def test_a_plain_name_finds_a_bank_in_companies(project, monkeypatch):
    monkeypatch.chdir(project / "bank")
    assert find_bank("acme").root == project / "companies" / "acme"
    with pytest.raises(BankError, match="is not a bank"):
        find_bank("nobody")
    with pytest.raises(BankError, match="is not a bank"):
        find_bank("companies/nobody")


def test_bank_name_survives_a_bad_marker(project):
    marker = project / "companies" / "acme" / "bank.json"
    marker.write_text("[1, 2]")
    assert Bank(marker.parent).name == ""
    marker.write_text("{not json")
    assert Bank(marker.parent).name == ""
    marker.write_text(json.dumps({"name": 7}))
    assert Bank(marker.parent).name == ""
    assert Bank(marker.parent).flat


def test_find_banks_lists_the_project_bank_first(project, monkeypatch, tmp_path):
    names = [bank.root.name for bank in find_banks()]
    assert names == ["project", "acme", "zeta"]
    monkeypatch.chdir(project / "companies" / "zeta" / "coding")
    assert [bank.root.name for bank in find_banks()] == ["project", "acme", "zeta"]
    assert len(find_banks(project / "companies" / "acme")) == 3
    with pytest.raises(BankError, match="no bank found"):
        find_banks(tmp_path)


def test_find_banks_accepts_a_project_with_only_company_banks(tmp_path):
    init_bank(tmp_path / "only" / "companies" / "acme", flat=True)
    (tmp_path / "only" / "companies" / "notes").mkdir()
    assert [bank.root.name for bank in find_banks(tmp_path / "only")] == ["acme"]


def test_unknown_difficulty_and_minutes_are_valid(bank):
    question = add_question(bank)
    edit_meta(question, difficulty="unknown", minutes="unknown", mentions=4)
    assert meta_problems(question) == []
    edit_meta(question, minutes="soon")
    assert any("minutes" in text for text in meta_problems(question))
    edit_meta(question, minutes=20, difficulty="tricky")
    assert any("difficulty" in text for text in meta_problems(question))


@pytest.mark.parametrize("value", [-1, 1.5, "3", True])
def test_mentions_must_be_a_whole_number(bank, value):
    question = add_question(bank)
    edit_meta(question, mentions=value)
    assert any("mentions" in text for text in meta_problems(question))


def test_every_test_file_runs(bank):
    question = add_question(bank, solution_py=SOLUTION_WITH_LIMIT, test_extra_py=EXTRA_TESTS)
    assert [path.name for path in question.test_files()] == ["test_solution.py", "test_extra.py"]
    assert run_target(question, "solution").summary() == "4/4 tests pass"


def test_a_broken_extra_test_file_is_reported(bank):
    question = add_question(bank, test_extra_py="import nothing_like_this\n")
    outcome = run_target(question, "solution")
    assert outcome.status == "tests_error"
    assert "a test file does not import" in outcome.summary()


def test_blank_keeps_names_that_only_an_extra_test_file_imports(bank):
    question = add_question(bank, solution_py=SOLUTION_WITH_LIMIT, test_extra_py=EXTRA_TESTS)
    text = blank_for(question)
    assert "def pair_limit" in text
    assert "return 3" not in text
    mentions = find_mentions([TESTS, EXTRA_TESTS], "")
    assert {"count_equal_pairs", "pair_limit"} <= mentions.names
    assert "pair_limit" not in find_mentions(TESTS, "").names


def test_index_of_a_flat_bank_links_from_its_own_folder(project):
    bank = find_bank(project / "companies" / "acme")
    question = bank.questions()[0]
    edit_meta(question, difficulty="unknown", minutes="unknown", mentions=8)
    text = index.render(bank)
    assert text.startswith("# Index: Acme Corp\n")
    assert "[a001](coding/a001_equal-pairs/question.md)" in text
    assert "| Id | Question | Topic | Difficulty | Minutes | Mentions | Review drill |" in text
    assert "| unknown | unknown | 8 |" in text
    assert text.index("Count each value") > text.index("<details>")


def test_index_of_a_classic_bank_is_unchanged(project):
    text = index.render(find_bank(project))
    assert text.startswith("# Index\n")
    assert "[c001](bank/coding/c001_equal-pairs/question.md)" in text
    assert "Mentions" not in text


def test_bank_option_selects_a_bank(project, capsys):
    code, out = run(capsys, "--bank", "companies/acme", "gates", "a001")
    assert (code, "all gates pass" in out) == (0, True)
    code, out = run(capsys, "--bank", "acme", "blank", "a001")
    assert code == 0
    assert "wrote coding/a001_equal-pairs/exercise.py" in out
    code, out = run(capsys, "--root", "companies/zeta", "test", "z001", "--target", "solution", "--quiet")
    assert (code, "PASS" in out) == (0, True)
    code, out = run(capsys, "--bank", "companies/acme", "index")
    assert code == 0
    assert (project / "companies" / "acme" / "INDEX.md").is_file()


def test_review_log_stays_inside_the_bank(project, capsys):
    assert run(capsys, "--bank", "acme", "review", "log", "a001", "solved", "--date", "2030-01-01")[0] == 0
    assert (project / "companies" / "acme" / "reviews.csv").is_file()
    assert not (project / "reviews.csv").exists()


def test_banks_command_lists_every_bank(project, capsys):
    code, out = run(capsys, "banks")
    assert code == 0
    lines = out.splitlines()
    assert lines[0].startswith(".  -  (coding 1")
    assert lines[1].startswith("companies/acme  Acme Corp  (coding 1, design 0, ml 0)")
    code, out = run(capsys, "banks", "--json")
    assert json.loads(out) == [".", "companies/acme", "companies/zeta"]
    code, out = run(capsys, "--bank", "companies/acme", "banks", "--json")
    assert json.loads(out) == [".", "companies/acme", "companies/zeta"]


def test_banks_command_with_one_bank(bank, capsys):
    code, out = run(capsys, "banks", "--json")
    assert (code, json.loads(out)) == (0, ["."])


def test_all_banks_runs_each_bank(project, capsys):
    code, out = run(capsys, "--all-banks", "gates")
    assert code == 0
    assert out.count("all gates pass") == 3
    assert "== companies/zeta" in out
    assert "== 3 of 3 banks pass" in out
    assert run(capsys, "--all-banks", "index")[0] == 0
    assert (project / "companies" / "zeta" / "INDEX.md").is_file()
    assert run(capsys, "--all-banks", "index", "--check")[0] == 0
    assert run(capsys, "--all-banks", "test", "--target", "solution")[0] == 0
    assert run(capsys, "--all-banks", "blank")[0] == 0


def test_all_banks_reports_the_bank_that_fails(project, capsys):
    broken = find_bank(project / "companies" / "zeta").questions()[0]
    broken.file("solution.py").write_text("def count_equal_pairs(values):\n    return -1\n")
    code, out = run(capsys, "--all-banks", "gates")
    assert code == 1
    assert "== 2 of 3 banks pass" in out
    assert "== failed: companies/zeta" in out
    # A bank whose index cannot be written counts as a failed bank, and the others still run.
    edit_meta(broken, difficulty="tricky")
    code, out = run(capsys, "--all-banks", "index")
    assert code == 1
    assert "practicebank: z001_equal-pairs" in out
    assert (project / "companies" / "acme" / "INDEX.md").is_file()


def test_all_banks_refuses_other_commands(project, capsys):
    code, out = run(capsys, "--all-banks", "review", "due")
    assert code == 2
    assert "--all-banks works with" in out


def test_all_banks_with_a_single_bank(bank, capsys):
    add_question(bank)
    code, out = run(capsys, "--all-banks", "gates")
    assert code == 0
    assert "== ." in out


def test_init_flat_and_new_question_with_unknown_values(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("PRACTICEBANK_ROOT", raising=False)
    monkeypatch.chdir(tmp_path)
    assert run(capsys, "init", "flatbank", "--flat", "--name", "Flat Bank")[0] == 0
    assert json.loads((tmp_path / "flatbank" / "bank.json").read_text()) == {"name": "Flat Bank"}
    monkeypatch.chdir(tmp_path / "flatbank")
    code, out = run(capsys, "new", "design", "Queue", "--difficulty", "unknown", "--minutes", "unknown")
    assert code == 0
    assert "created design/d001_queue" in out
    meta = json.loads((tmp_path / "flatbank" / "design" / "d001_queue" / "meta.json").read_text())
    assert (meta["difficulty"], meta["minutes"]) == ("unknown", "unknown")
    with pytest.raises(SystemExit):
        main(["new", "design", "Other", "--minutes", "later"])


def test_flat_bank_takes_its_folder_name_by_default(tmp_path):
    made = init_bank(tmp_path / "plain", flat=True)
    assert made.name == "plain"
    assert new_question(made, "ml", "A question").path.parent == made.root / "ml"


def test_gates_accepts_a_number_of_jobs(project, capsys):
    code, out = run(capsys, "--bank", "acme", "gates", "--jobs", "1")
    assert (code, "all gates pass" in out) == (0, True)
    with pytest.raises(SystemExit):
        main(["gates", "--jobs", "0"])
