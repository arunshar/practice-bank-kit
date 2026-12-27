# Architecture

The `practicebank` package is a small command line tool with no runtime dependencies. The files on disk are the only state. There is no database, no server and no configuration file.

## Layout of a bank

A bank is a project folder that holds a `bank/` folder with one subfolder per kind of question.

```text
my-bank/
  bank/
    coding/<id>_<slug>/    meta.json, question.md, solution.md, solution.py, test_solution.py
                           optional drill: ai_candidate.py, ai_review.md, ai_review_answers.md
                           generated: exercise.py (git ignores it)
    design/<id>_<slug>/    meta.json, question.md, answer.md
    ml/<id>_<slug>/        meta.json, question.md, answer.md
  INDEX.md                 generated from the meta.json files
  reviews.csv              your review log (git ignores it)
```

The tool finds the bank by searching upward from the current folder. The `--bank` option and the `PRACTICEBANK_ROOT` environment variable name a bank directly. `--root` is an older name for `--bank`.

### Flat banks and projects with many banks

A second layout leaves out the `bank/` level. A folder with a `bank.json` file is a flat bank, and its `coding/`, `design/` and `ml/` folders sit next to that file. The file holds one object, and its optional `name` appears in the title of the index.

```text
companies/
  google/
    bank.json              {"name": "Google"}
    coding/<id>_<slug>/    the same files as in the classic layout
    design/<id>_<slug>/
    ml/<id>_<slug>/
    INDEX.md
    reviews.csv            your review log for this bank (git ignores it)
```

A project can hold its own bank and any number of flat banks in `companies/`. Each bank has its own ids, its own index and its own review log.

- `practicebank --bank companies/google test g001` names the bank. A plain name such as `--bank google` also works when a parent folder holds `companies/google`.
- A command that runs inside `companies/google` finds that bank, because the search stops at the first folder that is a bank.
- `practicebank banks` lists the banks of the project, and `--json` prints their folders as a JSON list.
- `practicebank --all-banks gates` runs `gates` for each bank in turn and fails when any bank fails. The option also works with `blank`, `test` and `index`.

## Modules

| Module | Responsibility |
|---|---|
| `bank.py` | It finds the bank and its questions, and it validates `meta.json` and the file list. |
| `blank.py` | It turns `solution.py` into a blank exercise. |
| `runner.py` | It starts a child process for each test run and applies the time limit. |
| `worker.py` | It runs inside the child process, loads the target as the module `solution`, and runs the tests. |
| `gates.py` | It combines the checks that every question must pass. |
| `index.py` | It renders `INDEX.md`. |
| `review.py` | It reads and writes the review log and computes due dates. |
| `scaffold.py` | It creates new banks and new question folders. |
| `cli.py` | It parses the arguments and prints the results. |

## Test targets

Every test file imports names with `from solution import ...`. The worker decides which file answers to that module name.

A question may have more test files next to `test_solution.py`. The runner adds every file named `test_*.py` in the question folder to the same run, and the blank generator reads the names that each of them imports.

| Target | File | Expected result |
|---|---|---|
| `solution` | `solution.py` | Every test passes. |
| `exercise` | `exercise.py` | At least one test fails until you solve it. |
| `candidate` | `ai_candidate.py` | At least one test fails until you fix the planted bugs. |

The worker never puts the question folder on `sys.path`. A broken exercise therefore reports its own import error, and it can never pass because Python picked up `solution.py` by accident. For the same reason, a solution cannot import another file from its folder.

Some tests start a process pool, and a new process imports modules by name. During a run, the worker therefore adds a temporary folder to `sys.path`. That folder holds a link named `solution.py` that points to the target, and one link per test file.

Each run uses its own process with a time limit of 60 seconds, so an endless loop in one file cannot stop the whole run. A child process is not a security sandbox. Run only the banks that you trust.

## The blank generator

The generator parses `solution.py` into a syntax tree. It never runs the file.

1. It collects the names that the reader already knows. These are the names that the tests import, the attributes that the tests read, and the names in code spans of `question.md`.
2. It replaces every function body with `raise NotImplementedError("write this")`.
3. It keeps simple input types complete. A dataclass, an enum, an exception or a class whose constructor only stores its arguments counts as an input type.
4. It drops methods that the reader does not know about, except double-underscore methods. It also drops base classes and decorators that could name the technique.
5. It keeps the known names and whatever their signatures need, and it drops all other definitions and unused imports.

The generator never keeps a docstring or a comment, because either one could describe the approach. The exception is code that `meta.json` lists under `keep`, which stays as it is apart from comments.

## The gates

`practicebank gates` checks the first two conditions for every question and the other four for coding questions:

1. `meta.json` has every required key and agrees with the folder name. A difficulty or a time limit may be `"unknown"`.
2. Every required file exists, has text in it and holds no placeholder marker.
3. `solution.py` passes every test.
4. A fresh blank imports and fails at least one test.
5. The blank shows no helper name that the tests and the question leave out.
6. `ai_candidate.py`, when it exists, imports and fails at least one test.

The gates generate the blank in a temporary folder, so your saved attempts do not affect the result. The gates also print a warning when `ai_review.md` seems to give a number of bugs. Warnings do not fail the run.

## The review schedule

The log holds one row per attempt with a date, an id, a result, the minutes and a note. The tool computes every due date from the log.

| Result | Meaning | Effect |
|---|---|---|
| `solved` | You solved it in time without strong hints. | The question moves up one step. |
| `slow` | You solved it late or with strong hints. | The question stays on its step. |
| `missed` | You did not solve it. | The question returns to the first step. |

The steps are 1, 3, 7, 14, 30 and 60 days. This is a simple fixed ladder that is easy to read and to change. It does not model your memory.
