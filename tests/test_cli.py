"""End-to-end tests of the command line."""

from __future__ import annotations

import json
import subprocess
import sys

import pytest

from conftest import CANDIDATE, SOLUTION, TESTS, add_question, edit_meta
from practicebank.cli import main


def run(capsys, *args: str) -> tuple[int, str]:
    code = main(list(args))
    captured = capsys.readouterr()
    return code, captured.out + captured.err


def test_whole_workflow(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv("PRACTICEBANK_ROOT", raising=False)
    monkeypatch.chdir(tmp_path)
    assert run(capsys, "init", "demo")[0] == 0
    monkeypatch.chdir(tmp_path / "demo")
    assert run(capsys, "gates")[0] == 0

    code, out = run(capsys, "new", "coding", "Equal Pairs!", "--topic", "hashing", "--with-review")
    assert code == 0
    assert "bank/coding/c001_equal-pairs" in out
    code, out = run(capsys, "gates", "c001")
    assert code == 1
    assert "TODO(practicebank)" in out

    folder = tmp_path / "demo" / "bank" / "coding" / "c001_equal-pairs"
    for name, text in {
        "question.md": "# Equal pairs\n\nWrite `count_equal_pairs`.\n",
        "solution.md": "Count.\n",
        "solution.py": SOLUTION,
        "test_solution.py": TESTS,
        "ai_candidate.py": CANDIDATE,
        "ai_review.md": "Review this code.\n",
        "ai_review_answers.md": "It only compares neighbors.\n",
    }.items():
        (folder / name).write_text(text)
    meta = json.loads((folder / "meta.json").read_text())
    (folder / "meta.json").write_text(json.dumps(meta | {"one_line": "Count | add."}))
    code, out = run(capsys, "gates")
    assert code == 0, out
    assert "all gates pass" in out

    assert "has no exercise.py yet" in run(capsys, "test", "c001")[1]
    assert run(capsys, "blank", "c001")[0] == 0
    code, out = run(capsys, "test", "c001")
    assert code == 1
    assert "NotImplementedError" in out
    assert "FAIL  c001_equal-pairs  0/2 tests pass" in out
    assert run(capsys, "test", "c001", "-q")[1] == "FAIL  c001_equal-pairs  0/2 tests pass\n"
    (folder / "exercise.py").write_text(SOLUTION)
    assert run(capsys, "test", "c001")[0] == 0
    assert run(capsys, "test", "c001", "--target", "candidate")[0] == 1

    assert run(capsys, "index", "--check")[0] == 1
    assert run(capsys, "index")[0] == 0
    assert run(capsys, "index", "--check")[0] == 0
    index = (tmp_path / "demo" / "INDEX.md").read_text()
    assert "[c001](bank/coding/c001_equal-pairs/question.md)" in index
    assert index.index("<details>") < index.index("Count \\| add.")

    assert "log is empty" in run(capsys, "review", "due")[1]
    code, out = run(capsys, "review", "log", "c001", "solved", "--minutes", "12", "--date", "2030-01-01")
    assert "2030-01-02" in out
    assert "The next review is on 2030-01-02" in run(capsys, "review", "due", "--date", "2030-01-01")[1]
    assert "c001_equal-pairs" in run(capsys, "review", "due", "--date", "2030-01-02")[1]
    assert "c001_equal-pairs" in run(capsys, "review", "due", "--date", "2030-01-01", "--all")[1]


def test_blank_protects_your_work(bank, capsys):
    question = add_question(bank)
    add_question(bank, "c002_other")
    question.file("exercise.py").write_text("my attempt\n")
    code, out = run(capsys, "blank", "c001")
    assert code == 1
    assert "kept your changed exercise.py in: c001" in out
    code, out = run(capsys, "blank")
    assert code == 0
    assert "wrote 1 blank exercise\n" in out
    assert question.read("exercise.py") == "my attempt\n"
    assert run(capsys, "blank", "c001", "--force")[0] == 0
    assert "NotImplementedError" in question.read("exercise.py")


def test_test_without_an_id_runs_every_question(bank, capsys):
    add_question(bank)
    add_question(bank, "c002_other", solution_py=CANDIDATE)
    code, out = run(capsys, "test", "--target", "solution")
    assert code == 1
    assert "1 of 2 questions pass with the target solution" in out
    code, out = run(capsys, "test", "--target", "candidate")
    assert code == 2
    assert "no coding question has a file named ai_candidate.py" in out


def test_user_errors_have_no_traceback(bank, capsys):
    question = add_question(bank)
    assert run(capsys, "test", "c999") == (2, "practicebank: no coding question has the id 'c999'\n")
    edit_meta(question, minutes=-1)
    assert run(capsys, "index")[0] == 2
    question.file("solution.py").write_text("def (")
    code, out = run(capsys, "blank", "c001")
    assert code == 2
    assert "cannot read the Python files" in out


def test_init_and_new_refuse_bad_input(bank, capsys):
    assert "not an empty folder" in run(capsys, "init", str(bank.root))[1]
    add_question(bank, "x07_first")
    assert "x08_next-one" in run(capsys, "new", "coding", "Next one")[1]
    assert "d001_a-design" in run(capsys, "new", "design", "A design")[1]
    assert "already in use" in run(capsys, "new", "ml", "T", "--id", "d001")[1]
    assert "must be lowercase letters" in run(capsys, "new", "ml", "T", "--id", "1")[1]
    assert "the slug" in run(capsys, "new", "ml", "???")[1]
    assert "review drill" in run(capsys, "new", "ml", "T", "--with-review")[1]


@pytest.mark.parametrize(
    "args",
    [
        ("new", "ml", "T", "--minutes", "0"),
        ("gates", "--timeout", "x"),
        ("gates", "--timeout", "-1"),
        ("review", "due", "--date", "soon"),
    ],
)
def test_bad_options_explain_the_format(args, capsys):
    with pytest.raises(SystemExit):
        main(list(args))
    assert "is not a" in capsys.readouterr().err


def test_gates_print_warnings(bank, capsys):
    review = {"ai_review_md": "It has 2 bugs.\n", "ai_review_answers_md": "x\n"}
    add_question(bank, ai_candidate_py=CANDIDATE, **review)
    code, out = run(capsys, "gates")
    assert code == 0
    assert "WARN  c001_equal-pairs" in out


def test_module_entry_point():
    done = subprocess.run([sys.executable, "-m", "practicebank", "--version"], capture_output=True, text=True)
    assert done.returncode == 0
    assert done.stdout.startswith("practicebank ")
