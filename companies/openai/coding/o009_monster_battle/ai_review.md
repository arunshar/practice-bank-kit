# o009 AI review card

An AI assistant produced `ai_candidate.py` as an answer to this question. You are the reviewer, and you decide whether the code can ship.

**Task:** The code simulates a fight between two ordered teams of monsters and returns a text log. The teams take turns, and each turn is one attack on the first living monster of the other team. Part 1 has plain damage. Part 2 adds monster types that change the damage. Part 3 adds a second battle function in which the attacking team picks its attacker by damage. Read `question.md` for the full statement, the type table, the log format and the assumptions.

**Your job (30 minutes):**

1. Read `ai_candidate.py` from top to bottom before you run anything, and write down what you suspect.
2. Find the problems.
3. Prove each problem with a small failing input. State the output that the code gives and the output that the question requires.
4. Fix each problem in `ai_candidate.py` with the smallest change that you can defend.
5. Say which tests were missing from `test_solution.py`, and write them.

A passing test run does not prove that the code is correct, so check the code against the statement as well. Say your reasoning aloud, as you would in the interview.

**Commands (run them from the root of the bank):**

```bash
# run the candidate against the tests
practicebank test o009 --target candidate

# restore the original candidate, once this card is committed
git checkout -- coding/o009_monster_battle/ai_candidate.py
```

Open `ai_review_answers.md` only after you finish.
