# g002 AI review card

**Task:** The problem is the Number of Islands family. You count four-way islands in a grid of land and water, and you also handle the follow-ups: eight-way (diagonal) connectivity, a Union-Find rewrite, a streaming add-land counter, a lake count for water that does not touch the border, and a satellite-image query that returns the land region at a coordinate. The full statement, examples and assumptions are in `question.md`.

**Setup:** An AI coding assistant was given this prompt and produced `ai_candidate.py`. The file implements the whole public API that `test_solution.py` imports. It looks clean and confident, and it may still be wrong.

**Your job (30 minutes):** Read `ai_candidate.py` the way you would review a teammate's pull request. Find every problem you can. For each problem, do these four things:

1. Prove it with a small failing input, and write down the output the code gives and the output it should give.
2. Name the function and the line that is wrong, and explain the cause in one or two sentences.
3. Fix it with the smallest change that makes the code correct.
4. Say which test was missing or too weak, and write that test if no existing test catches the problem.

Check the code against the assumptions in `question.md`, and not only against the examples. Talk through your reasoning out loud, as you would in the interview.

**Commands:** Run these from the root of the bank.

```bash
practicebank test g002 --target candidate
```

This runs `ai_candidate.py` against `test_solution.py`. It fails until you fix the candidate.

```bash
git checkout -- coding/g002_number_of_islands_family/ai_candidate.py
```

This restores the original candidate so you can practice the card again.

**Answer key:** The answers are in `ai_review_answers.md`. Do not open it until your 30 minutes are up.
