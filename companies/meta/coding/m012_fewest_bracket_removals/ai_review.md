# m012 AI review card

**Task:** The code deletes brackets from a string so that the brackets left over are valid, and it must delete as few as it can. The file `question.md` has the full statement. The code has four public functions:

- `min_remove(text)` handles `(` and `)` only and returns one best string.
- `count_min_removals(text)` returns only the number of deletions for the same problem.
- `min_remove_multi(text)` returns one best string when `()`, `[]` and `{}` all count as brackets.
- `remove_by_reported_rule(text)` returns exactly what the stack rule in variant 3 leaves. That result does not have to be the smallest edit.

**Situation:** An AI assistant wrote `ai_candidate.py` from that statement. Nobody has reviewed it yet, and you decide whether it can ship.

**Your job (30 minutes):**

1. Read `ai_candidate.py` before you run anything, and say aloud what each function promises.
2. Find the problems. Check the results, the edge cases and the running time that each docstring states.
3. Prove each problem with a failing input and the expected output. For a speed problem, give an input size and a measured time.
4. Fix each problem with a small change, and run the tests again.
5. Say which tests were missing, and write at least one of them.

Keep `solution.py`, `solution.md` and `ai_review_answers.md` closed until you finish.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test m012 --target candidate

# Restore the original candidate. This works once the card is committed.
git checkout -- coding/m012_fewest_bracket_removals/ai_candidate.py
```

A green test run does not prove that the code is correct, so keep reading after the tests pass.
