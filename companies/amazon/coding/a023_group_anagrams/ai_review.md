# a023 AI review card

**Task:** The program splits a collection of strings into groups, so that two strings share a group exactly when one is a rearrangement of the other. The main function accepts any characters. The file also holds the variants and follow-ups: a simple baseline that sorts, a version for the letters a to z, a version that identifies each group by one integer, a demonstration of the prime product key, and a class for strings that arrive one at a time. Read `question.md` for the full statement. Its "Constraints" and "Assumptions" sections settle the points that the question leaves open, and they are the contract for this review.

**Situation:** An AI assistant produced `ai_candidate.py` from that statement. The code is not ready to merge, and you are the reviewer.

**Your job in 30 minutes:**

1. Read the code before you run anything, and compare it with the contract.
2. Find the problems.
3. Prove each problem with a failing input, the output or behavior that the code gives, and the output or behavior that the contract expects.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which tests were missing, and write at least one of them.

Speak your reasoning aloud as you would in the interview. Treat a passing test suite as evidence only for the cases that it covers.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test a023 --target candidate
```

Restore the original candidate, once the card is committed:

```bash
git checkout -- coding/a023_group_anagrams/ai_candidate.py
```

Do not open `ai_review_answers.md`, `solution.py` or `solution.md` before you finish.
