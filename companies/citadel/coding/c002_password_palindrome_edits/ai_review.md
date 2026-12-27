# c002 AI review card

**Task:** A password of lowercase letters and an integer `k` are given. The code must find the fewest single-letter replacements that make the password follow a palindrome rule. There are three versions of the rule, and one function that returns the repaired password. Read `question.md` for the full statement, the constraints and the assumptions.

| Function | What it must return |
|---|---|
| `min_block_changes(password, k)` | The fewest changes that make each separate block of `k` letters a palindrome. |
| `min_periodic_changes(password, k)` | The fewest changes when all blocks must also be identical. |
| `min_window_changes(password, k)` | The fewest changes that make every substring of length `k` a palindrome. |
| `repair_periodic_password(password, k)` | The repaired password for the identical-blocks rule. It uses the fewest changes, and ties go to the alphabetically first result. |

**Where the code came from:** An AI assistant produced `ai_candidate.py` from the prompt. Nobody has reviewed it yet. Treat its docstrings as claims that you must check.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` and say in one or two sentences how each function works.
2. Find the problems. Check the results and the running time against the constraints.
3. Prove each problem with a failing input, the output you get and the output you expect.
4. Fix each problem in `ai_candidate.py` with the smallest clear change.
5. Say which tests were missing, and write at least one of them.

Try to read the code before you run the tests. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test c002 --target candidate

# Restore the original candidate. This works once the card is committed.
git checkout -- coding/c002_password_palindrome_edits/ai_candidate.py
```
