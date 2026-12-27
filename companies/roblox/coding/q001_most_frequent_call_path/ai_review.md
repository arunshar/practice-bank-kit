# q001 AI review card

**Task:** A tracer logs one line for each function enter and one line for each return. The active functions form a call path such as `main->handleEvents`, and each enter counts the full current path once. The module must report the most frequent path under several tie rules, for one thread and for interleaved threads. It must also answer the variants: the longest stack, the most called function, and the START and END text form. The full statement, with every tie rule and the rules for bad input, is in [question.md](question.md).

**Your situation:** An AI assistant produced `ai_candidate.py` in this folder from that statement. It has the same public functions and the same `CallPathTracker` class as the reference. Nobody has reviewed it yet. You decide whether it can be merged.

**Your job, in 30 minutes:**

1. Read `ai_candidate.py` against the statement, and say aloud what each part is meant to do.
2. Find the problems.
3. Prove each problem with a small failing input. Write down the expected output and the output that you get.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write at least one of them.

Try to read the code before you run the tests. A passing test suite does not prove that the code is correct, so check the statement too.

**Commands:** Run these from the root of the bank.

```bash
# run the candidate against the tests
practicebank test q001 --target candidate

# restore the original candidate, once the card is committed
git checkout -- coding/q001_most_frequent_call_path/ai_candidate.py
```

Open `ai_review_answers.md` only after you finish.
