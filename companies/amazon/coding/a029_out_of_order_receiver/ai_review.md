# a029 AI review card

**Task:** Packages carry integer ids that count up from 0, and they reach a receiver in any order. `PackageReceiver` records arrivals and reports the end of the unbroken run from 0 together with the missing ids below the largest arrival. It also offers `query_with_largest()`, which reports the largest id in place of the run's end. `SparsePackageReceiver` gives the same `query()` for ids up to $10^{18}$, and it adds `missing_ranges()`. Read `question.md` for the full statement. Its "Variants" and "Assumptions" sections settle the points that the problem leaves open, and they are the contract for this review.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code is not ready to merge, and you are the reviewer.

**Your job in 30 minutes:**

1. Read the code before you run anything, and compare it with the contract.
2. Find the problems.
3. Prove each problem with a small failing input, the output that the code gives, and the output that the contract expects.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write at least one of them.

Speak your reasoning aloud as you would in the interview. Treat a passing test suite as evidence only for the cases that it covers.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test a029 --target candidate
```

Restore the original candidate, once the card is committed:

```bash
git checkout -- coding/a029_out_of_order_receiver/ai_candidate.py
```

Do not open `ai_review_answers.md`, `solution.py` or `solution.md` before you finish.
