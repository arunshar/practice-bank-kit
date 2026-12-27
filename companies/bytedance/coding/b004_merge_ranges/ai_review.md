# b004 AI review card

**Task:** The code receives a list of closed intervals `[start, end]` and combines every group of intervals that share a point. The result covers the same points as the input, and its intervals are sorted by start. There are three functions:

- `merge_ranges` takes the intervals in any order.
- `merge_sorted_ranges` takes intervals that the caller promises are sorted by start.
- `merge_sorted_ranges_in_place` takes the same sorted input and changes the caller's list, with O(1) extra space.

Read [question.md](question.md) for the full statement. Its **Assumptions** section is part of the contract, so check the code against each rule there.

**Where the code came from:** An AI assistant wrote [ai_candidate.py](ai_candidate.py) from that prompt. Nobody has reviewed it yet. You are the reviewer, and you decide whether it can be merged.

**Your job in 30 minutes:**

1. Read the code before you run anything, and write down what you suspect.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives, and the expected output.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write them.

Speak your reasoning aloud, as you would in the interview. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until the time is up.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test b004 --target candidate
```

Restore the original candidate after your attempt. This works once the card is committed:

```bash
git checkout -- coding/b004_merge_ranges/ai_candidate.py
```
