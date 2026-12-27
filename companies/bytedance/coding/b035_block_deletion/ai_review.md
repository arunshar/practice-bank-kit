# b035 AI review card

**Task:** You get an integer array and a block size `k`, and you delete exactly one run of `k` neighboring elements. The rest closes up and gets fresh indices. The main function returns the smallest start for which the even-index sum of the rest equals its odd-index sum, or -1 when no start works. The same file also covers the follow-ups: constant extra space, every valid start and their count, the shortest block when `k` is free, and a stream of values. Read `question.md` for the full statement, the examples and the assumptions.

**Situation:** An AI assistant wrote `ai_candidate.py` from that statement. The code imports cleanly and looks finished. A teammate wants to merge it, and you are the reviewer.

**Your job (30 minutes):**

1. Read `ai_candidate.py` before you run anything. Say aloud what each function promises, and check the code against `question.md` and against the claims in its own docstrings.
2. Find the problems. They can be wrong answers, broken rules or a cost that is higher than the code claims.
3. Prove each problem with a small failing input. Write down the output that the code gives and the output that is expected.
4. Fix each problem with the smallest change that works, and run the tests again.
5. Say which tests were missing, and write at least one of them. A green test run does not prove that the review is complete.

**Suggested timing:** Spend about 10 minutes on reading, 15 minutes on proofs and fixes, and 5 minutes on missing tests and a spoken summary.

**Commands:** Run these from the root of the bank.

```bash
practicebank test b035 --target candidate                                            # run the candidate against the tests
git checkout -- coding/b035_block_deletion/ai_candidate.py    # restore the candidate
```

The second command works once the card is committed. It discards your edits, so copy the file to another place first if you want to keep a dated copy of them.

**Rules:** Edit only `ai_candidate.py`. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you have finished.
