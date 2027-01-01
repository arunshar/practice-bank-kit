# p008 AI review card

**Task:** The module has two parts and one separate check. The first part says whether a line of input reads the same in both directions, with every character counted. The second part cleans a string and gives it a palindrome closeness score from 0 to 100, with a report that explains the score. The separate check, `is_clean_palindrome`, ignores case and skips every character that is not an ASCII letter or digit. The module also holds the edit count, the longest palindromic block and an alternative blend. The full statement, the assumptions and the constraints are in `question.md`.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code has not been reviewed. Treat it as a pull request from a colleague who sounds sure of the result.

**Your job in 30 minutes:**

1. Read the code before you run anything, and write down what you doubt.
2. Find the problems. Check the code against every requirement in `question.md`.
3. Prove each problem with a failing input, the output that you get and the output that you expect.
4. Fix each problem with the smallest change that works.
5. Before you run `test_solution.py`, write your own test for each problem.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test p008 --target candidate
```

Restore the original candidate after the card is committed:

```
git checkout -- coding/p008_palindrome_score/ai_candidate.py
```

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` before you finish. Talk aloud while you work, because the interviewer grades how you check the code as well as what you find.
