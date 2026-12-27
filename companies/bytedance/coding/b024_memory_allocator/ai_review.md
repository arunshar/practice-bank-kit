# b024 AI review card

**Task:** Memory is a list of cells, where 0 is free and 1 is occupied. `alloc` reserves the leftmost free run that starts at a multiple of 8 and gives it a new id, and `erase` frees one block. The file also covers variant 1, where callers choose the ids, `allocate` needs no alignment, and `free` releases everything that an id holds. Variant 1 has a short version built on a list of gaps and a fast version for a very large `n`. The other variants release one block by its start, use best fit, or run a list of calls. Read `question.md` for the full statement, the variants and the assumptions.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code imports cleanly and looks finished. A teammate wants to merge it, and you are the reviewer.

**Your job (30 minutes):**

1. Read `ai_candidate.py` before you run anything. Say aloud what each class promises, and check the code against `question.md` and against the claims in its own docstrings.
2. Find the problems. A problem is anything that you would not let your teammate merge.
3. Prove each problem with a small failing input. Write down the output that the code gives and the output that is expected. For a cost problem, give an input size and the growth that you measure.
4. Fix each problem with the smallest change that works, and run the tests again.
5. Say which tests were missing, and write at least one of them. A green test run does not prove that the review is complete.

**Suggested timing:** Spend about 10 minutes on reading, 15 minutes on proofs and fixes, and 5 minutes on missing tests and a spoken summary.

**Commands:** Run these from the root of the bank.

```bash
practicebank test b024 --target candidate                                              # run the candidate against the tests
git checkout -- coding/b024_memory_allocator/ai_candidate.py    # restore the candidate
```

The second command works once the card is committed. It discards your edits, so copy the file to another place first if you want to keep a dated copy of them.

**Rules:** Edit only `ai_candidate.py`, apart from the tests that you add to `test_solution.py` in step 5. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you have finished.
