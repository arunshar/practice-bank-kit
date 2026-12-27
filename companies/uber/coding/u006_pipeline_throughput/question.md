# u006: Maximize pipeline throughput under a scaling budget

**Kind:** coding. **Topic:** binary search on index and on answer. **Roles:** SWE. **Level:** not stated. **Round:** online assessment, 90 minutes. **Reported month:** May and Jun 2026, last asked 4 Jun 2026. **Mentions:** 2.

**Source:** a reported Uber interview (Jun 2026). The source gives the rules and some solving hints. It shows no examples, no numeric limits and no function signature. It rates the question medium.

## Problem

A data pipeline sends every item through `n` services, one after another. The pipeline can only go as fast as its slowest service, so its throughput is the smallest throughput among the services.

Service `i` starts with throughput `t[i]`. You may scale it up `x_i` times, where `x_i` is a whole number and can be zero. After that:

- its throughput is `t[i] * (1 + x_i)`, so each step adds the starting value `t[i]` again, and
- you have paid `x_i * cost[i]` for it.

The payments for all services together may not be more than `budget`. Choose the numbers `x_i` so that the pipeline throughput is as large as possible, and return that throughput as an integer.

Write `max_pipeline_throughput(throughputs, costs, budget)`.

## Examples

The source shows no examples. All of these are mine.

| throughputs | costs | budget | result | reason |
|---|---|---|---|---|
| `[4, 2, 7]` | `[3, 1, 6]` | 10 | 7 | Scaling by 1, 3 and 0 steps gives 8, 8 and 7 for a price of 6. Reaching 8 everywhere would cost 12. |
| `[10]` | `[1]` | 5 | 60 | Five steps give 10 * 6. |
| `[5, 5]` | `[4, 4]` | 7 | 5 | The budget pays for one step only, and the other service stays at 5. |
| `[5, 5]` | `[4, 4]` | 8 | 10 | The budget pays for one step on each service, with nothing left over. |
| `[3, 8]` | `[2, 5]` | 0 | 3 | Nothing can be scaled. |

## Constraints

The source gives no limits, but it says that the hidden tests are large. These are my working limits.

- There are 1 to 100,000 services.
- Each starting throughput is a whole number from 1 to $10^9$.
- Each cost is a whole number from 0 to $10^9$, and at least one cost is positive.
- `budget` is a whole number from 0 to $10^9$.

## Variants

The source names no variants. These three are mine.

1. **Return the plan:** Return how many times to scale each service. Among the plans that reach the best throughput, return the cheapest one, with no wasted steps. Write `scaling_plan(throughputs, costs, budget)`. For the first example the result is `[1, 3, 0]`.
2. **Price of a target:** The throughput is now given, and you want the smallest budget that reaches it. Write `minimum_budget_for(throughputs, costs, target)`. For the services of the first example, target 7 costs 6 and target 8 costs 12.
3. **Scaling limits:** Service `i` can be scaled at most `limits[i]` times. Write `max_pipeline_throughput_with_limits(throughputs, costs, budget, limits)`. For the first example with limits `[5, 1, 5]` the result is 4, because the second service cannot pass 4.

## Follow-ups

The first four come from points that the source raises. The last two are mine.

1. Does it work to spend money on the slowest service, since it is the bottleneck?
2. How large can the answer be, in terms of the inputs?
3. In variant 2, how many steps does one service need when the target is an exact multiple of `t[i]`, or is below `t[i]`?
4. The same code must run in Java or C++ with fixed-size integers. What can go wrong, and how do you keep it fast on large hidden tests?
5. What changes when a cost is zero?
6. Each step now adds a fixed amount `gain[i]` of at least 1, which can differ from `t[i]`. What changes?

## Assumptions

1. **Zero cost:** The source does not say whether a cost can be zero. I allow it, and such a service can be scaled for free without end. When every cost is zero, no largest throughput exists, so `max_pipeline_throughput` and `scaling_plan` raise `ValueError`.
2. **Zero cost with limits:** In variant 3 every service has a limit, so the answer exists even when every cost is zero.
3. **Starting throughput:** Every `t[i]` is at least 1. A smaller value raises `ValueError`.
4. **Exact spend:** Spending exactly `budget` is allowed. Money left over is fine and has no value.
5. **Empty pipeline:** An empty list raises `ValueError`, because a smallest throughput does not exist.
6. **Bad input:** Lists of different lengths, a negative cost, a negative budget, a negative limit and a target below 1 all raise `ValueError`.
7. **Whole steps:** A service cannot be scaled by a fraction of a step, and it cannot be scaled down.
8. **Zero-cost steps in a plan:** `scaling_plan` uses the fewest steps for every service, including the free ones.
9. **Input safety:** The functions do not change the input lists.
