# p012 AI review card

**Task:** You hold one node of a chain, and you must return how many nodes the chain has. In the link-walking form (Form 2 in `question.md`), you reach other nodes through the left and right links. The module also has an array form of that task and a variant in which the chain may be a ring. The last part of the module is the messaging form (Form 1), in which the nodes send messages to their neighbors. Read `question.md` for the full statement, including the rules, the constraints and the assumptions.

**The code:** An AI assistant produced `ai_candidate.py`. It has the same functions and classes as the task asks for. Nobody has reviewed it yet.

**Your job:** You have 30 minutes to do these steps.

1. Read `ai_candidate.py` against `question.md`, and say aloud what each function promises.
2. Find the problems.
3. Prove each problem with a failing input and the expected output.
4. Fix each problem with the smallest change that you can defend.
5. Say what tests were missing, and write them.

Try to find the problems by reading before you run the tests. A passing test suite does not prove that the code meets every rule in the statement.

**Commands:** Run these from the root of the bank.

This command runs the candidate against the tests:

```
practicebank test p012 --target candidate
```

This command restores the original candidate once the card is committed:

```
git checkout -- coding/p012_chain_node_count/ai_candidate.py
```

Do not open `ai_review_answers.md` until you finish.
