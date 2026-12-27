# p009 AI review card

**Task:** A list holds intervals on the number line, and each one is a `[start, end]` pair. The code must combine every group of intervals that share a point, so that no two intervals in the result overlap and the covered points stay the same. The base function counts both ends, so a shared endpoint is an overlap. Four more functions cover a small known range of integers, an allowed gap, intervals that leave out their end, and a stream that arrives in order of start. Read `question.md` for the full statement, and treat its assumptions section as part of the contract.

**What you have:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public functions as the reference solution. Nobody has reviewed it yet.

**Your job in 30 minutes:**

1. Read the code before you run anything, and write down what you suspect.
2. Find the problems. Compare each function with the statement, including the rules that are easy to skip.
3. Prove each problem with a small failing input. State the output that the code gives and the output that the statement requires.
4. Fix each problem in `ai_candidate.py` with the smallest change that you can defend.
5. Say which tests were missing, and write them.

Talk aloud as you work. A passing test run does not prove that the code is correct, so explain why you trust each function that you leave alone.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test p009 --target candidate

# Restore the original candidate once the card is committed.
git checkout -- coding/p009_merge_intervals/ai_candidate.py
```

Keep `ai_review_answers.md` closed until you finish.
