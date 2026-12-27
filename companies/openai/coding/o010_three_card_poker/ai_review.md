# o010 AI review card

**Task:** Simulate one round of a card game. Every player gets three cards, dealt one at a time around the table. The program then names each hand, finds the winner or the tied winners, and keeps a log of every event. Part 1 ranks three of a kind, a pair and a high card. Part 2 adds the flush. Part 3 adds a discard rule that can throw out whole hands before the comparison. Read `question.md` for the full statement, the interface and the assumptions.

**Situation:** An AI assistant was given that statement, and it produced `ai_candidate.py`. The code looks finished, and the assistant says that it covers all three parts. You are the reviewer, and you decide whether it can be merged.

**Your job (30 minutes):**

1. Read `ai_candidate.py` before you run anything, and write down what you suspect.
2. Find the problems. Compare the code with every rule and assumption in `question.md`.
3. Prove each problem with a small failing input. Write the output that the code gives and the output that you expect.
4. Fix each problem with the smallest change that is correct.
5. Say which tests were missing, and write them.

Say your reasoning out loud, as you would in the interview. Do not open `solution.py` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

```text
practicebank test o010 --target candidate
git checkout -- coding/o010_three_card_poker/ai_candidate.py
```

The first command runs the candidate against the tests in `test_solution.py`. A green run does not prove that the code is correct. The second command restores the original candidate, and it works once this card is committed.
