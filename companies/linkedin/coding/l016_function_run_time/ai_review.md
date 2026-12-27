# l016 AI review card

**Task:** A program with one thread writes a line each time a function starts or ends. Given that log and one target function, return how long the target was open (inclusive time) and how long it was running itself (exclusive time). The module also holds five variants: one that counts every call in full, one that uses whole time units, one that covers all functions at once, one for a program that is still running and one that keeps grandchild time with the target. Read `question.md` for the full statement, the limits and the rules for bad input.

**Setup:** An AI assistant produced `ai_candidate.py` as its answer to this task. Treat it as a pull request from a teammate that you must approve or correct.

**Your job in 30 minutes:**

1. Read the code and compare it with every rule in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input and the expected output.
4. Fix each problem in `ai_candidate.py` with a small change.
5. Say which tests were missing, and write them.

Say your reasoning aloud as you work. Explain why each function is correct before you move on, because an unneeded change also costs you time.

**Commands:** Run these from the root of the bank. The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed.

```bash
practicebank test l016 --target candidate
git checkout -- coding/l016_function_run_time/ai_candidate.py
```

Try to read the code before you run the tests. A passing test suite does not prove that the code is correct. Open `ai_review_answers.md` only after you finish.
