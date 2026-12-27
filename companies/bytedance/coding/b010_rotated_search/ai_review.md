# b010 AI review card

**Your role:** You are the reviewer. An AI assistant received the prompt for this question and produced `ai_candidate.py`. The code looks finished, but nobody has checked it. Decide whether you would merge it, and repair what is wrong.

**The task the assistant was given:** A list of integers in ascending order was rotated by an unknown amount, which can be zero. Write five functions on that list:

- `search_rotated` returns the index of a target when all values are distinct, or `-1`. It must run in $O(\log n)$ time.
- `search_rotated_with_duplicates` does the same when values may repeat, and any matching index is accepted.
- `find_rotation_start` returns the index where the original sorted list starts, or `0` when there was no rotation. Values may repeat.
- `search_rotated_two_step` solves the distinct case by finding the rotation point first.
- `first_index_with_duplicates` returns the smallest index that holds the target when values may repeat, or `-1`.

Read `question.md` for the full statement, the examples and the assumptions. Do not open `solution.md`, `solution.py` or `ai_review_answers.md` before you finish.

**Your job in 30 minutes:**

1. Read `ai_candidate.py` from top to bottom before you run anything. Treat each docstring as a promise that the code must keep, and say what each function's loop invariant should be.
2. Find the problems. Say for each one whether it breaks the result, the running time or something else.
3. Prove each problem with a small failing input. Write down the expected output and the output that the code gives.
4. Fix each problem with the smallest change that you can defend. Explain why the fix is correct.
5. Say which tests were missing, and write at least one of them.

**Commands:** Run these from the root of the bank.

```
practicebank test b010 --target candidate
git checkout -- coding/b010_rotated_search/ai_candidate.py
```

The first command runs the candidate against the tests. The second command restores the original candidate, and it works once the card is committed.

**Ground rules:** Passing the tests does not prove that the code is right. Talk while you work, as you would in the interview, and say what you have checked and what you have not. State the time and space cost of your fixed version at the end.
