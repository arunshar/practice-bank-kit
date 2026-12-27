# Contributing

Contributions of questions, fixes and documentation are welcome.

## Where a question may come from

The repository has two kinds of banks, and each kind has its own rule. Neither rule has exceptions. A maintainer may ask how you made a question, and will close the pull request when the origin is unclear.

### Questions in `bank/` must be original

A pull request that adds a question to `bank/` confirms all of these points:

- You wrote the question, the solution, the tests and the examples yourself.
- The question teaches a standard idea from a textbook, a course or official documentation. You explain that idea in your own words.
- The question does not come from an interview report, a leaked exam, a private assessment or a confidential source. This also covers a reworded version.
- The question does not come from a site whose terms forbid reuse.
- The question does not name an employer as its source and does not claim that anyone asks it.
- You did not sign an agreement that forbids you to share the content.

A classic algorithm is common knowledge, so you may write a question about it. The story, the wording, the examples and the tests must be yours.

### Questions in `companies/` must be restated

A company bank holds questions that candidates reported from interviews. The existing questions follow the rule below, and a pull request that adds or changes one confirms all of these points:

- **Restate, never copy:** You state the question in your own words. You copy no text, example, code, test or picture from a report, a site, an assessment platform or a company document.
- **Your own answers:** You wrote the solution, the tests, the examples and the answer yourself.
- **No confidential material:** The question does not come from a leaked exam or from a company document. You did not sign an agreement that forbids you to share it.
- **No forbidden sources:** The question does not come from a site whose terms forbid reuse.
- **No source names:** The entry does not name the place where a report appeared, and it holds no link to it. It names no person and no user name.
- **No personal content:** The entry holds no behavioral question, no personal story and no fact about a candidate that could identify the person.
- **Marked gaps:** The entry says which details come from the report and which ones are your assumptions. A difficulty or a time limit that the report did not state is `"unknown"`.
- **Honest counts:** `mentions` counts only the reports that you read. Leave it out when you do not know it.
- **Coding, design and machine learning only:** Each question has the kind `coding`, `design` or `ml`.

The limits in the "Company banks" section of the README apply to every such question: it is unverified, it may be out of date, and the project is not affiliated with the company.

If you used an AI assistant, say so in the pull request. You are still responsible for the origin and the correctness of the text.

## Set up

```bash
python3 -m venv .venv
source .venv/bin/activate
make install
make check
```

`make check` runs the linter, the type checker, the tests and the gates of `bank/`. `make install-banks` adds numpy, and `make gates BANK=companies/<name>` then checks one company bank.

## Add a question

1. Run `practicebank new coding "Your title"`.
2. Follow [docs/writing-questions.md](docs/writing-questions.md).
3. Run `practicebank gates` and `practicebank index`. For a company bank, put `--bank companies/<name>` before the subcommand.
4. Commit the question folder and `INDEX.md`. Git ignores `exercise.py` and `reviews.csv`.

## Change the tool

- Add a test for every new behavior. Tests must build their own bank in a temporary folder, so they never depend on `bank/`.
- Keep line and branch coverage at 90% or more. `make test` fails below that level.
- Do not add a runtime dependency.
- Add a line to the Unreleased section of `CHANGELOG.md`.

## Write clearly

Use short, complete sentences and common words. Define a technical term the first time that you use it.

## License

You agree that your contribution is licensed under the Apache License 2.0, as section 5 of the license describes.
