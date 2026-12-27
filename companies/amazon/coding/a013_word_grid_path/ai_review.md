# a013 AI review card

**Task:** A rectangular grid holds one character in each cell. A walk moves up, down, left or right, and it never visits the same cell twice. The code must answer three questions about such walks:

- `word_exists` says whether some walk spells one given word.
- `find_word_path` returns the cells of a walk that spells the word, or `None` when no walk does.
- `find_words` takes many words and returns those that the grid can spell.

Read `question.md` for the full statement, the follow-ups and the assumptions. The assumptions are part of the contract.

**Situation:** An AI assistant produced `ai_candidate.py` from that prompt. The code looks finished, but nobody has reviewed it. You decide whether it can ship.

**Your job in 30 minutes:**

1. Read the code before you run anything, and write down what you suspect.
2. Find the problems. Compare the code with each rule in the statement and the assumptions.
3. Prove each problem with a small failing input, the output that the code gives and the output that you expect.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write them.

Talk through your reasoning aloud, as you would with an interviewer. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test a013 --target candidate
```

Restore the original candidate after your attempt, once the card is committed:

```bash
git checkout -- coding/a013_word_grid_path/ai_candidate.py
```
