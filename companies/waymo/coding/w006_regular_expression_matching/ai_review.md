# w006 AI review card

**Task:** Write four matchers for a text and a pattern. `is_full_match` must decide whether a pattern with `.` and `*` describes the entire text. `is_full_match_extended` adds the marks `+` and `?`. `contains_match` looks for any contiguous piece of the text that matches under the base rules. `is_glob_match` follows file-name rules, where `?` is one character and `*` is any run of characters. The full statement, the limits and the assumptions are in [question.md](question.md).

**What you have:** An AI assistant produced `ai_candidate.py` from that statement. The code looks finished, and nobody has reviewed it yet. Treat its docstrings as claims that you must check.

**Your job in 30 minutes:**

1. Read the code and explain in a few sentences how it works.
2. Find the problems. Check correctness, edge cases and cost against `question.md`.
3. Prove each problem with a failing input. State the output that the code gives and the output that is expected.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write at least one of them.

Talk while you work, as you would with an interviewer. Read the code before you run the tests, because a passing test does not prove that the code meets the statement.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test w006 --target candidate
```

Restore the original candidate after your practice, once the card is committed:

```
git checkout -- coding/w006_regular_expression_matching/ai_candidate.py
```

**When you finish:** Compare your notes with `ai_review_answers.md`. Do not open that file earlier.
