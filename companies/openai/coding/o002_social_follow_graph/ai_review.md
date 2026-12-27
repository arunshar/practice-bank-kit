# o002 AI review card

**Setting:** An AI assistant was given the o002 prompt and produced `ai_candidate.py`. The code is tidy and confident. You decide whether it can be merged.

**Task in short:** The code stores one-way follows between users. The full statement, with the assumptions about ties, errors and time boundaries, is in `question.md`.

- `FollowGraph` answers questions about any point in time: who follows whom, both list directions, and ranked suggestions. It also accepts an unfollow and events that arrive late.
- `SocialNetwork`, `LargeSocialNetwork` and `ConcurrentSocialNetwork` share one interface. Each hands out a `Snapshot` that must never show a later change.
- `recommend_by_distance` and `latest_posts` cover the remaining extensions.

**Your job in 30 minutes:**

1. Read the code before you run anything, and note each suspicion with its line.
2. Find the problems. Judge the code against `question.md`, and also against what its own docstrings promise.
3. Prove each problem with a small failing input. Write down the actual output and the expected output.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write at least one of them.

Speak your reasoning aloud, as you would with an interviewer. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` before you finish.

**Commands:** Run these from the root of the bank.

```text
practicebank test o002 --target candidate
git checkout -- coding/o002_social_follow_graph/ai_candidate.py
```

The first command runs the candidate against the tests. The second one restores the original candidate once the card is committed.

A green test run does not prove that the code is correct, so keep reading after the tests pass.
