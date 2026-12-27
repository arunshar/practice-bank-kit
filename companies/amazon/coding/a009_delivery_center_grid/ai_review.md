# a009 AI review card

**Task:** A grid marks delivery centers with `1` and empty cells with `0`. Each empty cell is served by its nearest center, and the inconvenience is the largest of those distances. You may add at most one center, and you want the smallest inconvenience. The base distance is the Chebyshev distance. The file has three public functions: `min_inconvenience`, `best_placement` and `min_inconvenience_manhattan`. The full statement, with the constraints and the assumptions, is in `question.md`.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. A teammate wants to merge it, and you are the reviewer.

**Your job in 30 minutes:**

1. Read the code and compare it with every rule in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, and state the expected output next to the actual output.
4. Fix each problem in `ai_candidate.py` with the smallest change that you can defend.
5. Say which tests were missing, and write them.

Speak your reasoning aloud as you work. Read the code before you run the tests, because the interviewer wants to see how you review.

**Commands:** Run these from the top folder of the bank.

Run the candidate against the tests:

```
practicebank test a009 --target candidate
```

Restore the original candidate after your attempt, once the card is committed:

```
git checkout -- coding/a009_delivery_center_grid/ai_candidate.py
```

The answer key is in `ai_review_answers.md`. Open it only after your attempt.
