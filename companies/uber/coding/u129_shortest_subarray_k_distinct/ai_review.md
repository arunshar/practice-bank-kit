# u129 AI review card

**Task:** The code receives an array `arr` and an integer `k`. A subarray is good when it holds at least `k` different values. The base function, `shortest_good_subarray`, returns the smallest length of a good subarray, or `-1`. The file also covers the four variants:

- `shortest_good_bounds` returns the first and last index of the leftmost shortest good subarray.
- `count_good_subarrays` counts the good subarrays by position.
- `count_exactly_k` counts the subarrays with exactly `k` different values.
- `ShortestGoodStream` receives one value per `push` call and reports the shortest good length so far.

Read [question.md](question.md) for the full statement. Its **Constraints** and **Assumptions** sections are part of the contract, so check the code against each rule there.

**Where the code came from:** An AI assistant wrote [ai_candidate.py](ai_candidate.py) from that prompt. Nobody has reviewed it yet. You are the reviewer, and you decide whether it can be merged.

**Your job in 30 minutes:**

1. Read the code before you run anything, and write down what you suspect.
2. Find the problems.
3. Prove each problem with a failing input, the output that the code gives, and the expected output.
4. Fix each problem in `ai_candidate.py` with the smallest change that works.
5. Say which small test would point directly at each problem, and write it if it is missing.

Speak your reasoning aloud, as you would in the interview. Do not open `solution.py`, `solution.md` or `ai_review_answers.md` until the time is up.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```bash
practicebank test u129 --target candidate
```

Restore the original candidate after your attempt. This works once the card is committed:

```bash
git checkout -- coding/u129_shortest_subarray_k_distinct/ai_candidate.py
```

The random test reports every failing input as a separate failure, so the failure count says nothing about the number of problems.
