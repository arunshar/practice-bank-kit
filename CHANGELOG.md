# Changelog

This file records the notable changes to the project. Version numbers follow semantic versioning.

## 0.1.0 (unreleased)

### Added

- The `practicebank` command has the subcommands `init`, `new`, `blank`, `test`, `gates`, `index` and `review`.
- The blank generator keeps signatures and input types, and it removes function bodies, comments and helpers.
- The gates check the metadata, the solutions, the blanks and the planted-bug candidates.
- The review log plans spaced repetition from a local CSV file.
- The `practice-bank` skill and the plugin files support use from Claude Code.
- The first questions are in `bank/`.
- A flat bank is a folder with a `bank.json` file. The `--bank` option, the `banks` command and the `--all-banks` option work with a project that holds many banks.
- `companies/` holds 25 flat banks, one per company, with 1,865 questions (1,428 coding, 372 system design and 65 machine learning). Each question restates an interview question that a candidate reported. The questions are unverified, and the README states their limits.
- `CONTRIBUTING.md` has separate origin rules for `bank/` and for `companies/`, and a "Removal request" issue template asks for a question to be removed or corrected.
- The optional dependency group `banks` installs numpy, which some company questions need. `make install-banks`, `make gates BANK=...`, `make gates-all`, `make index-all` and `make check-all` work with the company banks.
- The continuous integration runs the gates of each company bank as its own job.
- `meta.json` accepts `"unknown"` for `difficulty` and `minutes`, and it accepts an optional `mentions` count.
- The runner adds every `test_*.py` file of a question to the test run.
- `practicebank gates --jobs N` sets how many questions the gates check at one time. The default is one per processor.
- `.cursor/` holds rules and commands for Cursor, and `.vscode/tasks.json` holds editor tasks.

### Fixed

- The worker no longer stops when a test class has an attribute of its own named `test_case`.
- A failed comparison of two long lists no longer looks like an endless loop on Python 3.13 and earlier. The worker leaves out a line-by-line diff of more than 500 lines, and unittest still names the first element that differs.
- A test that starts a process pool now works, because the worker lets a new process import `solution` and the test modules by name.
