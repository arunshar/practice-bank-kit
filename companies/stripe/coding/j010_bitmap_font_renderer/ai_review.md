# j010 AI review card

**Task:** Build a small library for bitmap fonts. It draws one character, one word and a phrase that wraps at a maximum width. It reads fonts whose grids are plain rows of `0` and `1`, and fonts whose rows are run lengths. It also writes the compressed form and turns a picture back into text. The full statement, with every rule and assumption, is in [question.md](question.md).

**What you have:** An AI assistant produced `ai_candidate.py` as its answer to that prompt. It covers the three parts, the entry point of follow-up 1 and all five variants. Nobody has reviewed it yet.

**Your job (30 minutes):**

1. Read `ai_candidate.py` next to the rules in question.md.
2. Find the problems.
3. Prove each problem with a failing input, the output that you get, and the output that you expect.
4. Fix each problem in `ai_candidate.py` with a small change.
5. Name the test that guards each rule, or write one if you think that it is missing.

Talk through your reasoning as you go, as you would in the interview. Read the code before you run the tests, because a list of failing tests does not tell you which line is wrong.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test j010 --target candidate
```

Restore the original candidate, once the card is committed:

```bash
git checkout -- coding/j010_bitmap_font_renderer/ai_candidate.py
```

The answer key is in `ai_review_answers.md`. Open it only after you finish.
