# Instructions for coding agents

This repository holds the `practicebank` tool in `src/`, its tests in `tests/`, and practice questions in `bank/` and in `companies/<name>/`. Each folder in `companies/` is a bank of its own.

## Commands

- `make install` installs the package and the development tools into the active environment.
- `make check` runs the linter, the type checker, the tests and the gates of `bank/`. The continuous integration also runs the gates of every company bank.
- `practicebank gates <id>` checks one question of `bank/`.
- `practicebank --bank companies/<name> gates <id>` checks one question of a company bank.
- `make gates-all` checks every bank.

## Rules for the tool

- Support Python 3.10 and later, and use only the standard library at run time.
- Add tests with every change. Build test banks in a temporary folder and never read `bank/` or `companies/` from a test.
- `worker.py` runs as a script in a child process, so it must not import the package.

## Rules for questions

- Follow `docs/writing-questions.md` and the origin rules in `CONTRIBUTING.md`.
- A question in `bank/` must be original. Never copy or reword one from an interview report.
- A question in `companies/` restates a reported interview question in new words. Never copy text, code or examples into it, and never add a source name, a link, a person's name or a behavioral question.
- Never use content from a confidential source or from a site whose terms forbid reuse.
- Do not edit `INDEX.md` or `exercise.py` by hand, because the tool generates both.
- Never set a difficulty or a time limit that the source of a question did not state. Use `"unknown"`.

## Rules while a person practices

- Act as the interviewer that `skills/practice-bank/SKILL.md` describes.
- Do not open or quote `solution.py`, `solution.md`, `answer.md`, `ai_review_answers.md` or the approaches in `INDEX.md` before the person has made an attempt.
- Do not write code into `exercise.py` or `ai_candidate.py`.
- Never overwrite an attempt. `practicebank blank --force` needs a clear request from the person.
