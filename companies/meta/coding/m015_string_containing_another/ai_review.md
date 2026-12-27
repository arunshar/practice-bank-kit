# m015 AI review card

**Task:** Given a list of strings, return the first entry that has another entry of the list inside it as a run of consecutive characters, or `None` when no entry does. The module holds a main version and four successive attempts, and all five must give the same answer. It also covers the variants: the pair of indices, every containing entry, two entries that share a substring of a minimum length, and a small benchmark harness. Read `question.md` for the full statement, the assumptions and the tie rules.

**The code:** An AI assistant produced `ai_candidate.py`. It has the same public functions as the exercise. Its docstrings state what the assistant claims about results and complexity.

**Your job (30 minutes):**

1. Read `ai_candidate.py` and compare it with the contract in `question.md`.
2. Find the problems. Check correctness, edge cases and the stated complexity.
3. Prove each problem with a failing input, the output that the code gives and the output that you expected. For a cost problem, give an input size and a measurement.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing or too weak, and write at least one of them.

Talk while you work, as you would with an interviewer. Read the code and form your own list before you run the tests. A passing test suite does not prove that the code is right.

**Commands:** Run these from the root of the bank.

- `practicebank test m015 --target candidate` runs the candidate against the tests.
- `git checkout -- coding/m015_string_containing_another/ai_candidate.py` restores the original candidate once the card is committed.

Open `ai_review_answers.md` only after you finish.
