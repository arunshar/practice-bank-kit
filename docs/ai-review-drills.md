# AI review drills

AI assistants write code that looks right and is sometimes wrong. A review drill trains you to find the faults. The reader gets a plausible file with planted bugs, a short brief and a time limit.

## The three files

| File | What it holds |
|---|---|
| `ai_candidate.py` | It holds the code under review, with planted bugs. |
| `ai_review.md` | It holds the brief. The brief gives no bug count and no location. |
| `ai_review_answers.md` | It lists each bug, an input that shows it, and the fix. |

`practicebank new coding "Title" --with-review` creates all three files with placeholders.

## Do a drill

1. Read `question.md` and `ai_review.md`. Do not open the answers.
2. Read `ai_candidate.py` for ten minutes before you run anything. Write down each suspected bug with an input that would show it.
3. Run `practicebank test <id> --target candidate` and compare the failures with your list.
4. Fix the file and run the tests again.
5. Open `ai_review_answers.md` and count the bugs that you found, the bugs that you missed and the false alarms.
6. Restore the file with `git restore`, so that you can repeat the drill later.

A passing test run does not end the drill. A planted bug may concern speed, safety or a case that the tests do not cover, and the answer file says so.

## Write a drill

- Start from a correct solution, and preferably use a different structure from `solution.py`. A reader could otherwise compare the two files line by line.
- Plant mistakes that a careful person could make. Common examples are a wrong boundary, a shared default argument, a missed tie, a stale cache entry and an input that the code changes by accident.
- Avoid syntax errors, misspelled names and endless loops. The candidate must import, and it must fail a test without reaching the time limit.
- Write comments that describe the intent. A comment that contradicts the code is a fair clue, but a comment that points at the bug is not.
- Check that each bug has its own failing input, and put that input in the answer file.
- Give no bug count in the brief. A reader who knows the count stops looking too early.

The gates check that the candidate imports, that it fails a test and that all three files exist. They warn about a brief that seems to give a number of bugs. They do not test each bug on its own. A human must check that the answer file is right.
