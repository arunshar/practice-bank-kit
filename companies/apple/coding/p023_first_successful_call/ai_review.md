# p023 AI review card

**Task:** A service asks several slow backends for the same answer at the same time. The code must return the value of the first call that succeeds, skip the calls that fail, and give up when one shared timeout ends. The base problem comes as text with simulated calls, and an ideal-clock function predicts the answer without waiting. Two more functions run the real race, one for awaitables and one for ordinary blocking functions. Read `question.md` for the full statement, and treat its assumptions section as part of the contract.

**What you have:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public functions as the reference solution. Nobody has reviewed it yet.

**Your job in 30 minutes:**

1. Read the code before you run anything, and write down what you suspect.
2. Find the problems. Compare each function with the statement and with its own docstring.
3. Prove each problem with a small failing input. State what the code does and what the contract requires.
4. Fix each problem in `ai_candidate.py` with the smallest change that you can defend.
5. Say which tests were missing, and write them.

Talk aloud as you work. A passing test run does not prove that the code is correct, so explain why you trust each function that you leave alone.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test p023 --target candidate

# Restore the original candidate once the card is committed.
git checkout -- coding/p023_first_successful_call/ai_candidate.py
```

Keep `ai_review_answers.md` closed until you finish.
