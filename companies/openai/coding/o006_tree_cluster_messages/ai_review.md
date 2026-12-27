# o006 AI review card

**Task:** A cluster of machines forms a tree, and each machine can talk only to its parent and its children. A request arrives at the root from outside. The machines must work together by messages so that the root prints either the number of machines or a map of the whole tree. The map comes as a string or as JSON. A second class, `ReliableMachine`, must give the same results when messages can be lost, repeated, delayed or reordered. Read `question.md` for the full statement, the examples and the assumptions.

**What you have:** An AI assistant produced `ai_candidate.py` as its answer to this question. It has the same public API as the exercise. Treat it as a pull request from a colleague that you must approve or reject.

**Your job in 30 minutes:**

1. Read the code and compare it with the statement and its assumptions.
2. Find the problems.
3. Prove each problem with a failing input. Write down the output of the code and the expected output.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write them if you have time.

Talk aloud as you work, because the interviewer grades your reasoning as well as the fix. Read the code before you run the tests. A passing test suite does not prove that the code meets the statement.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test o006 --target candidate
```

Restore the original candidate after your attempt, once the card is committed:

```
git checkout -- coding/o006_tree_cluster_messages/ai_candidate.py
```

Open `ai_review_answers.md` only after you finish.
