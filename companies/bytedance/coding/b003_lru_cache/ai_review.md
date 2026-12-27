# b003 AI review card

**Task:** The prompt asked for a fixed-size cache that drops the least recently used key, with `get` and `put` in $O(1)$ average time. It also asked for the follow-up classes: a cache with a lifetime for each entry, a cache with one shared lifetime, a least frequently used cache, a list with four ends and an index, and two caches that threads can share. A small hit-ratio replay and a console form complete the module. Read `question.md` for the full statement, and treat its Assumptions section as the specification.

**What you have:** An AI assistant produced `ai_candidate.py` in one pass. It has the same public names as the reference solution. Nobody has reviewed it yet, and you are the reviewer.

**Your job in 30 minutes:**

1. Read the code against the statement before you run anything. Write down what looks wrong.
2. Find the problems. Consider wrong answers, and also consider the time and memory limits that the statement promises.
3. Prove each problem with a small failing input. Give the output that you get and the output that you expect.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing or too weak, and write at least one new test.

**Commands:** Run these from the root of the bank.

```bash
practicebank test b003 --target candidate
git checkout -- coding/b003_lru_cache/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate, and it works once the card is committed.

**Rules:** Do not open `ai_review_answers.md`, `solution.py` or `solution.md` until your time is up. A passing test run is evidence, but it does not prove that the code meets every promise in the statement.

**Say it aloud:** For each problem, state the rule that the code breaks, the input that shows it, and the fix. Interviewers score the explanation as well as the patch.
