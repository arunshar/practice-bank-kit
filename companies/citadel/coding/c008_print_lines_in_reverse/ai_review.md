# c008 AI review card

An AI assistant was asked to solve this question, and it produced `ai_candidate.py`. You are the reviewer. You decide whether the code can be merged, and you repair it if it cannot.

**Task the assistant was given:** Print the lines of a file from last to first, as the Unix command `tac` does. The module offers a simple version, a version that reads the file in blocks, and a version that uses a second way of accessing the file. It also prints the last `n` lines in their original order. The full statement is in `question.md`, and its Constraints and Assumptions sections are part of the contract.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` against `question.md` before you run anything. Say aloud what each function promises.
2. Find the problems. Look at correctness, resource use and the stated assumptions.
3. Prove each problem with a failing input, the output you got and the output you expected. If the problem is a cost, show a measurement.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write at least one of them.

**Commands:** Run these from the root of the bank.

```
practicebank test c008 --target candidate
git checkout -- coding/c008_print_lines_in_reverse/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate once the card is committed, so you can try again.

**Ground rules:** A green test run does not prove that the code is correct. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until you finish.
