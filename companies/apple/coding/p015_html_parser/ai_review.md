# p015 AI review card

**Task:** The input is one string of simplified HTML. The code must turn it into a tree of text strings and `Element` objects, and it must raise `ValueError` when the input breaks the rules. Five more functions measure the nesting depth, collect the visible text, find elements by tag, parse with repair of wrong nesting, and write a tree back as HTML. The full statement is in `question.md`. Read its numbered assumptions closely, because they are the specification for this card.

**The code:** An AI assistant produced `ai_candidate.py`. It has the same public functions and class as the task asks for. Nobody has reviewed it yet.

**Your job:** You have 30 minutes. Work through these steps and talk aloud as you go.

1. Read the code before you run anything, and say what each part should guarantee.
2. Find the problems.
3. Prove each one with a small failing input, the output you get and the output you expect.
4. Fix each one with the smallest change that is correct, and run the tests again.
5. Say which tests were missing, and write them.

**Commands:** Run these from the root of the bank.

```bash
# Run the candidate against the tests.
practicebank test p015 --target candidate

# Restore the original candidate once the card is committed.
git checkout -- coding/p015_html_parser/ai_candidate.py
```

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish. A green test run does not prove that the code is correct, so keep checking the code against the statement and its own docstrings.
