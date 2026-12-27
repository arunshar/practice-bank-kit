"""The ``practicebank`` command line."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from practicebank import __version__, gates, index, review
from practicebank.bank import (
    DIFFICULTIES,
    KINDS,
    PLACEHOLDER,
    TARGETS,
    UNKNOWN,
    Bank,
    BankError,
    find_bank,
    find_banks,
)
from practicebank.blank import blank_for
from practicebank.runner import DEFAULT_TIMEOUT, run_target
from practicebank.scaffold import init_bank, new_question


def main(argv: Sequence[str] | None = None) -> int:
    """Run one command. Return 0 for success, 1 for a failed check and 2 for a usage error."""
    args = _parser().parse_args(argv)
    try:
        if args.all_banks:
            return _every_bank(args)
        return int(args.run(args))
    except BankError as exc:
        print(f"practicebank: {exc}", file=sys.stderr)
        return 2


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="practicebank", description="Test-driven practice banks.")
    parser.add_argument("--version", action="version", version=f"practicebank {__version__}")
    parser.add_argument(
        "--root",
        "--bank",
        dest="root",
        metavar="FOLDER",
        help="the bank to use, such as companies/google (default: search upward from here)",
    )
    parser.add_argument(
        "--all-banks",
        action="store_true",
        help="run blank, test, gates or index for the project's own bank and for every bank in companies/",
    )
    commands = parser.add_subparsers(required=True, metavar="COMMAND")

    init = commands.add_parser("init", help="create a new, empty bank")
    init.add_argument("folder", type=Path)
    init.add_argument("--flat", action="store_true", help="put coding/, design/ and ml/ next to a bank.json")
    init.add_argument("--name", default="", help="the name of a flat bank (default: the folder name)")
    init.set_defaults(run=_init)

    banks = commands.add_parser("banks", help="list the banks of this project")
    banks.add_argument("--json", action="store_true", help="print the folders as a JSON list")
    banks.set_defaults(run=_banks)

    new = commands.add_parser("new", help="add an unfinished question")
    new.add_argument("kind", choices=list(KINDS))
    new.add_argument("title")
    new.add_argument("--id", help="default: the next free id of this kind")
    new.add_argument("--slug", help="default: made from the title")
    new.add_argument("--topic", default=PLACEHOLDER)
    new.add_argument("--difficulty", choices=(*DIFFICULTIES, UNKNOWN), default="medium")
    new.add_argument("--minutes", type=_minutes, default=30, help=f'a whole number, or "{UNKNOWN}"')
    new.add_argument("--with-review", action="store_true", help="also add the files of a review drill")
    new.set_defaults(run=_new)

    blank = commands.add_parser("blank", help="generate exercise.py from solution.py")
    blank.add_argument("id", nargs="?", help="default: every coding question")
    blank.add_argument("--force", action="store_true", help="replace an exercise.py that you changed")
    blank.set_defaults(run=_blank)

    test = commands.add_parser("test", help="run the tests of one coding question, or of all of them")
    test.add_argument("id", nargs="?", help="default: every coding question")
    test.add_argument("--target", choices=list(TARGETS), default="exercise")
    test.add_argument("-q", "--quiet", action="store_true", help="print one line per question")
    test.add_argument("--timeout", type=_positive_float, default=DEFAULT_TIMEOUT, metavar="SECONDS")
    test.set_defaults(run=_test)

    gate = commands.add_parser("gates", help="check that every question is complete and testable")
    gate.add_argument("ids", nargs="*", metavar="id", help="default: the whole bank")
    gate.add_argument("--timeout", type=_positive_float, default=DEFAULT_TIMEOUT, metavar="SECONDS")
    gate.add_argument(
        "--jobs", type=_positive_int, help="questions to check at one time (default: one per processor)"
    )
    gate.set_defaults(run=_gates)

    idx = commands.add_parser("index", help="write INDEX.md from the meta.json files")
    idx.add_argument("--check", action="store_true", help="only report whether INDEX.md is current")
    idx.set_defaults(run=_index)

    rev = commands.add_parser("review", help="plan spaced repetition")
    actions = rev.add_subparsers(required=True, metavar="ACTION")
    due = actions.add_parser("due", help="list the questions to practice again")
    due.add_argument("--date", type=_day, default=None, help="default: today")
    due.add_argument("--all", action="store_true", help="also list questions that are due later")
    due.set_defaults(run=_review_due)
    log = actions.add_parser("log", help="record an attempt")
    log.add_argument("id")
    log.add_argument("result", choices=review.RESULTS)
    log.add_argument("--minutes", type=_positive_int)
    log.add_argument("--note", default="")
    log.add_argument("--date", type=_day, default=None, help="default: today")
    log.set_defaults(run=_review_log)
    return parser


def _positive_int(text: str) -> int:
    if not text.isascii() or not text.isdigit() or int(text) == 0:
        raise argparse.ArgumentTypeError(f"{text!r} is not a positive whole number")
    return int(text)


def _minutes(text: str) -> int | str:
    return UNKNOWN if text == UNKNOWN else _positive_int(text)


def _positive_float(text: str) -> float:
    try:
        value = float(text)
    except ValueError:
        value = 0.0
    if not 0 < value < float("inf"):
        raise argparse.ArgumentTypeError(f"{text!r} is not a positive number")
    return value


def _day(text: str) -> date:
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r} is not a date such as 2030-01-31") from None


def _relative(bank: Bank, path: Path) -> str:
    return path.relative_to(bank.root).as_posix()


_EVERY_BANK = ("_blank", "_test", "_gates", "_index")


def _every_bank(args: argparse.Namespace) -> int:
    """Run one command for each bank of the project, and fail when any bank fails."""
    if args.run.__name__ not in _EVERY_BANK:
        raise BankError("--all-banks works with blank, test, gates and index")
    banks = find_banks(args.root)
    base = banks[0].root if len(banks) == 1 else Path(*_common(banks))
    failed = []
    for bank in banks:
        label = bank.root.relative_to(base).as_posix() if bank.root != base else "."
        print(f"== {label}")
        args.root = str(bank.root)
        try:
            code = int(args.run(args))
        except BankError as exc:
            print(f"practicebank: {exc}")
            code = 2
        if code:
            failed.append(label)
    print(f"== {len(banks) - len(failed)} of {len(banks)} banks pass")
    if failed:
        print(f"== failed: {', '.join(failed)}")
    return 1 if failed else 0


def _common(banks: list[Bank]) -> tuple[str, ...]:
    """The parts of the path that every bank shares."""
    parts = [bank.root.parts for bank in banks]
    shared = 0
    while all(len(p) > shared and p[shared] == parts[0][shared] for p in parts):
        shared += 1
    return parts[0][:shared]


def _banks(args: argparse.Namespace) -> int:
    banks = find_banks(args.root)
    base = Path(*_common(banks)) if len(banks) > 1 else banks[0].root
    labels = [bank.root.relative_to(base).as_posix() if bank.root != base else "." for bank in banks]
    if args.json:
        print(json.dumps(labels))
        return 0
    for bank, label in zip(banks, labels):
        counts = ", ".join(f"{kind} {len(bank.questions(kind))}" for kind in KINDS)
        print(f"{label}  {bank.name or '-'}  ({counts})")
    return 0


def _init(args: argparse.Namespace) -> int:
    init_bank(args.folder, flat=args.flat, name=args.name)
    print(f"created an empty bank in {args.folder}")
    print(f'next: cd {args.folder} && practicebank new coding "Your first question"')
    return 0


def _new(args: argparse.Namespace) -> int:
    bank = find_bank(args.root)
    question = new_question(
        bank,
        args.kind,
        args.title,
        question_id=args.id,
        slug=args.slug,
        topic=args.topic,
        difficulty=args.difficulty,
        minutes=args.minutes,
        with_review=args.with_review,
    )
    print(f"created {_relative(bank, question.path)}")
    print(f"next: replace every {PLACEHOLDER} marker, then run: practicebank gates {question.id}")
    return 0


def _blank(args: argparse.Namespace) -> int:
    bank = find_bank(args.root)
    questions = [bank.get(args.id, "coding")] if args.id else bank.questions("coding")
    written, skipped = 0, []
    for question in questions:
        try:
            text = blank_for(question)
        except SyntaxError as exc:
            raise BankError(f"{question.path.name}: cannot read the Python files ({exc})") from None
        path = question.file("exercise.py")
        if path.exists() and not args.force and path.read_text(encoding="utf-8") != text:
            skipped.append(question.id)
            continue
        path.write_text(text, encoding="utf-8")
        written += 1
        if args.id:
            print(f"wrote {_relative(bank, path)}")
    if not args.id:
        print(f"wrote {written} blank exercise{'' if written == 1 else 's'}")
    if skipped:
        print(f"kept your changed exercise.py in: {', '.join(skipped)} (use --force to replace it)")
    return 1 if args.id and skipped else 0


def _test(args: argparse.Namespace) -> int:
    bank = find_bank(args.root)
    if args.id:
        question = bank.get(args.id, "coding")
        if args.target == "exercise" and not question.file("exercise.py").exists():
            raise BankError(f"{args.id} has no exercise.py yet. Run: practicebank blank {args.id}")
        questions = [question]
    else:
        questions = [q for q in bank.questions("coding") if q.file(TARGETS[args.target]).exists()]
        if not questions:
            raise BankError(f"no coding question has a file named {TARGETS[args.target]}")
    passed = 0
    for question in questions:
        outcome = run_target(question, args.target, args.timeout)
        if args.id and not args.quiet and outcome.status == "ran":
            print(outcome.output.rstrip())
        passed += outcome.passed
        print(f"{'PASS' if outcome.passed else 'FAIL'}  {question.path.name}  {outcome.summary()}")
    if not args.id:
        print(f"{passed} of {len(questions)} questions pass with the target {args.target}")
    return 0 if passed == len(questions) else 1


def _gates(args: argparse.Namespace) -> int:
    bank = find_bank(args.root)
    chosen = [bank.get(question_id) for question_id in args.ids] if args.ids else None
    report = gates.check(bank, chosen, args.timeout, args.jobs)
    for text in report.warnings:
        print(f"WARN  {text}")
    for text in report.problems:
        print(f"FAIL  {text}")
    print(
        f"checked: questions {report.questions}, solutions {report.solutions}, "
        f"blanks {report.blanks}, review candidates {report.candidates}"
    )
    print("all gates pass" if report.ok else f"problems found: {len(report.problems)}")
    return 0 if report.ok else 1


def _index(args: argparse.Namespace) -> int:
    bank = find_bank(args.root)
    text = index.render(bank)
    path = bank.root / "INDEX.md"
    if args.check:
        current = path.is_file() and path.read_text(encoding="utf-8") == text
        print("INDEX.md is current" if current else "INDEX.md is out of date. Run: practicebank index")
        return 0 if current else 1
    path.write_text(text, encoding="utf-8")
    print(f"wrote INDEX.md with {len(bank.questions())} questions")
    return 0


def _review_due(args: argparse.Namespace) -> int:
    bank = find_bank(args.root)
    today = args.date or date.today()
    titles = {q.id: q.path.name for q in bank.questions()}
    plan = [d for d in review.schedule(review.read_attempts(bank)) if d.question_id in titles]
    chosen = plan if args.all else [d for d in plan if d.day <= today]
    for item in chosen:
        print(f"{item.day}  {titles[item.question_id]}  (last result: {item.last_result})")
    if not chosen:
        later = f" The next review is on {plan[0].day}." if plan else " The review log is empty."
        print(f"nothing is due on {today}.{later}")
    return 0


def _review_log(args: argparse.Namespace) -> int:
    bank = find_bank(args.root)
    question = bank.get(args.id)
    day = args.date or date.today()
    review.add_attempt(bank, review.Attempt(day, question.id, args.result, args.minutes, args.note))
    planned = {d.question_id: d for d in review.schedule(review.read_attempts(bank))}
    print(f"logged {question.id} as {args.result}. The next review is on {planned[question.id].day}.")
    return 0
