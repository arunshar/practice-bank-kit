# h007 AI review card

**Task:** A guest wants to stay from day `start` to day `end`, and both days are included. Each listing comes with its free days. The code must find every unordered pair of different listings in which one hosts an unbroken block from the first day and the other hosts all the remaining days. By default it leaves out the listings that are free for the whole range. The same file also holds the variants and the coded follow-ups: ordered pairs, the split day, a count, pairs that share no free day, the possible moving days, a version with one bit for each day, three listings, the most different listings, and the fewest stays. Read [question.md](question.md) for the full statement, the constraints and the assumptions.

**What you have:** An AI assistant was given that statement, and it produced [ai_candidate.py](ai_candidate.py). Nobody has reviewed the file yet.

**Your job in 30 minutes:**

1. Read the code and compare it with the statement.
2. Find the problems.
3. Prove each problem with a failing input, and state the expected output next to the actual output.
4. Fix the code in `ai_candidate.py`.
5. Say which tests were missing from the test file.

Talk while you work, as you would in the real round. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` before you finish.

**Commands:** Run these from the root of the bank.

- `practicebank test h007 --target candidate` runs the candidate against the tests.
- `git checkout -- coding/h007_two_listing_split_stay/ai_candidate.py` restores the original candidate once the card is committed.
