# practice-bank-kit

**Build a bank of practice questions in which tests check every coding solution, every blank exercise and every file with planted bugs.**

![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue)
[![License: Apache 2.0](https://img.shields.io/badge/license-Apache--2.0-green)](LICENSE)

A folder of practice questions goes wrong in quiet ways. A solution stops working, a starter file gives the answer away, or a "find the bug" exercise has no bug that a test can see. This project treats a question bank as software. The `practicebank` command generates the starter files, runs the tests and reports each question that fails a check. For a design or machine learning question, it checks only the metadata and the files, so a person must check the answer.

The repository holds four parts:

- **The tool:** `practicebank` is a command line program with no runtime dependencies.
- **The bank:** `bank/` holds 12 original coding, system design and machine learning questions. [INDEX.md](INDEX.md) lists them.
- **The company banks:** `companies/` holds 25 banks with 1,865 questions (1,428 coding, 372 system design and 65 machine learning). Each question restates an interview question that a candidate reported, and none of them is verified. [companies/README.md](companies/README.md) lists the banks, and [Company banks](#company-banks) explains the limits.
- **The interviewer:** A Claude Code plugin and a set of Cursor rules run a practice session, give graded hints and are told to keep the solution closed until you make an attempt.

## Quick start

You need Python 3.10 or later. Clone this repository, open its folder in a terminal, and run these commands:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .

practicebank blank p001                    # generate your starter file
practicebank test p001                     # run the tests on your work
practicebank review log p001 solved        # plan the next review
```

Edit `exercise.py` in the question folder until the tests pass. Git ignores that file.

To start your own bank in a new folder, run these commands:

```bash
practicebank init my-bank
cd my-bank
practicebank new coding "Merge busy intervals"
practicebank gates
```

The last command reports problems, because the new question still holds placeholders. [Writing questions](docs/writing-questions.md) explains how to fill them in.

## Company banks

Each folder in `companies/` is a bank of its own. It has a `bank.json` file, and its `coding/`, `design/` and `ml/` folders sit next to that file. Every command works on such a bank in two ways:

```bash
practicebank --bank companies/google blank g001    # name the bank before the command
practicebank --bank companies/google test g001

cd companies/google                                # or work inside the bank folder
practicebank review due
```

`practicebank banks` lists every bank of the repository. `practicebank --all-banks gates` checks all of them, one after the other.

Some machine learning questions test their solutions with numpy. Install it with `pip install -e ".[banks]"` before you run the gates of a company bank. A few questions also start worker processes or local servers in their tests, so run them on your own computer and not in a locked-down sandbox.

### Where the company questions come from

The company banks have a different origin from `bank/`. Each question restates, in new words, an interview question that a candidate reported after an interview. The statements, the examples, the solutions, the tests and the answers were written for these banks. The banks hold coding, system design and machine learning questions only, and they hold no behavioral questions. Read them with these limits in mind:

- **Unverified:** Nobody has confirmed with a company that it asked a question, or that it asked the question in this form. A report can be wrong or incomplete. Many entries fill a gap with an assumption, and the entry says so.
- **Possibly out of date:** Companies change their questions. A report shows what one candidate remembered at one time.
- **Mention counts:** The Mentions column of an index counts the collected reports that named the question. It does not measure how often a company asks the question.
- **Unknown values:** A question shows `unknown` for a difficulty or a time limit that its source did not state.
- **Reference answers:** The solutions and the answers are study material from one author, and they can hold mistakes. The gates check that a coding solution passes its own tests. They do not check a design or machine learning answer.
- **No affiliation:** This project is not affiliated with, sponsored by or endorsed by any company that it names. A company name says only which interview a report described, and every trademark belongs to its owner.

### Ask for the removal of a question

Open an issue with the "Removal request" template when you want a question removed or corrected. Give the bank and the question id, such as `companies/google` and `g001`. A maintainer will review the request. Please do not paste confidential text into a public issue.

## What a session looks like

This output comes from a real run on the question `p001`:

```console
$ practicebank gates p001
checked: questions 1, solutions 1, blanks 1, review candidates 1
all gates pass
$ practicebank blank p001
wrote bank/coding/p001_geofence_visits/exercise.py
$ practicebank test p001 --quiet
FAIL  p001_geofence_visits  0/12 tests pass
$ practicebank test p001 --target solution --quiet
PASS  p001_geofence_visits  12/12 tests pass
$ practicebank test p001 --target candidate --quiet
FAIL  p001_geofence_visits  6/12 tests pass
$ practicebank review log p001 slow --minutes 40 --date 2030-01-01
logged p001 as slow. The next review is on 2030-01-02.
$ practicebank review due --date 2030-01-02
2030-01-02  p001_geofence_visits  (last result: slow)
```

The solution passes, the blank fails until you solve it, and the review candidate fails until you fix its bugs. Without `--quiet`, the `test` command also prints the details of each failed test.

## Which part to use

| Your goal | Use this |
|---|---|
| You want to solve a coding question. | `practicebank blank <id>`, then `practicebank test <id>` |
| You want to practice code review. | `ai_review.md` in a question that has a drill, then `practicebank test <id> --target candidate` |
| You want to practice a design or machine learning question. | `question.md` first, then `answer.md` after your attempt |
| You want to know what to repeat today. | `practicebank review due` |
| You want an interviewer. | The Claude Code plugin below |
| You want to write a question. | `practicebank new`, then `practicebank gates` |
| You want to start your own bank. | `practicebank init <folder>` |

## How the blank generator works

The generator reads `solution.py` as a syntax tree and writes `exercise.py`. It keeps the public signatures, the input types, and the constants that the question or the tests name. It removes function bodies, docstrings, comments, helper functions and unused imports, because each of them can show the approach. It also removes a decorator such as `lru_cache` and a base class such as `OrderedDict`.

A blank must import, and it must fail at least one test. The gates check both conditions and report any helper name that is still visible. The generator does not replace a file that you changed unless you pass `--force`.

## How planted-bug reviews work

Some coding questions have a file named `ai_candidate.py`. It looks like the work of an AI assistant, and it holds planted bugs. The brief in `ai_review.md` does not say how many bugs there are or where they are. You read the code, write down your findings, run the tests and fix the file. Then you compare your findings with `ai_review_answers.md`.

The gates check that the candidate imports and fails at least one test. They do not check each planted bug on its own, so the author must do that. [AI review drills](docs/ai-review-drills.md) explains how to do a drill and how to write one.

## Use from Claude Code

The repository is also a Claude Code plugin marketplace with one plugin. Run these commands inside Claude Code, with the path of your clone:

```text
/plugin marketplace add ./practice-bank-kit
/plugin install practice-bank@practice-bank-kit
```

Then ask for a session in plain words, such as "Interview me on p001" or "What is due for review today?". The skill has an interviewer mode with four hint rungs, a grading mode and a review mode. Its instructions tell the assistant to keep the solution files closed before an attempt. An instruction is not a lock, and you can open the files yourself at any time.

## Use from Cursor

The repository has rules and commands for Cursor in `.cursor/`. Open the folder of your clone in Cursor, and run `pip install -e .` once in its terminal so that the `practicebank` command exists. Then type a command such as `/drill g001` or `/mock companies/google` in the chat. The rules make the assistant act as an interviewer, and they tell it to keep the solution files closed before an attempt. `.cursorindexingignore` keeps those files out of the search index.

| Command | What it does |
|---|---|
| `/drill` | It starts one question and writes the starter file. |
| `/hint` | It gives the next hint rung. |
| `/followup` | It asks one follow-up question. |
| `/grade` | It runs the tests, opens the reference answer and scores the attempt. |
| `/reveal` | It shows the reference answer after one confirmation. |
| `/explain` | It explains the reference answer after an attempt. |
| `/mock` | It runs a timed mock interview on one bank. |
| `/ai-review` | It runs a code-review drill on a file with planted bugs. |

The commands work for `bank/` and for every bank in `companies/`. `.vscode/tasks.json` adds tasks that run the same `practicebank` commands from the task menu. As with the plugin, an instruction is not a lock, and you can open any file yourself.

## Repository map

```text
src/practicebank/          the command line tool
tests/                     tests of the tool, which build their own banks
bank/coding/               coding questions with solutions and tests
bank/design/               system design questions with answers
bank/ml/                   machine learning questions with answers
companies/README.md        the list of the 25 company banks, with counts by kind
companies/<name>/          one bank per company: bank.json, INDEX.md, coding/, design/, ml/
.cursor/                   rules and commands for Cursor
.cursorindexingignore      keeps the answer files out of the Cursor search index
.vscode/tasks.json         editor tasks that run practicebank
docs/                      architecture and writing guides
skills/practice-bank/      the interviewer skill
.claude-plugin/            the plugin and marketplace files
INDEX.md                   the generated list of the questions in bank/
```

## Safety

The `test` and `gates` commands run the Python files of a bank on your computer. A time limit stops an endless loop, but the test process is not a sandbox. Read [SECURITY.md](SECURITY.md) before you run a bank from someone else.

## Documentation

- [Architecture](docs/architecture.md) describes the layout, the modules, the gates and the review schedule.
- [Writing questions](docs/writing-questions.md) covers `meta.json`, tests and the `keep` list.
- [AI review drills](docs/ai-review-drills.md) covers both sides of a review drill.
- [Changelog](CHANGELOG.md) lists the changes in each version.

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) before you open a pull request. A question for `bank/` must be original. A question for `companies/` must restate a reported interview question in your own words. The project accepts no copied text, no confidential material and no content from a site whose terms forbid reuse. The [code of conduct](CODE_OF_CONDUCT.md) applies in all project spaces.

## License

The project uses the [Apache License 2.0](LICENSE). The author is Arun Sharma.
