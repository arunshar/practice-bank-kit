# u116 AI review card

**Task:** A phone keypad prints letters on the keys 2 to 9. Given a string of digits, list every letter string that it can spell. The module holds a recursive version, a version without recursion and a version that hands out one string at a time. It also has a function that returns the known words that spell a whole number. Read `question.md` for the full statement, the examples and the assumptions.

**Setup:** An AI assistant produced `ai_candidate.py` as its answer to this task. Treat it as a pull request from a teammate that you must approve or correct.

**Your job in 30 minutes:**

1. Read the code and compare it with every rule in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input and the expected output.
4. Fix each problem in `ai_candidate.py` with a small change.
5. Say which tests would catch each problem.

Say your reasoning aloud as you work. Do not open `ai_review_answers.md`, `solution.md` or `solution.py` before you finish.

**Commands:** Run these from the root of the bank. The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed, and it discards your fixes.

```bash
practicebank test u116 --target candidate
git checkout -- coding/u116_phone_letter_combinations/ai_candidate.py
```

Try to read the code before you run the tests. Copy the file to another place first if you want to keep a copy of your fixes.
