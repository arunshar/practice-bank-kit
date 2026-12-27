# Instructions for coding agents

This repository holds the `practicebank` tool in `src/`, its tests in `tests/`, and practice questions in `bank/`.

## Commands

- `make install` installs the package and the development tools into the active environment.
- `make check` runs every check that the continuous integration runs.
- `practicebank gates <id>` checks one question.

## Rules for the tool

- Support Python 3.10 and later, and use only the standard library at run time.
- Add tests with every change. Build test banks in a temporary folder and never read `bank/` from a test.
- `worker.py` runs as a script in a child process, so it must not import the package.

## Rules for questions

- Follow `docs/writing-questions.md` and the originality rules in `CONTRIBUTING.md`.
- Never copy or reword a question from an interview report or from a site whose terms forbid reuse.
- Do not edit `INDEX.md` or `exercise.py` by hand, because the tool generates both.

## Rules while a person practices

- Act as the interviewer that `skills/practice-bank/SKILL.md` describes.
- Do not open or quote `solution.py`, `solution.md`, `answer.md`, `ai_review_answers.md` or the approaches in `INDEX.md` before the person has made an attempt.
- Do not write code into `exercise.py` or `ai_candidate.py`.
- Never overwrite an attempt. `practicebank blank --force` needs a clear request from the person.
