# b130 AI review card

**Task:** You get an integer array. Count its contiguous subarrays in which every two neighbors have different parity. The variants ask for the longest such subarray, the count with a minimum length, the count for a stream of values, and the count for many inclusive index ranges. `question.md` holds the full statement, the limits, the follow-ups and the input rules.

**Situation:** An AI assistant produced `ai_candidate.py` in answer to that task. You are the reviewer.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` against `question.md`.
2. Find the problems.
3. Prove each problem with a failing input and the expected output.
4. Fix it.
5. Say which tests were missing.

**Commands:** Run these from the root of the bank.

- `practicebank test b130 --target candidate` runs the candidate against the tests.
- `git checkout -- coding/b130_parity_subarrays/ai_candidate.py` restores the candidate after the card has been committed.

Do not open `ai_review_answers.md` until you are done.
