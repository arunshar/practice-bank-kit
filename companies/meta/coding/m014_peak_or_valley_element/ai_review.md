# m014 AI review card

**Task:** Search a list for any peak, which is a position whose value is strictly larger than both neighbors. The base function must run in logarithmic time. The other functions find a local minimum, find a local minimum with as few branches as possible, find the smallest strict local minimum when adjacent values may be equal, find a peak in a grid, and read a local-minimum problem from text. Read `question.md` for the full statement, and treat its list of assumptions as the contract.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. It has the same public functions as the reference solution. Nobody has reviewed it yet.

**Your job in 30 minutes:**

1. Read the code and explain in a few sentences how it works.
2. Find the problems. Compare the code with the statement as you read, because the tests may not cover everything.
3. Prove each problem with a failing input, the output that the code gives and the output that the statement requires.
4. Fix each problem with a small change in `ai_candidate.py`.
5. Say which tests were missing, and write at least one of them.

**Commands:** Run these from the root of the bank.

- `practicebank test m014 --target candidate` runs the candidate against the tests.
- `git checkout -- coding/m014_peak_or_valley_element/ai_candidate.py` restores the original candidate once the card is committed.

**Rules:** Read the code before you run the tests. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish. Talk aloud as you would in the interview.
