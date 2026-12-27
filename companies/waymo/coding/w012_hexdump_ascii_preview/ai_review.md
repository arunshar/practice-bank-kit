# w012 AI review card

**Task:** The code turns bytes into a readable hex dump. Each row holds an offset, the bytes in hex, and an ASCII preview. The module also covers a table variant with byte groups and an aligned preview, a version for data that arrives in chunks, and a parser that turns a dump back into bytes. Read `question.md` for the full statement, including its Variants, Follow-ups and Assumptions sections.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code has not been reviewed, and you decide whether it can be merged.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` before you run anything, and compare each function with the statement.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives, and the expected output.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write them.

Talk aloud while you work, as you would in the interview. A passing test run does not prove that the code is correct. Keep `solution.py`, `solution.md` and `ai_review_answers.md` closed until you finish.

**Commands:** Run these from the root of the bank.

```text
practicebank test w012 --target candidate
```

This command runs the candidate against the tests in `test_solution.py`.

```text
git checkout -- coding/w012_hexdump_ascii_preview/ai_candidate.py
```

This command restores the original candidate after you edit it. It works once the card is committed.
