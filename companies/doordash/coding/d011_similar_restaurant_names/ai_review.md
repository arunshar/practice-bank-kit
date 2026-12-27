# d011 AI review card

**Task:** A delivery catalog holds restaurant names that may differ only because some characters traded places. The code must decide whether two names are similar. The base function allows at most one swap of any two positions. Three variants cover the k-anagram form, at most `k` changed positions and at most `k` swaps. Read [question.md](question.md) for the full statement, the constraints and the assumptions.

**Situation:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that statement. It looks finished, and the assistant says it is ready to merge. You are the reviewer. Do not trust the code, its docstrings or its comments until you have checked them.

**Your job, in 30 minutes:**

1. Read the code and say in your own words what each function does.
2. Find the problems. Compare the code with every rule in the question, and do not rely on the tests alone.
3. Prove each problem with a small failing input, the output that the code gives and the output that you expect.
4. Fix each problem with the smallest change that is correct, and state the new time and space cost if it changes.
5. Say which tests were missing, and write them.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test d011 --target candidate
```

Restore the original candidate once the card is committed:

```
git checkout -- coding/d011_similar_restaurant_names/ai_candidate.py
```

**When you finish:** Compare your notes with [ai_review_answers.md](ai_review_answers.md). Do not open that file earlier, because it lists every problem.
