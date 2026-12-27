# o005 AI review card

**Task:** Build a small GPT in NumPy that predicts the next token at every position, together with its loss, its Adam optimizer and its training step. The same file also holds the two follow-ups, which are a KV cache with greedy generation and a sequence classifier with mean or last pooling. The full statement, with the API and the assumptions, is in `question.md`.

**What you have:** An AI assistant produced `ai_candidate.py` as its complete answer to that statement. The code reads well, and it has not been reviewed. Treat it as a pull request that you must approve or repair.

**Your job, in 30 minutes:**

1. Read `question.md`, and then read `ai_candidate.py` from top to bottom. Write down the rules that the code must keep before you run anything.
2. Find the problems.
3. Prove each problem with a small failing input. Write the output that the code gives and the output that the statement requires.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write at least one of them.

The test file can be incomplete, so a green run does not prove that the code is correct. Say your reasoning aloud while you work, because the interviewer grades how you check the code as well as what you find.

**Commands:** Run these from the root of the bank.

```bash
# run the candidate against the tests
practicebank test o005 --target candidate

# restore the original candidate, once the card is committed
git checkout -- coding/o005_transformer_bug_hunt/ai_candidate.py
```

Do not open `ai_review_answers.md`, `solution.md` or `solution.py` before you finish.
