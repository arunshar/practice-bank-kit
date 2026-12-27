# x006 AI review card

**Task:** Many threads of a service report request latencies to one shared object. The object records samples with `set_latency(timestamp, latency)`. It returns the 99th percentile of the last `window_size` time units with `get_p99_latency(window_size)`, and it drops samples that no legal window can reach. The file also covers the three variants: any percentile, a version for loads that are mostly writes, and an approximate version with fixed memory. The full statement, the examples and the assumptions are in [question.md](question.md).

**The code:** An AI assistant produced [ai_candidate.py](ai_candidate.py) from that statement. It imports cleanly and reads well. Nobody has reviewed it yet.

**Your job:** You have 30 minutes.

1. Read the code before you run anything, and say aloud what each part promises.
2. Find the problems. Judge correctness, thread safety, memory and running time.
3. Prove each problem with a failing input, and state the expected output beside the actual output.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write at least one of them.

**Commands:** Run these from the root of the bank.

```bash
practicebank test x006 --target candidate
git checkout -- coding/x006_latency_tracker/ai_candidate.py
```

The first command runs the candidate against the tests. The second one restores the original candidate once the card is committed, and it discards your edits to that file.

**Rules:** Do not open solution.py, solution.md or ai_review_answers.md before you finish. A green test run does not prove that the review is complete.
