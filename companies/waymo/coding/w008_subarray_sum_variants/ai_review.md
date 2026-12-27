# w008 AI review card

**Setup:** An AI assistant was given the problem in `question.md` and produced `ai_candidate.py`. The code looks finished, and nobody has reviewed it yet. You are the reviewer.

**Task in short:** The input is an array of integers, which can be negative, and a target `k`. The base function counts the non-empty subarrays whose sum is exactly `k`. The other functions answer related questions on the same kind of input:

- `has_subarray_with_sum` says whether a match exists.
- `find_subarray_with_sum` returns the bounds of one match.
- `longest_subarray_bounds` and `longest_subarray_with_sum` return the position and the length of the longest match.
- `count_subarrays_divisible_by` counts the subarrays whose sum is a multiple of `k`.
- `longest_balanced_subarray` returns the length of the longest run with equally many 0s and 1s.

Read `question.md` for the full statement. Its constraints, variants and assumptions are the contract for this review.

**Your job in 30 minutes:**

1. Read the code and say in your own words what each function does.
2. Find the problems. Check the results and the running time against the contract.
3. Prove each problem with a failing input. State the output or behavior that you see and the one that the contract requires.
4. Fix each problem with the smallest change that you can defend.
5. Say which tests were missing, and write at least one of them.

Talk while you work, as you would in the interview. Try to find the problems by reading before you run the tests. Passing tests do not prove that the code is correct.

**Commands:** Run these from the root of the bank.

Run the candidate against the tests:

```
practicebank test w008 --target candidate
```

Restore the original candidate after your attempt, once the card is committed:

```
git checkout -- coding/w008_subarray_sum_variants/ai_candidate.py
```

**When you finish:** Compare your notes with `ai_review_answers.md`. Do not open that file earlier.
