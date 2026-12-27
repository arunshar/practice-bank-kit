# j010 AI review card

**Task:** Build a small library for bitmap fonts. It draws text on one line, wraps text at a maximum width in columns, and wraps between words. It also turns a bitmap back into text, for fonts with one glyph width and for fonts with mixed widths. Finally, it writes a bitmap in a run-length form and reads that form back. The full statement, with every rule and assumption, is in [question.md](question.md).

**What you have:** An AI assistant produced `ai_candidate.py` as its answer to that prompt. It covers Part 1, Part 2 and all five variants. Nobody has reviewed it yet.

**Your job (30 minutes):**

1. Read `ai_candidate.py` next to the rules in question.md.
2. Find the problems.
3. Prove each problem with a failing input, the output that you get, and the output that you expect.
4. Fix each problem in `ai_candidate.py` with a small change.
5. Say which tests were missing, and write them.

Talk through your reasoning as you go, as you would in the interview. Read the code before you run the tests, because a passing test does not prove that a function is right.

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
