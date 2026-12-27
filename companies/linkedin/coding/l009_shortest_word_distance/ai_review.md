# l009 AI review card

**Task:** A fixed list of words arrives once, and many queries follow. Each query names two different words and asks for the smallest gap between their positions. The module also holds three variants: a single query over a stream, a query whose two words may be equal, and a class for uneven word counts and repeated pairs. Read `question.md` for the full statement, the limits and the rules for bad input.

**Setup:** An AI assistant produced `ai_candidate.py` as its answer to this task. Treat it as a pull request from a teammate that you must approve or correct.

**Your job in 30 minutes:**

1. Read the code and compare it with every rule in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input and the expected output.
4. Fix each problem in `ai_candidate.py` with a small change.
5. Say which tests were missing, and write them.

Say your reasoning aloud as you work. Explain why each function is correct before you move on, because an unneeded change also costs you time.

**Commands:** Run these from the root of the bank. The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed.

```bash
practicebank test l009 --target candidate
git checkout -- coding/l009_shortest_word_distance/ai_candidate.py
```

Try to read the code before you run the tests. A passing test suite does not prove that the code is correct. Open `ai_review_answers.md` only after you finish.
