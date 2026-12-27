# g076: Find the edge cases a given code snippet misses (code-reading round)

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE (useful for Research Scientist and Research Engineer loops) | level L5 | round onsite round 3, opening part before a weighted random pick question (g061, LC 528) | reported Oct 2026 to Dec 2026 | mentions 1

**Source note:** This comes from a reported Google interview (Dec 2026). The candidate called the round unusual. The report does not include the snippet, its language or its intended behavior, so this entry builds a realistic snippet that matches the rest of the round.

## Problem

The interviewer hands you a short function and tells you what it is supposed to do. You do not write the function from scratch. Your job is to read it, list every input on which it misbehaves, explain why each one fails, and then discuss how you would fix and test it.

The report does not say what the snippet was. The second half of the same round asked for weighted random index selection, so this entry uses a weighted pick helper built on prefix sums and binary search. That choice keeps the practice close to the real round, and the same reading method works on any snippet.

The contract given to you is the following. The function receives a list of non-negative integer weights and an integer `r`. A caller draws `r` uniformly from `0` to `total - 1`, where `total` is the sum of the weights. The function must return index `i` exactly when `r` falls in the half-open block `[prefix[i] - w[i], prefix[i])`. Each index is then chosen with probability `w[i] / total`.

The snippet you receive is this one.

```python
import random

def pick(weights, r):
    prefix = []
    s = 0
    for w in weights:
        s += w
        prefix.append(s)
    lo, hi = 0, len(prefix) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if prefix[mid] < r:
            lo = mid + 1
        else:
            hi = mid
    return lo

def pick_random(weights):
    total = sum(weights)
    return pick(weights, random.randint(0, total))
```

Find the edge cases the code misses. For each one, give a concrete input, the output the code returns, the output the contract requires, and the root cause. Then fix the code and describe the tests that would have caught each bug.

## Examples as data

| Input | Snippet returns | Contract requires | Why |
| --- | --- | --- | --- |
| weights `[1, 3]`, r `1` | 0 | 1 | `r` equals a prefix sum, and the comparison `<` should be `<=` |
| weights `[0, 5]`, r `0` | 0 | 1 | a zero weight index gets picked |
| weights `[2, 0, 0, 3]`, r `2` | 0 | 3 | the boundary bug sends `r` left past both zero weight indexes to index 0 |
| weights `[]`, any r | 0 | error | there is no valid index to return |
| weights `[0, 0]`, r `0` | 0 | error | total is zero, so no index can be chosen fairly |
| weights `[3, -1, 2]`, r `2` | 0 | error | a negative weight breaks the sorted order of the prefix sums |
| weights `[4]`, r `4` | 0 | error | `r` is out of range, and `pick_random` produces it because `randint` is inclusive |
| weights `[1, 1]` through `pick_random` | index 0 with probability 2/3 | 1/2 each | the inclusive upper bound and the boundary bug skew the distribution |

## Variants

1. **Range sum snippet:** The interviewer gives a range sum helper that builds a length-n prefix array and returns `prefix[right] - prefix[left - 1]`. Find its edge cases. In Python, `left = 0` reads `prefix[-1]`, which silently returns the whole-array total and produces a wrong answer with no error.
2. **AI-generated snippet:** Some Cloud teams pilot a code-comprehension round where the snippet may come from Gemini and the candidate must judge and fix it. The task is the same, but you should expect plausible code with subtle contract violations.
3. **Write the bug finder:** Write a small differential tester that compares a candidate function with a trusted reference over all small inputs and returns the smallest disagreeing input.

## Follow-ups

1. How do you know you found every edge case, and not only the ones you thought of?
2. Which of these bugs would unit tests with typical inputs miss, and why?
3. How does the analysis change in Java or C++, where the prefix sum can overflow?
4. How would you test `pick_random` itself, given that its output is random?
5. Suppose weights can be floats. Which new edge cases appear?
6. Which fixes belong inside the function, and which belong at the API boundary as validation?

## Assumptions:

- The snippet is the weighted pick helper above, because the report does not give the real one and the same round asked for weighted random selection.
- Weights are integers. Negative weights are invalid input and must raise `ValueError`.
- A zero weight is valid, and that index must never be returned.
- An empty list or a zero total must raise `ValueError`, because no index can be chosen.
- `r` outside `[0, total)` must raise `ValueError`. The code must not clamp it silently.
- The range sum variant uses inclusive bounds `[left, right]` with `0 <= left <= right < n`. Anything else raises `ValueError`.
- The bug finder treats a raised exception as an outcome, so "raises `ValueError`" and "returns 0" count as a disagreement.
