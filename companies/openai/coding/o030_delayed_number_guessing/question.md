# o030: Guess a number when each response is one call late

**Kind:** coding. **Topic:** binary search on index and on answer. **Roles:** SWE. **Level:** untagged. **Round:** phone screen. **Reported month:** Sep 2026. **Mentions:** 1. **Difficulty:** untagged.

**Source:** a reported OpenAI interview (Sep 2026). The statement of Part 1 was available. Part 2 is known only from the memory of a second candidate. The hint and test case panels of the source were closed, and some replies were hidden.

## Problem

A secret integer lies in the range `[1, n]`, with both ends included. You know `n`, and you may call `check(x)` to guess an integer `x`. The checker is always one call behind:

- The first call returns `None`, because no earlier guess exists.
- Each later call returns the outcome of the guess from the call before it.
- The outcome is `-1` when that earlier guess was above the secret, `0` when it was equal, and `1` when it was below.
- The `x` of the current call waits, and the next call reports on it.

Write the function that finds the secret:

```python
def find_secret(n: int, check: Callable[[int], Optional[int]]) -> int: ...
```

There is also an offline form. The input text is `n secret`. Build the late checker yourself, play the game against it, and print the secret that your search found:

```python
class DelayedChecker:
    def __init__(self, n: int, secret: int) -> None: ...
    def check(self, x: int) -> Optional[int]: ...

def solve(text: str) -> str: ...
```

## Examples

These two offline examples come from the source.

| Input | Output |
|---|---|
| `10 6` | `6` |
| `1 1` | `1` |

This call sequence is mine. It shows the delay for `n = 10` and `secret = 6`.

| Call | Returned value | What the value describes |
|---|---|---|
| `check(8)` | `None` | nothing |
| `check(3)` | `-1` | the guess 8 |
| `check(6)` | `1` | the guess 3 |
| `check(1)` | `0` | the guess 6 |

## Constraints

- The offline input satisfies `1 <= secret <= n <= 10^9`.
- The search must run in $O(\log n)$ time.
- One extra call is allowed at the end, to collect the last useful outcome.
- The delay is exactly one call every time.

## Variants

1. **No repeated guess:** A second candidate said that the interviewer expected the search never to guess the same number twice. `find_secret` in this bank follows this rule.
2. **Repeats allowed:** This is the easier form of Part 1. Write `find_secret_with_repeats(n, check)`. The name is mine.
3. **Part 2, many games at once:** You receive a dict that maps each game to its own upper bound. The secrets are independent. One guesser takes a batch with a guess per game and returns a batch of outcomes. The whole batch is late by one call. The number of guesses should stay low. Write `find_all_secrets(limits, check_batch)`, which returns a dict from game to secret. The signature is mine, because the candidate described the interface from memory.
4. **Part 2 with a different goal (mine):** Write `find_all_secrets_fewest_guesses(limits, check_batch)`. It minimizes the guesses of each game, and it may use more batch calls.

## Follow-ups

1. How do you handle many games at once? The source reports this as Part 2.
2. How do you avoid repeated guesses, and how do you reduce neighboring guesses such as `N` followed by `N + 1` or `N - 1`? The source reports this advice.
3. What is the smallest number of calls that is enough for every secret? Write `calls_needed(n)`. One candidate reported that the interviewer gave only half credit for an answer that was not optimal.
4. Would sending several guesses per call, or using threads, help? A commenter raised this idea.
5. What changes when the delay is `d` calls? This question is mine.

## Assumptions

- **Goal:** The function returns the secret. A secret that is known by elimination does not need to be submitted, so `n = 1` needs zero calls.
- **What counts as a call:** Every `check` counts, and the final call that collects the last outcome counts too. That final call must also carry a number that was not used before.
- **Legal guesses:** Every guess is an integer in `[1, n]`. `DelayedChecker` raises `ValueError` for any other guess, including booleans.
- **Optimal:** This means the fewest calls for the worst secret, by a method without randomness. `calls_needed(10**9)` is 43. The tests compare the search with this bound exactly.
- **Neighboring guesses:** The source gives advice here and no exact rule. The tests allow at most two neighboring pairs in one game with `n = 1000`.
- **Bad input:** An upper bound below 1, a non-integer, or a boolean raises `ValueError`. The offline form accepts exactly two numbers in ASCII digits, and it raises `ValueError` outside the stated limits.
- **Bad replies:** A first reply that is not `None`, a later reply outside `-1`, `0` and `1`, or replies that leave no candidate raise `ValueError`. A lie that still leaves one candidate cannot be noticed. `find_secret_with_repeats` may ignore a reply that it does not use, so a bad value there does not raise an error.
- **Batch interface:** The first batch call returns `None`. Each later call returns outcomes for exactly the games in the previous batch.
- **Batch contents:** A batch holds at most one guess per game. It may leave games out, and it may be empty. An empty batch counts as a call and holds zero guesses.
- **Batch goal:** `find_all_secrets` minimizes batch calls first. The source does not say whether calls or guesses matter more, so variant 4 covers the other goal.
- **Empty dict:** With no games, or with only games of size 1, the answer needs no batch call.
