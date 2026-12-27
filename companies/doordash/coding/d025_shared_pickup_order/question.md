# d025: Longest shared pickup order for two drivers

**Kind:** coding. **Topic:** dynamic programming on sequences, knapsack and intervals. **Roles:** SWE. **Level:** untagged. **Round:** phone screen, Code Craft coding, 60 minutes. **Reported month:** Dec 2025. **Mentions:** 1.

**Source:** a reported DoorDash interview (Dec 2025). It is a single report, rated medium. It gives the task, says that the order is strict, warns that an interviewer might mean stops with nothing skipped, and raises one memory follow-up. It also mentions a production-style follow-up without any details. It shows no examples, limits or function signature. Everything else is mine and is marked that way.

## Problem

Two drivers share one car. Each driver has a list of restaurants to visit, and the order of the list is fixed.

The car may stop only at restaurants that are on both lists. The stops must also respect both lists. If the car visits restaurant X before restaurant Y, then X comes before Y in the first list and in the second list. Other restaurants may lie between them in either list, and the car skips those.

Return the longest list of stops that the car can make. The answer is the list itself, so the number of stops alone is not enough.

Write `longest_shared_order(first, second)`. Both arguments are lists of restaurant names, and the result is a list of names.

## Examples

The source shows no examples. All of these are mine.

| first | second | result | reason |
|---|---|---|---|
| `["Taco", "Sushi", "Pizza", "Curry", "Bagel"]` | `["Sushi", "Taco", "Curry", "Pizza", "Bagel"]` | `["Taco", "Pizza", "Bagel"]` | The lists disagree on Taco and Sushi, and on Pizza and Curry. Only one of each pair fits. Four answers tie at length 3, and the tie rule in Assumptions picks this one. |
| `["A", "B", "C"]` | `["C", "B", "A"]` | `["A"]` | All three names are shared, but no two of them come in the same order. |
| `["A", "B", "A", "C"]` | `["A", "A", "C", "B"]` | `["A", "A", "C"]` | A repeated name is a separate stop each time. |
| `["A", "B"]` | `["C"]` | `[]` | Nothing is shared. |

## Constraints

The source gives no limits. These are my working limits.

- Each list has 0 to 2,000 stops in the base problem.
- A name is a non-empty string.
- A list may repeat a restaurant.

## Variants

The source raises the other reading in variant 6, and it raises the memory limit behind variants 1 and 2. The function names, the exact rules and variants 3 to 5 are mine.

1. **Count only:** Return just the number of stops, and keep the extra memory small for long lists. Write `shared_order_length(first, second)`. The first example gives 3.
2. **Full list with little memory:** Return the stops themselves under the same memory rule. Any longest list is accepted on a tie. Write `longest_shared_order_low_memory(first, second)`.
3. **No repeats, long lists:** No list repeats a restaurant, and each list can hold 100,000 stops. Keep the tie rule of the base problem. Write `longest_shared_order_no_repeats(first, second)`.
4. **Every best answer:** Return the different longest lists in sorted order, and stop after `limit` of them. Write `all_longest_shared_orders(first, second, limit)`. The first example with limit 10 gives four lists, from `["Sushi", "Curry", "Bagel"]` to `["Taco", "Pizza", "Bagel"]`.
5. **More drivers:** Any number of drivers share the car, and no list repeats a restaurant. Write `longest_shared_order_many(routes)`. Add the third list `["Bagel", "Sushi", "Curry", "Taco", "Pizza"]` to the first example, and the result is `["Taco", "Pizza"]`.
6. **Nothing skipped:** The stops must be next to each other in both lists. Return the longest such list, and on a tie return the one that starts earliest in the first list. Write `longest_shared_run(first, second)`. For `["Taco", "Sushi", "Pizza", "Curry", "Bagel"]` and `["Sushi", "Pizza", "Taco", "Curry", "Bagel"]` the result is `["Sushi", "Pizza"]`. This example is mine.

## Follow-ups

Follow-ups 8 and 9 come from the source. Follow-ups 1 to 7 are mine.

1. How do you prove that your answer is the longest?
2. Several answers can tie. How does your code choose, and can you make the choice predictable?
3. Each stop now has a value, such as the number of orders waiting there. How do you maximize the total value?
4. The car must now make every stop of the first list and every stop of the second list, in an order that respects both. A shared stop can serve both lists at once. How short can the combined list be?
5. The stops must now be next to each other in both lists, with nothing skipped. What changes?
6. The lists come from two systems that spell names differently. What do you do?
7. A driver adds one restaurant to the end of a list. Must you start again?
8. How much extra memory does your answer use? Can you reduce it, and what do you give up?
9. This now runs inside a live dispatch service. What do you add before you ship it? The source only says that a production-style follow-up exists, so this wording is my assumption.

## Assumptions

1. **Ties:** The source does not say which answer to return. I compare positions in the first list. The answer with the earliest first stop wins, then the earliest second stop, and so on. Swapping the two arguments can therefore change the answer but not its length.
2. **Repeats:** The source does not say whether a list can repeat a restaurant. I allow it in the base problem. Each entry can be used for one stop at most.
3. **Nothing shared:** The result is an empty list. An empty input list also gives an empty list.
4. **Names:** Two names match only when the strings are exactly equal. Case and spaces count.
5. **Invalid input:** A name that is empty or not a string raises `ValueError`. One plain string in place of a list also raises it, because Python would read it as a list of letters.
6. **Repeats in variants 3 and 5:** A repeated name within one list raises `ValueError`.
7. **Variant 4:** Two answers are different when their names differ. Lists are sorted the way Python sorts lists of strings. When nothing is shared the result is `[[]]`. A `limit` that is not a whole number of at least 1 raises `ValueError`, and this includes booleans.
8. **Variant 5:** One list alone gives that list back. No lists at all raises `ValueError`. The tie rule uses the first list in `routes`.
9. **The car:** Travel time, capacity and opening hours play no part.
10. **Skipping:** The stops need not be next to each other in the base problem. The source asks for this reading and advises confirming it with the interviewer. Variant 6 covers the other reading.
11. **Variant 6:** When two runs have the same length, the one that starts earliest in the first list wins. When nothing is shared, the result is an empty list. Repeated names are allowed.
12. **Production-style follow-up:** The source gives no details. I assume that it asks about input checks, size limits, latency, tests and monitoring.
