# g126 AI review card

**Task:** Numbers arrive one at a time, and a caller may ask at any moment for the median of everything received so far. The base class, `MedianStream`, handles any numbers. The file also holds the follow-ups. They are a tracker for a small integer range, two classes that return the k-th smallest number, and a function that answers a known list of calls. Read `question.md` for the full statement. Its "Assumptions" section settles the open points, and it is the contract for this review.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code is not ready to merge, and you are the reviewer.

**Your job in 30 minutes:**

1. Read the code before you run anything, and compare it with the contract.
2. Find the problems.
3. Prove each problem with a small failing input, the output that the code gives, and the output that the contract expects.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say why each problem is easy to miss.

Speak your reasoning aloud as you would in the interview. Treat a passing test as evidence only for the cases that it covers.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test g126 --target candidate
```

Restore the original candidate, once the card is committed:

```bash
git checkout -- coding/g126_running_median_stream/ai_candidate.py
```

The second command discards your edits. Copy the file to another place first if you want to keep them.

Do not open `ai_review_answers.md`, `solution.py` or `solution.md` before you finish.
