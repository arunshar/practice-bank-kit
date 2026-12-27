# p016 AI review card

**Task:** Build a consistent hashing ring by hand. Named nodes and string keys are hashed to positions on a circle, and a key belongs to the first node clockwise from its position. The ring supports adding a node, removing a node and looking up an owner. It also supports weighted nodes with several positions, copies of a key, a balance report and a transfer plan. Read `question.md` for the full statement, the examples and the assumptions.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code looks finished, and nobody has reviewed it yet.

**Your job in 30 minutes:**

1. Read the code and compare each method with its rule in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives and the output that the statement requires.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write them.

Speak your reasoning aloud, as you would with an interviewer. Read the code before you run the tests, because the round scores how you review. A green test run does not prove that the code is correct.

**Commands:** Run these from the root of the bank.

```
practicebank test p016 --target candidate
git checkout -- coding/p016_consistent_hash_ring/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed, and it discards your edits.

**After you finish:** Compare your findings with `ai_review_answers.md`. Do not open that file earlier.
