# m008 AI review card

**Task:** A social network stores people as linked `User` objects, and friendship goes both ways. The code must decide who may be suggested to a user, pick random valid people, and rank candidates by shared friends. It must also support the variants and follow-ups: raw friend pairs as input, a text format, popularity, a fill rule, Jaccard similarity, second-degree links, and precision and recall. The full statement, with its limits and assumptions, is in [question.md](question.md).

**What you have:** An AI assistant produced `ai_candidate.py`. It covers the whole API, and its author presents it as finished. Nobody has reviewed it.

**Your job in 30 minutes:**

1. Read the code against the statement before you run anything.
2. Find the problems.
3. Prove each problem with a small failing input, the output that the code gives, and the output that you expect.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct and still fast enough for the stated limits.
5. Say which tests were missing, and write them. A green test run does not prove that the code is correct.

Talk aloud as you work, because the interviewer grades your reasoning as well as your fixes.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test m008 --target candidate

# Restore the original candidate once the card is committed.
git checkout -- coding/m008_friend_recommendation/ai_candidate.py
```

Do not open `ai_review_answers.md`, `solution.md` or `solution.py` until you finish.
