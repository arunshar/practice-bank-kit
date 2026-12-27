# d012 AI review card

**Task:** A refund service stores its policy as a binary decision tree. Each internal node compares one request field with a fixed value, and each leaf holds a result such as `FULL_REFUND`. The program reads one tree and many requests, and it returns one result for each request. It can also explain a result (`explain`) and answer a large batch on a very deep tree (`decide_all`). Read `question.md` for the full statement, the limits and the assumptions.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code has the same public interface as the reference solution. Treat it as a pull request that you must approve or fix.

**Your job in 30 minutes:**

1. Read the code before you run anything, and write down what you suspect.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives and the output that is expected.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write them.

Do not open `ai_review_answers.md`, `solution.py` or `solution.md` until you finish.

**Commands:** Run these from the root of the bank.

```
practicebank test d012 --target candidate
git checkout -- coding/d012_refund_decision_outcomes/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate, and it works once the card is committed.

**What to say aloud:** Explain what each part promises, which input would break that promise, and how you know that your fix is complete. A green test run alone does not prove that the code meets the statement.
