# w002 AI review card

**Setting:** An AI assistant was given the problem in `question.md` and produced `ai_candidate.py`. You are the engineer who must decide whether this code can be merged. Read `question.md` for the full statement, the variants and the assumptions. Those assumptions are the contract for this review.

**The task in short:** Two tracking systems, A and B, name objects with their own local IDs. A link says that one ID from A and one ID from B are the same physical object. The code must return the full history of an object, from both systems, when it is asked for any one of its IDs. The file has four public parts:

- `ObjectTracker` handles links, records and queries in any mix, and links can form chains.
- `FastQueryObjectTracker` gives the same results and is meant for workloads that are mostly queries.
- `build_histories` takes all links and all records at once and returns every history.
- `OneToOneObjectTracker` allows each ID at most one partner and rejects a link that conflicts.

**Your job in 30 minutes:**

1. Read the code and say aloud what each part promises.
2. Find the problems. Check the code against the statement, because a docstring only tells you what the author intended.
3. Prove each problem with a small failing input. Write down the output that you get and the output that you expect.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write at least one of them.

**Suggested time:** Spend about 10 minutes on reading, 15 minutes on proofs and fixes, and 5 minutes on missing tests. Try to form your own list before you run the tests. A green test run does not prove that the code is correct.

**Commands:** Run these from the root of the bank.

```bash
# run the candidate against the tests
practicebank test w002 --target candidate

# restore the original candidate once the card is committed
git checkout -- coding/w002_object_history_two_trackers/ai_candidate.py
```

**When you finish:** Compare your list with `ai_review_answers.md`. Do not open that file earlier.
