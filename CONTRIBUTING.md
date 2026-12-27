# Contributing

Contributions of questions, fixes and documentation are welcome.

## Questions must be original

This rule has no exceptions. A pull request that adds a question confirms all of these points:

- You wrote the question, the solution, the tests and the examples yourself.
- The question teaches a standard idea from a textbook, a course or official documentation. You explain that idea in your own words.
- The question does not come from an interview report, a leaked exam, a private assessment or a confidential source. This also covers a reworded version.
- The question does not come from a site whose terms forbid reuse.
- The question does not name an employer as its source and does not claim that anyone asks it.
- You did not sign an agreement that forbids you to share the content.

A classic algorithm is common knowledge, so you may write a question about it. The story, the wording, the examples and the tests must be yours. A maintainer may ask how you made a question, and will close the pull request when the origin is unclear.

If you used an AI assistant, say so in the pull request. You are still responsible for the origin and the correctness of the text.

## Set up

```bash
python3 -m venv .venv
source .venv/bin/activate
make install
make check
```

`make check` runs the linter, the type checker, the tests and the gates.

## Add a question

1. Run `practicebank new coding "Your title"`.
2. Follow [docs/writing-questions.md](docs/writing-questions.md).
3. Run `practicebank gates` and `practicebank index`.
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
