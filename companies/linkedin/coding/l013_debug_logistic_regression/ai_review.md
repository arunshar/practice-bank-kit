# l013 AI review card

**Task:** Write a correct binary logistic regression in NumPy, trained with full-batch gradient descent. The module needs an overflow-safe sigmoid, two derivative helpers with different inputs, and the mean cross-entropy from probabilities and from logits. It also needs the analytic gradient with an optional bias, a finite-difference gradient check, a training loop and a text interface. The full statement, with the shapes, contracts and assumptions, is in `question.md`.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. It repairs the practice code that `question.md` shows, and it adds the variants. A teammate wants to merge it, and you are the reviewer.

**Your job (30 minutes):**

1. Read the code against `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, and state the output that you expected.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write them if you have time.

Read the code before you run the tests. A passing test run does not prove that the code is correct, so check the rules in `question.md` one by one. Do not open `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank. The code needs NumPy.

Run the candidate against the tests:

```
practicebank test l013 --target candidate
```

Restore the original candidate once the card is committed:

```
git checkout -- coding/l013_debug_logistic_regression/ai_candidate.py
```
