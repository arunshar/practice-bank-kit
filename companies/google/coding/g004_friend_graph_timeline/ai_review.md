# g004 AI review card

**Task:** A social network has n people and a log of (timestamp, person_a, person_b, action) events. In the base problem every action is "friend", and you return the earliest timestamp at which everyone is in one group, or None if that never happens. The follow-ups add pairwise "are X and Y connected at time t?" queries, "unfriend" events, a maximum-hops question, and a "connected with every pair at most k hops apart" question. Read `question.md` for the full statement and the assumptions about ties, repeats, self-pairs and isolated people.

**Setup:** An AI coding assistant was given this prompt and produced `ai_candidate.py`. It implements the same public API that the tests import: `DSU`, `RollbackDSU`, `TimelineConnectivity`, `earliest_all_connected`, `earliest_connected_within_k`, `max_friend_hops` and `snapshot_graph`. The code looks finished and its docstrings state complexity bounds.

**Your job (30 minutes):**

1. Read `ai_candidate.py` the way you would review a teammate's pull request.
2. Find every problem you can. Correctness bugs count, and so do broken complexity claims.
3. Prove each problem with a concrete failing input. Write down the output the code gives and the output it should give.
4. Fix each problem with the smallest change that works.
5. Say which tests were missing. For any problem that the current tests do not catch, write a unittest method that does.

Talk through your reasoning out loud as you go, as you would in the room. The interviewer cares about how you verify the code, and finding a bug by luck counts for less than proving it.

**Commands:** Run these from the root of the bank.

```bash
practicebank test g004 --target candidate                                              # run ai_candidate.py against the tests
git checkout -- coding/g004_friend_graph_timeline/ai_candidate.py   # restore the original candidate
```

The answer key is in `ai_review_answers.md`. Do not open it until you have finished.
