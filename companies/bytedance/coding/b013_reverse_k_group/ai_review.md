# b013 AI review card

**Task:** The code works on a singly linked list and a group size `k`. It must reverse the nodes inside each full group of `k`, keep the groups in order, and leave a short last group alone. It must also provide a plain list reversal, a version that reverses the short last group too, and a version that reverses the order of the groups. The last version has an option that keeps a short last group at the end. All of them relink the given nodes. Read [question.md](question.md) for the full statement, the variants and the assumptions.

**What you have:** An AI assistant wrote [ai_candidate.py](ai_candidate.py) from that statement. It has the same functions as the reference solution, and nobody has reviewed it yet.

**Your job in 30 minutes:**

1. Read the code before you run anything, and say aloud what each function promises.
2. Find the problems. Check the results, the edge cases and the stated costs against the question.
3. Prove each problem with a small failing input. Give the output that you get and the output that you expect. For a cost problem, give a measurement and the expected growth.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write at least one of them.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test b013 --target candidate

# Restore the original candidate after you edit it. This works once the card is committed.
git checkout -- coding/b013_reverse_k_group/ai_candidate.py
```

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until the time is up. A failing test shows a symptom, so explain the cause in your own words. Do not assume that the test suite covers every rule.
