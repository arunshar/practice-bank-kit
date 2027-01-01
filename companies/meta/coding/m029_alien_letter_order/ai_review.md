# m029 AI review card

**Task:** Work out the letter order of an unknown alphabet from a list of words that is claimed to be in dictionary order. The function returns one valid order as a string, or an empty string when the list contradicts itself. The same file also solves the task a second way, returns every valid order, returns the smallest valid order, tells whether exactly one order works, and checks a word list against a known alphabet. Read `question.md` for the full statement, the examples and the assumptions.

**Setup:** An AI assistant produced `ai_candidate.py` from that statement. It has the same six public functions as the reference solution. Treat it as a pull request from a teammate that you must approve or reject.

**Your job:** You have 30 minutes. Do these steps in order, and speak your reasoning aloud.

1. Read the code before you run anything, and say what each function promises.
2. Find the problems. Check the results, the edge cases, the error rules and the running times against `question.md`.
3. Prove each problem with a failing input. Give the expected output and the output that the code produces.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. For each problem, name the test that fails, and write one more test that would catch it from a different input.

Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test m029 --target candidate
```

Restore the original candidate after you edit it. This works once the card is committed:

```
git checkout -- coding/m029_alien_letter_order/ai_candidate.py
```
