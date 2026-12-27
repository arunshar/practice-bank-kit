# b023 AI review card

**Your role:** An AI assistant wrote `ai_candidate.py` in this folder as its answer to this question. You are the reviewer who decides whether the code can ship. You have 30 minutes.

**The task the assistant received:** Given a string, delete characters until each different character is left exactly once. The kept characters stay in their original order, and the result must be the first one in dictionary order. The assistant had to write these functions:

- `smallest_unique(s)` solves the base problem.
- `largest_unique(s)` returns the valid result that comes last in dictionary order.
- `smallest_unique_by_order(s, order)` uses a custom order of characters.
- `smallest_unique_positions(s)` returns the indices of the kept characters.
- `smallest_with_k_copies(s, k)` keeps up to `k` copies of each character.

Read `question.md` for the full statement. Its **Variants** and **Assumptions** sections are the contract for this review.

**Your job:**

1. Read the code before you run anything, and say aloud what each function promises.
2. Find the problems.
3. Prove each problem with a failing input. Write down the output that the code gives and the output that the contract requires.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing from the test file, and write them.

**Commands:** Run these from the root of the bank.

```
practicebank test b023 --target candidate
```

This command runs the assistant's code against the tests in `test_solution.py`.

```
git checkout -- coding/b023_dedupe_letters/ai_candidate.py
```

This command restores the original candidate file, once the card is committed.

**Rules:** Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until your time is up. A passing test run does not prove that the code is correct, so compare the code with the contract as well.
