# a018 AI review card

**Task:** You get a row of integer quality values. One operation renames every copy of one value to another value, and you pay one unit for each product that changes. You return the smallest total cost after which each remaining value sits in one unbroken run. The file also covers the variants and the coded follow-up: a cheapest list of edits, a version where each product has its own cost, and the answer for every prefix of the row. Read `question.md` for the full statement, the rules and the assumptions.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code looks tidy, and nobody has reviewed it yet. You decide whether it can ship.

**Your job in 30 minutes:**

1. Read the code against the rules in `question.md`, and say aloud what each part promises.
2. Find the problems.
3. Prove each problem with a failing input, and state the expected output.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write them.

Passing the tests is not proof that the code is correct. Keep checking the code against the statement after the tests pass.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test a018 --target candidate
```

Restore the original candidate once the card is committed:

```
git checkout -- coding/a018_quality_values_in_blocks/ai_candidate.py
```

Do not open `ai_review_answers.md` before you finish.
