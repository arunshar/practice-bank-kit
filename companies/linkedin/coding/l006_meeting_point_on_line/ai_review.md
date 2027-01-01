# l006 AI review card

**Task:** People stand at integer positions on a line, and they all walk to one meeting point. The code must return the point with the smallest total walking distance, and the smallest such point when several tie. It must also return the full range of optimal points, solve the squared-distance version, place up to k routers on integer positions, place up to k points under either distance, solve the two-dimensional versions, and keep the answer current while positions arrive in a stream. Read question.md for the full statement, the constraints and the assumptions.

**What you have:** An AI assistant produced `ai_candidate.py` in answer to that prompt. It has the same public functions as the reference solution. Treat it as a pull request from a colleague that you must approve or correct.

**Your job in 30 minutes:**

1. Read the code before you run anything, and say what each part is meant to do.
2. Find the problems. Check the code against every rule in question.md.
3. Prove each problem with a failing input and the expected output.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write at least one of them.

**Commands:** Run these from the root of the bank.

```
practicebank test l006 --target candidate
git checkout -- coding/l006_meeting_point_on_line/ai_candidate.py
```

The first command runs the candidate against the tests. The second one restores the original candidate once the card is committed.

**Rules:** Edit only `ai_candidate.py`. Do not open `ai_review_answers.md`, `solution.py` or `solution.md` until your time is up. Talk aloud as you would in the interview.
