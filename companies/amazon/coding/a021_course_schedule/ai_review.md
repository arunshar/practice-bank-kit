# a021 AI review card

**Task:** A school has courses with labels from 0 to `num_courses - 1`, and a pair `[a, b]` means that course b must be finished before course a. The program says whether every course can be finished. It also returns one valid order, the courses of one cycle, the smallest valid order, and every course that lies on a cycle. Read `question.md` for the full statement. Its "Constraints", "Variants", "Follow-ups" and "Assumptions" sections are the contract for this review.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code is not ready to merge, and you are the reviewer.

**Your job in 30 minutes:**

1. Read the code before you run anything, and compare it with the contract.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives, and the output that the contract expects.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write at least one of them.

Speak your reasoning aloud as you would in the interview. Treat a passing test suite as evidence only for the cases that it covers.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test a021 --target candidate
```

Restore the original candidate, once the card is committed:

```bash
git checkout -- coding/a021_course_schedule/ai_candidate.py
```

Do not open `ai_review_answers.md`, `solution.py` or `solution.md` before you finish.
