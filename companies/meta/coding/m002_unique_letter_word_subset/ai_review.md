# m002 AI review card

**Task:** You get a list of lowercase words. Choose some of them so that no letter appears twice in the whole choice, and make the total number of letters as large as possible. The module has a checker, a solver for each of three list sizes, a size-only variant, a text-input variant, a variant that counts only the characters of a given alphabet, and a search that stops after a step limit. The full statement, with the constraints and assumptions, is in [question.md](question.md).

**Situation:** An AI assistant wrote [ai_candidate.py](ai_candidate.py). Nobody has reviewed it yet. You decide whether it can ship.

**Your job, in 30 minutes:**

1. Read the code and compare each function with its docstring and with question.md.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives, and the output that is expected.
4. Fix each problem in `ai_candidate.py` with the smallest change that you can defend.
5. Say which tests were missing, and write them if time allows.

Speak your reasoning out loud, as you would with an interviewer. A passing test suite does not prove that the code is correct, so keep reading after the tests turn green.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test m002 --target candidate
```

Restore the original candidate, once the card is committed:

```bash
git checkout -- coding/m002_unique_letter_word_subset/ai_candidate.py
```

**When you finish:** Compare your notes with [ai_review_answers.md](ai_review_answers.md). Do not open that file earlier.
