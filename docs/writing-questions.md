# Writing questions

Every question must be written in your own words, with your own solution and tests. A question for `bank/` must be original, and a question for `companies/` must restate a reported interview question without copied text. Read the origin rules in [CONTRIBUTING.md](../CONTRIBUTING.md) before you start.

## Start from the scaffold

```bash
practicebank new coding "Merge busy intervals" --topic intervals --difficulty easy --minutes 20
```

The command creates a folder whose files hold `TODO(practicebank)` markers. The gates fail until you replace every marker.

## meta.json

```json
{
  "id": "c001",
  "slug": "merge-busy-intervals",
  "kind": "coding",
  "title": "Merge busy intervals",
  "topic": "intervals",
  "difficulty": "easy",
  "minutes": 20,
  "one_line": "Sort by start, then extend or append."
}
```

- `id` and `slug` must match the folder name, which is `<id>_<slug>`.
- `kind` is `coding`, `design` or `ml`, and it must match the parent folder.
- `difficulty` is `easy`, `medium` or `hard`. Use `"unknown"` when you do not know it. `minutes` also accepts `"unknown"`. Never guess either value for a question that you did not write.
- `mentions` is optional. It is a whole number that counts the collected reports that named the question, and the index shows it in its own column. It does not measure how often anyone asks the question.
- `one_line` gives the approach in one line. It appears only in the closed section of `INDEX.md`.
- `keep` is optional. It lists names from `solution.py` that the blank exercise must show complete.

## question.md

Start the file with a `# Title` line. State the problem, the interface, one example, the input limits and the behavior in edge cases. Put every public name in backticks, because the blank generator keeps the names that it finds in code spans.

Do not name the technique. A reader who sees "use a heap" has lost the main part of the exercise.

## solution.py

- Use Python 3.10 or later and only the standard library.
- Keep the whole solution in one file, because the runner does not load other files from the folder.
- Name helpers with a leading underscore and keep them out of public signatures.
- Do not call a helper from a dataclass method such as `__post_init__`. The blank keeps that method complete, so the reader would see the helper.

## test_solution.py

Use `unittest`, and import the names under test with `from solution import ...`. Cover the example, the edge cases, bad input and one input that is large enough to stop a slow approach. Use a fixed seed for random inputs. A slow comparison function in the test file is a good way to check random cases.

You may add more test files, such as `test_random_cases.py`. The tool runs every file named `test_*.py` in the folder.

Do not call the solution while the test file is being imported. A blank would then fail before any test starts. Call it inside a test method.

## When to use keep

Some questions give the reader a finished tool, such as a tree builder that the tests use. List that name in `keep`:

```json
"keep": ["build_tree"]
```

The blank then shows `build_tree` and everything that it uses. Never list part of the answer.

## Design and machine learning questions

These questions have a `question.md` and an `answer.md`. A good answer states its assumptions, shows the arithmetic behind each estimate, compares at least two options, and says when it would fail.

## Check your work

```bash
practicebank gates c001
practicebank blank c001
practicebank index
```

Read the generated `exercise.py` yourself. The gates find helper names, but they cannot tell that a public name such as `solve_with_heap` gives the answer away.
