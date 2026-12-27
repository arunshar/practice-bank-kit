# q006 AI review card

**Task:** A group of people must each wear exactly one hat from their own list, and no hat may be worn by two people. The code returns how many ways this can be done and the largest total value of the worn hats. It also has a count-only form with a modulus, two text parsers, and two follow-up functions. One follow-up returns the best total for a few hundred people. The other returns one best assignment. Read `question.md` for the full statement, the examples and the assumptions.

**What you have:** An AI assistant wrote `ai_candidate.py` in answer to that prompt. It has the same public functions as the exercise. Nobody has reviewed it yet.

**Your job (30 minutes):**

1. Read the code and say in one or two sentences how each function works.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives, and the output that you expect.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write them.

Talk while you work, as you would in the real round. The provided tests are a starting point, so do not assume that they cover every rule in `question.md`.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test q006 --target candidate
```

Restore the original candidate, once the card is committed:

```bash
git checkout -- coding/q006_wearing_different_hats/ai_candidate.py
```

Open `ai_review_answers.md` only after you finish.
