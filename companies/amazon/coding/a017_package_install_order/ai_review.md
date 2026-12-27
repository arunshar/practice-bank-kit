# a017 AI review card

**Task:** The program works out the order in which software packages can be installed. `build_order` takes a map from each package to its direct needs, plus one target, and returns the target and everything it needs with every need first. The file also holds the variants and a follow-up: an installer that calls `install()` on package objects, an order for a whole map of tasks, and the list of tasks to rerun after a change. Read `question.md` for the full statement. Its "Assumptions" section settles the points that the question leaves open, and it is the contract for this review.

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
practicebank test a017 --target candidate
```

Restore the original candidate, once the card is committed:

```bash
git checkout -- coding/a017_package_install_order/ai_candidate.py
```

Do not open `ai_review_answers.md`, `solution.py` or `solution.md` before you finish.
