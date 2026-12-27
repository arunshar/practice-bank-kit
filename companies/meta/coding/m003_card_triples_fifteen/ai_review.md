# m003 AI review card

**Task:** A 36-card deck has the values 1 to 9 in four suits, and 16 cards start face up. The player repeatedly takes three different table cards that sum to 15, earns 15 points, and gets new cards from the deck. The module must run this game, play it with a naive and an improved strategy, and measure a strategy over many seeded games. It must also plan the best draws for a known deal order and count the starting tables that allow no draw. Read [question.md](question.md) for the full statement, the examples and the assumptions.

**What you have:** An AI assistant produced `ai_candidate.py`. Nobody has reviewed it yet. It has the same public functions as the reference solution.

**Your job in 30 minutes:**

1. Read the code and say in your own words what each part does.
2. Find the problems. Compare the code with the rules in `question.md`, and do not rely on the tests alone.
3. Prove each problem with a small failing input, and state the expected output and the actual output.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write them.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test m003 --target candidate

# Restore the original candidate, once the card is committed.
git checkout -- coding/m003_card_triples_fifteen/ai_candidate.py
```

**Rules:** Do not open `ai_review_answers.md`, `solution.md` or `solution.py` before you finish. Speak your reasoning aloud, because the interviewer grades how you check the code as well as the final result.
