# i006 AI review card

**The task:** A trust and safety log holds records of the form `(pinId, policy, date)`, and the same record can appear more than once. The code must count different pins for one policy, for a date range, and for each policy inside a date range. It must also cover three extensions. The first is a class for many range queries over a fixed log. The second is a function that answers a list of ranges known in advance. The third is a timestamp log for posts with its own set of queries. Read [question.md](question.md) for the full statement, the examples and the assumptions. Treat those assumptions as the agreed specification.

**The code:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that prompt. It has the same public classes and functions as the reference solution. Nobody has reviewed it yet.

**Your job in 30 minutes:**

1. Read the code against the specification, and say aloud what each part promises.
2. Find the problems.
3. Prove each problem with a small failing input. State the output that you get and the output that you expect.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write them.

Do your own reading before you run the tests. A passing test suite does not prove that the code is correct, so keep reading after the tests pass.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test i006 --target candidate
```

Restore the original candidate, once the card is committed:

```
git checkout -- coding/i006_policy_violation_records/ai_candidate.py
```

Open `ai_review_answers.md` only after you finish.
