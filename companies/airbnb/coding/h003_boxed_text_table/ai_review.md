# h003 AI review card

**Task:** Break each article into lines of a limited width, and print the lines in a plain form and as a bordered table. Words keep their order and are never split. A line must not start with punctuation, and a line with only one word should be avoided when possible. The same file also covers the variants, which include overflowing punctuation, boxes, grids, balanced columns and fixed-width justification. Read `question.md` for the full statement, the tie-break rules and the assumptions.

**What you get:** An AI assistant wrote `ai_candidate.py` from that statement. It has the same public functions as the reference. Treat it like a pull request that you must approve or send back.

**Your job in 30 minutes:**

1. Read the code before you run anything, and say aloud what each function promises.
2. Find the problems.
3. Prove each problem with a small failing input, the output you get and the output you expect.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write at least one of them.

**Rules:** Keep `solution.py`, `solution.md` and `ai_review_answers.md` closed until you finish. A green test run does not prove that the code is right, so check the code against the statement as well.

**Commands:** Run these from the root of the bank.

```bash
# run the candidate against the tests
practicebank test h003 --target candidate

# restore the original candidate (this works once the card is committed)
git checkout -- coding/h003_boxed_text_table/ai_candidate.py
```
