# l003 AI review card

**Setting:** An AI assistant produced `ai_candidate.py` from the l003 prompt. You are the engineer who must decide whether the code can be merged. The file looks tidy, and you should not trust it for that reason.

**Task:** The code builds a family of caches. The base cache holds a fixed number of keys and evicts the key that has gone unused the longest. The other classes add expiry times, usage counters, a thread-safe wrapper and a cache that is split into independent parts. A small function also runs the text form of the problem. Read `question.md` for the full statement, and pay attention to its Constraints and Assumptions sections, because they fix the rules that the code must follow.

**Your job (30 minutes):**

1. Read `ai_candidate.py` from top to bottom before you run anything. Say aloud what each class promises.
2. Find the problems.
3. Prove each problem with a failing input. Write down the output that you get and the output that you expect.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write at least one of them.

A passing test suite is not proof that the code is right. Check the stated rules and the stated complexity as well.

**Commands:** Run these from the root of the bank.

```text
practicebank test l003 --target candidate
git checkout -- coding/l003_lru_cache/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed.

**When you finish:** Open `ai_review_answers.md` and score yourself. Do not open it earlier.
