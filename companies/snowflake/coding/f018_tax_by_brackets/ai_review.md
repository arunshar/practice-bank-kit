# f018 AI review card

**Task:** Compute the tax on an integer income under a schedule of layers. Each layer has an upper bound and a percentage, and each part of the income is taxed only at the rate of its own layer. `calculate_tax` returns the tax as a number, and `calculate_tax_cents` returns it as an exact integer of hundredths. The class `TaxCalculator` holds one schedule for many queries. It also supports an optional rate above the last bound and an itemized bill. Read [question.md](question.md) for the full statement, including the examples, the variants and the assumptions.

**What you get:** An AI assistant produced `ai_candidate.py` as its answer to this task. Nobody has reviewed it yet.

**Your job, in 30 minutes:**

1. Read the code and compare it with the rules in `question.md`.
2. Find the problems.
3. Prove each problem with a failing input, and write down the expected output.
4. Fix each problem with a small change.
5. Say which tests were missing.

Talk while you work, as you would in the interview. Do not open `ai_review_answers.md`, `solution.md` or `solution.py` before you finish.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test f018 --target candidate
```

Restore the original candidate once the card is committed:

```bash
git checkout -- coding/f018_tax_by_brackets/ai_candidate.py
```

The restore command discards your fixes. Copy the file to another place first if you want to keep a copy.
