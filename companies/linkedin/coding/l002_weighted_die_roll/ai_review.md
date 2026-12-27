# l002 AI review card

**Task:** The module draws random categories from a weighted list, like rolling an unfair die many times. The setup may read the whole list, and each draw must then take $O(\log N)$ time. The module also covers the variants and follow-ups: logits, general weights, exact integer weights, counts, constant-time draws, rejection sampling, streams, changing weights and continuous draws. Read [question.md](question.md) for the full statement, the assumptions and the required behavior of each function.

**Code under review:** An AI assistant produced `ai_candidate.py` from that statement. Nobody has reviewed it yet. Treat it like a pull request that you must approve or send back.

**Your job in 30 minutes:**

1. Read the code and compare it with the statement.
2. Find the problems.
3. Prove each problem with a failing input and the expected output.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing from the suite.

Read the code before you run the tests, and write down what you suspect. A green test does not prove that the code follows the statement.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test l002 --target candidate
```

Restore the original candidate after your attempt. This works once the card is committed:

```
git checkout -- coding/l002_weighted_die_roll/ai_candidate.py
```

**When you finish:** Compare your notes with `ai_review_answers.md`. Do not open that file earlier.
