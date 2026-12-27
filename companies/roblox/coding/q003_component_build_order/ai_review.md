# q003 AI review card

**Task:** Each input row names a component and then the names it depends on. The code must return every component in a legal build order. The base problem outputs whole waves, with declaration order inside a wave, and returns `["Error"]` for an undeclared name or a cycle. The file also has to cover the variants: the order without waves, the other tie-break rules, undeclared names, and numbered courses. The full statement, with its assumptions, is in [question.md](question.md).

**What you have:** An AI assistant wrote `ai_candidate.py` as its answer to this task. Nobody has reviewed it yet. It has the same public functions as the reference solution.

**Your job in 30 minutes:**

1. Read `question.md`, and then read the whole candidate before you run anything.
2. Find the problems in the code.
3. Prove each problem with a small failing input, the output you get, and the output you expect.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write them.

Talk aloud as you work, because the interviewer grades how you check the code as well as what you find. A passing test run does not prove that the code is right.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test q003 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/q003_component_build_order/ai_candidate.py
```

Do not open `ai_review_answers.md` until your time is up.
