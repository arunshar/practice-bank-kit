# i008 AI review card

**Task:** You get a pile of one-way airline tickets in no particular order. Rebuild the trip that starts at `JFK` and uses every ticket exactly once. If several trips fit, return the one that comes first in dictionary order, compared city by city. A second function solves the same problem when the start city is not given. Read `question.md` for the full statement, the constraints and the assumptions.

**Setup:** An AI assistant was given that prompt, and it produced `ai_candidate.py`. The code looks finished, but nobody has reviewed it. Do not assume that it is correct, and do not assume that the existing tests check everything.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` and explain in your own words what each function does.
2. Find the problems. Compare the code with everything that `question.md` asks for.
3. Prove each problem with a failing input. Write down the output that you get and the output that you expect.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write at least one of them.

Try to find the problems by reading before you run the tests. Talk through your reasoning aloud, as you would in the interview.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test i008 --target candidate

# Restore the original candidate. This works once the card is committed.
git checkout -- coding/i008_reconstruct_itinerary/ai_candidate.py
```

When you finish, compare your notes with `ai_review_answers.md`.
