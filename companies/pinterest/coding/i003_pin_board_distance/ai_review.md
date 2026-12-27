# i003 AI review card

**Task:** The input is a list of boards, and each board holds a list of pins. Two pins are one hop apart when some board holds both of them. The module answers whether two pins are connected, how many hops separate two pins, and how many hops separate the closest pins of two boards. It also covers three extensions: a score in pin hops or board moves, a cheapest route over stored link weights, and a cheapest route over one-way links that cost 0 or 1. Read `question.md` for the full statement, the size targets and the assumptions.

**Setting:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public functions as the reference solution. Treat it as a pull request that you must approve or fix.

**Your job (30 minutes):**

1. Read the code and say aloud what each function promises.
2. Find the problems. Check the results, the edge cases and the running time against `question.md`.
3. Prove each problem with a small failing input. State the output that you get and the output that you expect. For a speed problem, give the input size and the growth in time.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write at least one of them.

Try to find the problems by reading before you run the tests. Do not open `ai_review_answers.md` or `solution.py` until you finish.

**Commands:** Run these from the root of the bank.

This command runs the candidate against the tests:

```
practicebank test i003 --target candidate
```

This command restores the candidate once the card is committed:

```
git checkout -- coding/i003_pin_board_distance/ai_candidate.py
```
