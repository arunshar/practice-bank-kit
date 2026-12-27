# a002 AI review card

**Task:** Some services need other services to work. You get `(consumer, dependency)` pairs and a set of services that are being shut down. The code must report every other service that stops working, whether it depends on a shut-down service directly or through a chain. The same module also answers the variants: a map input, a `ServiceRegistry` class, course scheduling, cycle finding, recipes and the fewest months to finish all courses. The full statement and the agreed rules are in `question.md`. Read its Assumptions section before you start, because it settles the edge cases.

**The code:** An AI assistant produced `ai_candidate.py` from that statement. It reads well, and nobody has reviewed it yet. Treat it as a pull request that you must approve or fix.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` from top to bottom before you run anything. Say what each function promises.
2. Find the problems. Check the code against the rules in `question.md`, and do not stop when the tests are green.
3. Prove each problem with a small failing input. Write down the output you get and the output you expect.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing from the suite, and write them.

**Commands:** Run these from the root of the bank.

```bash
practicebank test a002 --target candidate
git checkout -- coding/a002_service_shutdown_impact/ai_candidate.py
```

The first command runs the candidate against the existing tests. The second command restores the original candidate once the card is committed, and it discards your edits.

**When you finish:** Compare your notes with `ai_review_answers.md`. Do not open that file earlier.
