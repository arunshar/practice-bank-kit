# w009 AI review card

**Task:** Someone typed a word, and some letters came out more than once. Given the typed string and a dictionary, the code returns the dictionary words that the string can stand for. The base rule shrinks each stretch of equal neighboring letters to one letter and looks for exact matches. A second rule lets a word keep its own double letters, and a lookup class answers that second rule for many strings against one dictionary. The full statement, limits and assumptions are in `question.md`.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public functions and class as the reference solution. Treat it as a pull request that you must approve or repair.

**Your job in 30 minutes:**

1. Read the code and compare it with every rule and limit in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, and write down the expected output next to the actual output.
4. Fix each problem in `ai_candidate.py` with a small change.
5. Say which tests were missing, and write them.

Read the code before you run the tests. Talk aloud while you work, as you would in the interview. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test w009 --target candidate
```

Restore the original candidate, once the card is committed:

```
git checkout -- coding/w009_repeated_letter_dictionary/ai_candidate.py
```
