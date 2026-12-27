# d003 AI review card

**Task:** A delivery arrived late, and a short text file says what the customer is owed. The code reads that text into a graph of steps, runs one order through the graph, and sends full or partial refunds to a refund service. It also holds a rule list, a claim resolver and three small HTTP services. Read `question.md` for the full statement, the text format and the assumptions, because those are the rules that the code must follow.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code is tidy and it sounds sure of itself. Nobody has reviewed it yet, and you decide whether it can ship.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` against the statement before you run anything. Write down what you suspect.
2. Find the problems.
3. Prove each problem with a small failing input. State the output that the code gives and the output that the statement requires.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write them.

**Commands:** Run these from the root of the bank.

```
practicebank test d003 --target candidate
git checkout -- coding/d003_delayed_delivery_refund_workflow/ai_candidate.py
```

The first command runs the candidate against the existing tests. The second command restores the original candidate once the card is committed. The two HTTP tests skip when the machine does not allow local ports.

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish. Do not edit `test_solution.py` to make a failure go away. A green test run does not prove that the review is complete.

**Say aloud while you work:** Name the rule in the statement that each problem breaks, who would notice it in production, and how much money it could move.
