# p020 AI review card

**Task:** Build a food guide that stores one cuisine and one current rating for each food. It must change a rating and name the best food of a cuisine, and the smaller name wins a tie. The module also holds the helpers `run_operations` and `run_json`, and the class `FoodCatalog`, which covers the three variants. Read `question.md` for the full statement, the limits, the variants and the assumptions.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code looks finished, and nobody has reviewed it yet.

**Your job in 30 minutes:**

1. Read the code and compare each class with its rules in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives and the output that you expect.
4. Fix each problem in `ai_candidate.py` with the smallest change that is correct.
5. Say which tests were missing, and write them.

Speak your reasoning aloud, as you would with an interviewer. Read the code before you run the tests, because the round scores how you review. A green test run does not prove that the code is correct.

**Commands:** Run these from the root of the bank.

```
practicebank test p020 --target candidate
git checkout -- coding/p020_food_ratings/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed, and it discards your edits.

**After you finish:** Compare your findings with `ai_review_answers.md`. Do not open that file earlier.
