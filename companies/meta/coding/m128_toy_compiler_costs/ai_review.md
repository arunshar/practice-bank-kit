# m128 AI review card

**The task:** A toy compiler runs straight-line code, and each line assigns one name. You read an instruction file and return its total time and its memory use. You also count the operators, infer their costs from (program, total time) pairs, predict the time of a new program, and solve two variants. One variant assumes unlimited parallel units, and the other asks for the fewest storage slots. `question.md` in this folder has the full statement and all the rules.

**Your input:** An AI assistant produced `ai_candidate.py` in this folder. Treat it as code that you must approve before it is merged.

**Your job (30 minutes):**

1. Read `ai_candidate.py` against `question.md`.
2. Find the problems.
3. Prove each one with a failing input and the expected output.
4. Fix it.
5. Say which tests were missing.

Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you have finished.

**Commands (run them from the root of the bank):**

```text
practicebank test m128 --target candidate
git checkout -- coding/m128_toy_compiler_costs/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the candidate after your edits, once the card is committed.
