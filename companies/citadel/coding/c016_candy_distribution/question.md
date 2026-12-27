# c016: Fewest candies for children with ratings

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE, quant developer | **Level:** experienced hire | **Round:** phone screen in one place, onsite in another | **Reported month:** Aug 2026 | **Mentions:** 1

**Source:** a reported Citadel interview (Aug 2026). A full statement with two examples and input limits was available. The candidate explained the approach aloud, wrote no code and passed the round. The interviewer said twice that the candidate should lead the discussion.

## Problem

A row of $n$ children is waiting for candy, and `ratings[i]` is the integer rating of child `i`. You hand out whole candies under two rules:

1. Every child receives one candy or more.
2. Compare each pair of children who stand next to each other. If one of them has a strictly higher rating, that child must receive strictly more candies than the other.

Find the smallest total number of candies that obeys both rules.

Write these functions:

- `min_candies(ratings)` returns the smallest total.
- `candy_assignment(ratings)` returns a list with the number of candies for each child, and the list must reach that smallest total.
- `min_candies_from_text(text)` reads the input as text and returns the smallest total. The first line holds $n$, and the second line holds the $n$ ratings.

The report asks only for the total. This bank adds the list so that you can show where the total comes from.

## Examples

Examples 1 and 2 come from the source. Examples 3 to 6 were written for this bank.

| Example | Ratings | Smallest total | Candies per child |
|---|---|---|---|
| 1 (source) | `1 0 2` | 5 | `[2, 1, 2]` |
| 2 (source) | `1 2 2` | 4 | `[1, 2, 1]` |
| 3 | `7` | 1 | `[1]` |
| 4 | `4 4 4 4` | 4 | `[1, 1, 1, 1]` |
| 5 | `1 3 4 5 2` | 11 | `[1, 2, 3, 4, 1]` |
| 6 | `1 2 5 4 3 2 1` | 18 | `[1, 2, 5, 4, 3, 2, 1]` |

As text, Example 1 is the line `3` followed by the line `1 0 2`.

## Constraints

- $1 \le n \le 100{,}000$
- $0 \le$ `ratings[i]` $\le 20{,}000$

## Variants

The source shows no variants. These three were written for this bank, and the tests cover them.

- **Ratings that arrive once:** `min_candies_stream(ratings)` takes any iterable, such as a generator, and returns the same total as `min_candies`. You may read each rating only once. The memory you use must not grow with the number of children.
- **Children in a circle:** `min_candies_circle(ratings)` returns the smallest total when the last child also stands next to the first child.
- **Equal neighbors get equal candies:** `min_candies_equal_match(ratings)` returns the smallest total for a row with one extra rule. Two children who stand next to each other with the same rating must receive the same number of candies.

## Follow-ups

The source shows no follow-up on this problem. The interview moved on to a data-stream design question, which is c056. The questions below were written for this bank.

1. Can you prove that your total is the smallest one? Is there more than one best way to hand out the candies?
2. Can you use a fixed amount of extra memory? What do you give up?
3. One child's rating changes, and you need the new total after every change. How do you avoid starting over?
4. The children now stand in a grid, or any pairs of children can be neighbors. What changes?
5. Could the total overflow a signed 32-bit integer in C++?

## Assumptions

- **Equal ratings:** The base rules say nothing about two neighbors with the same rating. They may receive different amounts, as the second and third child do in Example 2.
- **Direct neighbors only:** Only children who stand next to each other are compared.
- **Empty row:** The constraints start at one child, so an empty row raises `ValueError` in every function.
- **Rating type:** A rating must be a Python `int`. Booleans, floats and strings raise `ValueError`.
- **Rating range:** Ratings are only compared with each other, so the code accepts any integer, including negative ones and values above 20,000. The size limit on $n$ is also not enforced.
- **Text format:** Whitespace of any kind separates the numbers. A number is an optional minus sign followed by the ASCII digits 0 to 9. The text raises `ValueError` when $n$ is below 1, when the count of ratings differs from $n$, or when a token is not such a number.
- **Small circles:** In a circle of one, the child has no neighbor and receives one candy. In a circle of two, the children are neighbors on both sides, and the answer is the same as for a row.
- **Input safety:** The functions do not change the input list.
- **Round:** The question page says phone screen and the full report says onsite. This bank treats it as a spoken opening problem that either round can use.
