# p005 AI review card

**Task:** Build a generic key-value map from scratch, without the language's own hash map or set. The base class is `MyHashMap`. The same file also holds `bucket_index`, a map that limits the work of a resize (`SteadyHashMap`), a map stored in flat arrays (`FlatHashMap`), and a fixed integer map (`MyIntMap`). Read `question.md` for the full statement, the examples and the assumptions.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code is tidy and its author sounds sure of it. Nobody has reviewed it yet.

**Your job in 30 minutes:**

1. Read the code against the statement, and write down what each class promises.
2. Find the problems.
3. Prove each problem with a failing input. State the output you get and the output you expect.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing or too weak, and write them.

Talk while you work, as you would in the interview. Try to reason from the code before you run the tests. A green test does not prove that the code meets the statement.

**Commands:** Run these from the root of the bank.

```bash
practicebank test p005 --target candidate
git checkout -- coding/p005_hash_map_from_scratch/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate, and it works once the card is committed.

Keep `ai_review_answers.md` closed until you finish.
