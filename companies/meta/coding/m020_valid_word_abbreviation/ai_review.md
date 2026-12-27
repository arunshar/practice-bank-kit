# m020 AI review card

**Task:** Decide whether a short form such as `p4t` is a correct abbreviation of a whole word such as `planet`. The same file also reads the question from JSON text, lists every short form of a word, and filters a list of words by one short form. Read `question.md` for the full statement, the examples and the assumptions.

**Setup:** An AI assistant produced `ai_candidate.py` from that statement. It has the same four public functions as the reference solution. Treat it as a pull request from a teammate that you must approve or reject.

**Your job:** You have 30 minutes. Do these steps in order, and speak your reasoning aloud.

1. Read the code before you run anything, and say what each function promises.
2. Find the problems. Compare the code with the rules, the assumptions and the claims in its own docstrings.
3. Prove each problem with a failing input. Give the expected output and the output that the code produces.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write them.

Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test m020 --target candidate
```

Restore the original candidate after you edit it. This works once the card is committed:

```
git checkout -- coding/m020_valid_word_abbreviation/ai_candidate.py
```
