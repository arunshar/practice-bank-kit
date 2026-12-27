# u101 solution: completion rate for a slice of orders

**Clarifying questions:**

- Does the denominator hold all orders in the slice, only finished orders, or only orders that reached some stage?
- Which status values exist, and which of them are final?
- Is there one row per order, or one row per status change?
- What should an empty slice return: `0.0`, `None` or an error?
- Over which time window is the rate measured?

**Brute force:** Build a list of the rows that match the city and order type. Count the completed ones and divide by the length of the list. This takes $O(n)$ time and up to $O(n)$ extra space.

**Optimal approach:** Read the rows once and keep two numbers, the matching orders and the completed matching orders. The list is not needed, because the answer depends only on these two counts. Divide at the end, and return `0.0` when the first count is zero.

**Why it is optimal:** A correct method must read every row of an unindexed table. Suppose it skips one row, and let $r$ be the rate over the other rows. That row can be a completed order in the slice, which raises the rate when $r < 1$. It can be a cancelled order in the slice, which lowers the rate when $r = 1$. The method cannot tell these tables apart from one where the row is outside the slice. So the time is at least $\Omega(n)$.

**Complexity:** The time is $O(n)$ and the extra space is $O(1)$. The breakdown needs $O(g)$ space for $g$ distinct values.

**Variants:**

- **Dictionary of dictionaries:** Run the same count over `data.values()`.
- **pandas:** Build a boolean mask, select the status column, and divide the number of `completed` values by the length. Check for the empty case first. The shorter `mean()` of `status == "completed"` drops null statuses when the column has the nullable `string` dtype.
- **Finished orders only:** Count only `completed`, `cancelled` and `failed` rows. This rate is not dragged down by orders that are still open. It can be biased in a fresh time window, because quick cancellations finish before slow deliveries do.
- **Breakdown:** Keep one pair of counts per value of the column. Return the counts with each rate, so a reader sees how small a group is.

**Practice drill:** Write the plain Python version in 5 minutes. Then write the pandas version and compare how each treats an empty slice. Rehearse the root cause walk-through in 3 minutes: slice, baseline, funnel and fix.

**Follow-ups:**

1. **Which orders belong in the denominator:** Say the definition in one sentence before coding. For a completed time window, all orders in the slice is a simple choice. For a live dashboard, use finished orders, or wait until the window has matured. Report the number of open orders next to the rate.
2. **What could cause a low rate:** Group the causes by who acts. On the supply side, there may be too few couriers or long pickups, and couriers may cancel. On the user side, a late ETA or a high price can lead to cancellation. The merchant may lack stock. The platform may have payment failures, strict fraud rules, bad addresses or poor dispatch. Also check the data itself, such as a logging change or a new status value.
3. **How to investigate:** First confirm that the drop is real and larger than noise. Then compare the slice with a healthy baseline, such as the same city in earlier weeks. Break the rate down by neighborhood, hour, merchant and cancel reason. Walk the funnel (accepted, picked up, delivered) and find the step that lost the most orders. Join the failures to model outputs such as ETA error, dispatch rank and fraud score. A correlation is only a lead, so test the suspected cause with an experiment or a staged rollout.
4. **What changes to try:** Match each change to the step that fails. Too few couriers calls for targeted incentives. Late arrivals call for ETA calibration and better dispatch. Merchant failures call for stock signals and limits on weak merchants. False fraud blocks call for a new threshold. Measure completion rate, and watch guardrails such as cost per order, ETA and fraud loss. In a marketplace, treated and control orders share couriers, so consider a switchback test (the whole market alternates between the two arms over time).
5. **The total fell while every segment rose:** The mix of orders moved toward the weaker segment (Simpson's paradox). In my test example, dinner rises from 810/900 to 455/500 and late night rises from 60/100 to 310/500. The total still falls from 87% to 76.5%. So report segment rates together with segment shares.
6. **A slice with few orders:** The rate is noisy. Show the count and an interval, such as the Wilson interval for a proportion. You can also shrink small slices toward the city-wide rate before ranking them.
7. **Many queries on one table:** Group once by city and order type in $O(n)$, store the two counts per pair, and answer each query in expected $O(1)$. New orders and status changes must then update the counts.
8. **One row per status change:** Reduce the log to the latest status of each `order_id` by event time, then compute the rate. Do not use arrival order, because events can arrive late. Ask what to do when two final events conflict.

**Pitfalls:**

- Dividing by zero on an empty slice.
- Coding before the denominator is defined.
- Returning `0.0` without saying that it hides "no data". A dashboard may need `None` there.
- Forgetting the parentheses around each comparison in a pandas mask, since `&` binds more tightly than `==`.
- Letting `Completed` or `completed ` count as a failure without noticing. Check the set of status values first.
- Averaging the rates of several slices without weighting by their order counts.
- Listing causes with no plan to test them.

**How to say it in the interview:**

1. "The numerator is completed orders in this city and order type. The denominator is all orders in that slice."
2. "I will ask whether open orders such as pending should be left out."
3. "I will read the rows once with two counters, and an empty slice returns 0.0."
4. "I will test a normal slice, an empty slice and a slice with open orders."
5. "For a low rate, I will confirm it is real, compare a baseline, slice it and walk the funnel."
6. "Then I will pick a fix for the failing step and test it with guardrail metrics."
