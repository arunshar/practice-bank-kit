# d001 AI review card

**Task:** A dasher's day arrives as a time-ordered log of order status changes. The code must turn that log into pay in whole cents. The basic rule pays each minute with at least one open order once, and an option pays for every open order. Time inside a peak window earns a higher rate. The same file also covers store waits, active minutes, peak overlap queries, log cleaning, pay for many dashers and the courier daily settlement. Read `question.md` for the full statement, and use its Assumptions section to decide what is correct.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code looks finished, and its author wants to merge it. You are the reviewer, and you own the result.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` and explain its design in two or three sentences.
2. Find the problems. Check the code against the rules in `question.md`, because a clean test run is not a proof.
3. Prove each problem with a small failing input. Work out the expected output by hand, and write down the output that you got.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write at least one of them.

**Suggested time:** Spend about 10 minutes reading before you run anything. Use 15 minutes to prove and fix the problems. Keep 5 minutes for the missing tests and a short summary.

**Commands:** Run these from the root of the bank.

```
practicebank test d001 --target candidate
git checkout -- coding/d001_dasher_pay/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed, and it discards your edits. Copy the file to another place first if you want to keep a copy of your fixed file.

**Rules:** Do not open `ai_review_answers.md`, `solution.py` or `solution.md` before you finish. Say your reasoning aloud, as you would with an interviewer.
