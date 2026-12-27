# w003 AI review card

**Task:** Build a random board where each token fills an exact number of cells and forms one connected group through side neighbors. The base problem uses four tokens of equal size. The follow-ups allow any number of tokens with different sizes, a version with free sizes, a single random attempt, and a measurement of how often one attempt succeeds. A legal request must always return a valid board. Read `question.md` for the full statement, the examples and the assumptions.

**What you have:** An AI assistant produced `ai_candidate.py` in answer to that prompt. It has the same public functions as the reference solution. Nobody has reviewed it yet.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` and compare it with the rules in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input and the expected output. The code is random, so pass a seeded `random.Random` and state which rule the output breaks.
4. Fix each problem in `ai_candidate.py` with a small change.
5. Say which tests were missing, and write them if you have time.

Try to read the code and state your concerns before you run the tests. A passing test suite does not prove that the code is correct.

**Commands:** Run these from the root of the bank.

This command runs the candidate against the tests:

```
practicebank test w003 --target candidate
```

This command restores the original candidate once the card is committed:

```
git checkout -- coding/w003_random_token_board/ai_candidate.py
```

Keep `solution.py`, `solution.md` and `ai_review_answers.md` closed until you finish.
