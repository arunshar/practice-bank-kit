# n017: Fair coin from a biased coin, then Monte Carlo estimation

**Metadata:** kind coding | topic probability and statistics | roles SWE | level not given | round phone screen and onsite coding, length not given | reported Nov 2026 (last asked 10 Nov 2026) | mentions 2 | difficulty medium

**Source:** a reported Anthropic interview (Nov 2026). The page describes all four parts in a sentence or two each. It does not show the faulty code of Part 2 or the formula of Part 3, and its approach panel was closed. The routines and the formulas below are mine, so expect different ones in a real round.

## Problem

You have a coin that is not fair. Each call to it is independent and returns 1 for heads or 0 for tails. Heads has the same probability p on every call, and nobody tells you p. The coin is your only source of randomness. The round has four parts, and each part uses the code from the parts before it.

**Part 1, a fair flip:** The interviewer tells you the method. Flip the coin twice. Heads then tails counts as heads, and tails then heads counts as tails. Implement it.

```python
def fair_flip(coin: Callable[[], int]) -> int: ...
```

**Part 2, a bug hunt:** You receive a routine that uses the fair flip. It should return an integer from 1 to n, and each integer should be equally likely. It has a bug. Find the bug and fix it. The source does not show the routine, so use this one for practice:

```python
def routine_a(n, coin):
    width = n.bit_length()
    value = 0
    for _ in range(width):
        value = value * 2 + fair_flip(coin)
    return value % n + 1
```

Your corrected version has this signature:

```python
def uniform_1_to_n(n: int, coin: Callable[[], int]) -> int: ...
```

**Part 3, an estimate:** Use the two functions to simulate a distribution. The interviewer gives you a formula, and you estimate the value that it defines. Run many trials and average the results. The source does not show the distribution or the formula, so practice with this one. Draw K with `uniform_1_to_n(n, coin)`, make K fair flips, and let X be the number of heads. Estimate the mean of `formula(X)` for a function `formula` that the caller supplies.

```python
def heads_in_random_flips(n: int, coin: Callable[[], int]) -> int: ...

def estimate_expectation(n: int, formula: Callable[[int], float],
                         trials: int, coin: Callable[[], int]) -> float: ...
```

**Part 4, more speed:** Explain how to make the simulation loop faster with several threads, and write the code. Worker i gets its own coin from `make_coin(i)`.

```python
def estimate_expectation_parallel(n, formula, trials, make_coin, workers,
                                  make_executor=ThreadPoolExecutor) -> float: ...
```

## Examples

The first two rows come from the source. The other rows are mine.

| Call | Coin results, in order | Answer |
|---|---|---|
| `fair_flip` | 1, 0 | 1 (heads) |
| `fair_flip` | 0, 1 | 0 (tails) |
| `fair_flip` | 1, 1, 0, 1 | 0 (tails), after four calls |
| `uniform_1_to_n(1, coin)` | no calls | 1 |
| `estimate_expectation(1, lambda x: x, 4, coin)` | 1, 0, 0, 1, 1, 0, 1, 0 | 0.75 |

The next examples fix a target and not one output, because the outputs are random. They are also mine.

| Quantity | Exact target |
|---|---|
| Each value of `uniform_1_to_n(6, coin)` | probability 1/6 |
| Mean of X for n = 6 | 7/4 |
| Mean of X squared for n = 6 | 14/3 |

## Constraints

- The source gives no numeric limits. The limits below are mine.
- 0 < p < 1, and p is unknown to your code.
- `fair_flip` and `uniform_1_to_n` must be exact. An answer that is only close to uniform does not count.
- n, trials and workers are integers of at least 1.
- With p = 1/2 and n of at least 2, the mean number of coin calls in `uniform_1_to_n` stays below 8 * ceil(log2 n).
- A run with the same coins and the same number of workers gives the same estimate every time.

## Variants

The source lists no variants. These are mine.

1. **More routines to read:** Say what is wrong with each routine. Name the smallest n that shows the fault.

   ```python
   def routine_b(n, coin):
       value = 1
       for _ in range(n - 1):
           value += fair_flip(coin)
       return value

   def routine_c(n, coin):
       width = n.bit_length()
       while True:
           value = 0
           for _ in range(width):
               value = value * 2 + fair_flip(coin)
           if value <= n:
               return value + 1
   ```

2. **Estimate pi:** The source suggests pi as a practice target. Cut the unit square into `grid` by `grid` equal cells and pick random cells with `uniform_1_to_n`. Implement `estimate_pi(trials, grid, coin)`.
3. **Report the error:** Return the estimate together with its standard error. Implement `estimate_with_error(n, formula, trials, coin)`.
4. **Processes in place of threads:** Run the code of Part 4 with a process pool, and say what must change.

## Follow-ups

The source lists no follow-ups beyond the four parts. These are mine.

1. How many coin calls does one fair flip need on average, and what happens when p is close to 0 or 1?
2. Can `fair_flip` or `uniform_1_to_n` have a fixed limit on the number of coin calls?
3. How many trials do you need for a given accuracy?
4. Do Python threads make this loop faster?
5. What goes wrong when all threads share one coin or one running total?
6. How do you test code whose output is random?
7. What happens if the coin is broken and returns the same side every time?

## Assumptions

1. **Coin calls:** They are independent and share one fixed p. The coin returns an integer equal to 0 or 1. Any other value raises `ValueError`.
2. **Two equal flips:** The source does not say what to do. I drop both flips and flip a new pair. A flip is never used in two pairs.
3. **Broken coin:** If p is 0 or 1, `fair_flip` does not return. The code has no limit on the number of calls.
4. **Ends of the range:** Both 1 and n are possible results. n = 1 returns 1 without a coin call.
5. **Bad arguments:** A zero, a negative number, a `bool` or a non-integer raises `ValueError` for n, trials, workers and grid.
6. **Order in a trial:** The trial draws K first and then makes the K flips. K is at least 1, so every trial calls the coin.
7. **Formula:** It takes an integer and returns a finite number. The code does not check the result.
8. **Split of the trials:** Shares differ by at most one trial, and the lower-numbered workers take the extra trials. If there are more workers than trials, the spare workers do not start.
9. **Coin of a worker:** `make_coin(i)` runs once, inside worker i. The caller must give the workers independent coins.
10. **Equality of runs:** The serial and the parallel version use different coins, so they agree only within random error. With one worker they return the same number for the same coin.
11. **Standard error:** It is $s/\sqrt{T}$ for T trials, where s divides by T - 1. It needs at least 2 trials.
12. **Edge of the circle:** A cell counts as inside when its center is at distance 1 or less from the corner. No center lies exactly at distance 1, so the tie rule does not change any result. `solution.md` gives the reason.
