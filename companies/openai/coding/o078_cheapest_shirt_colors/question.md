# o078: Cheapest daily shirt colors with no repeat on consecutive days

**Metadata:** kind coding, topic dynamic programming on 1-D arrays and grids, roles SWE (new grad), level new grad, round online assessment (the title of the one linked post also says Q4), difficulty not stated, reported Oct 2026, 1 mention, frequency label not stated.

**Source:** a reported OpenAI interview (Oct 2026). The question page gave the statement, the input and output form, the limits and three examples. Its hint and solution panels were closed.

## Problem

You buy exactly one shirt on each of the next `n` days. A shirt is blue, green or red. On day `i` the three prices are `blue_costs[i]`, `green_costs[i]` and `red_costs[i]`. You may not buy the same color on two days in a row.

Write `lowest_cost(blue_costs, green_costs, red_costs)`. It returns a list of `n` colors whose total price is as small as possible. Blue is `'b'`, green is `'g'` and red is `'r'`. The source guarantees that only one sequence has the smallest total.

The source also gives a form for standard input and output. The input is a JSON object with the arrays `blue_costs`, `green_costs` and `red_costs`. The output is a JSON array of colors, without the total.

## Examples

All three examples come from the source.

| Input | Output | Total |
|---|---|---|
| `{"blue_costs":[1,1,1],"green_costs":[3,5,7],"red_costs":[4,6,4]}` | `["b","g","b"]` | 1+5+1 = 7 |
| `{"blue_costs":[18,12,1,9],"green_costs":[13,15,7,9],"red_costs":[12,16,4,8]}` | `["r","g","b","r"]` | 12+15+1+8 = 36 |
| `{"blue_costs":[100,1,76,14],"green_costs":[22,20,1,2],"red_costs":[99,99,5,12]}` | `["g","b","r","g"]` | 22+1+5+2 = 30 |

## Constraints

- The three arrays have the same length `n`, and the testing convention is `n >= 1`.
- All prices are positive integers.
- The memory limit is 512 MB and the time limit is 6 seconds.
- The original post gave no upper bounds for `n` or the prices.

## Variants

The source shows no variants. The two below are practice additions and are not reported.

1. **Total only:** Write `lowest_total(blue_costs, green_costs, red_costs)`. It returns the smallest total price as one integer. The public problem that the page lists as similar (the classic Paint House problem) asks for this number.
2. **Any number of colors:** Write `lowest_cost_colors(prices)`. Here `prices[i][c]` is the price of color `c` on day `i`, and every row has the same length `k`. It returns a list of `n` color indices from `0` to `k - 1` with the smallest total and no color on two days in a row.

## Follow-ups

The source shows no follow-ups. The ones below are practice additions.

1. How little extra memory do you need if only the total matters?
2. What changes when there are `k` colors and both `n` and `k` are large?
3. What should the program return when two sequences have the same smallest total?
4. Can you produce the answer if the prices arrive one day at a time?

## Assumptions

- **Upper bounds:** The source gives none. Assume that `n` can reach at least $10^5$, so the code must not use recursion on the day number.
- **Empty input:** `n = 0` is outside the testing convention. The code raises `ValueError`.
- **Bad input:** Arrays of different lengths, and prices that are not positive integers, raise `ValueError`. A boolean does not count as an integer.
- **Ties:** The source guarantees one best sequence. If an input breaks that promise, return the sequence that comes first in dictionary order. The color order is `b`, `g`, `r`, and for color indices it is ascending order.
- **One color:** With `k = 1` and `n = 1` the answer is `[0]`. With `k = 1` and `n > 1` no valid sequence exists, so the code raises `ValueError`. `k = 0` also raises `ValueError`.
- **Malformed JSON input:** Text that is not an object with the three arrays raises `ValueError`.
- **Standard input and output:** `run_json(text)` takes the input JSON as a string and returns the output JSON as a string.
