# u098: Distinct travelers per three-city run

- **Kind:** coding
- **Topic:** arrays, hashing and prefix sums
- **Roles:** not tagged. The title of a linked report suggests a machine learning candidate.
- **Level:** not given
- **Round:** virtual onsite (taken from that report title)
- **Reported month:** Dec 2026
- **Mentions:** 1
- **Source:** a reported Uber interview (Dec 2026).

## Problem

You get a travel log with one trip per line. A line holds a traveler name, a timestamp and the destination city. The lines can arrive in any time order.

Put each traveler's trips in timestamp order. Any three cities that are next to each other in that order form a triplet (cityA, cityB, cityC). For every triplet, report how many different travelers have it. A traveler who makes the same triplet several times adds only 1 to its count.

**Input:** The first line holds $n$, the number of log lines. Each of the next $n$ lines has the form `name timestamp city`.

**Output:** Print one line `cityA cityB cityC count` for each triplet, in lexicographic order of the triplet. Print nothing when no triplet exists.

**Functions for practice (this bank's choice):**

- `solve(text)` takes the whole input as one string and returns the output as one string.
- `count_city_triplets(trips)` takes `(name, timestamp, city)` tuples and returns sorted `(cityA, cityB, cityC, count)` tuples.
- `count_city_triplets_large(lines, num_files)` serves the follow-up. It takes log lines without the count line and returns the same tuples.

## Examples

Example 1 (from the source):

```
6
alice 3 C
alice 1 A
alice 2 B
bob 12 C
bob 10 A
bob 11 B
```

Output:

```
A B C 2
```

Example 2 (from the source):

```
5
alice 1 A
alice 2 B
alice 3 C
bob 1 A
bob 2 B
```

Output:

```
A B C 1
```

Example 3 (written for this bank):

```
6
cara 1 A
cara 2 B
cara 3 A
cara 4 B
cara 5 A
dev 9 A
```

Output:

```
A B A 1
B A B 1
```

## Constraints

The source states only $n \le 10^5$. The other rules below are practice assumptions.

- Names and cities are non-empty strings without whitespace. Case matters.
- A timestamp is a non-negative integer and compares as a number. In text input it uses only the digits 0 to 9.
- Two trips of one traveler with the same timestamp are ordered by city name.
- A triplet may repeat a city. Repeated lines are separate trips.
- Text input may have blank lines, which are ignored. The number of other lines after the first must equal $n$.
- Bad input raises `ValueError`.
- `solve` joins output lines with a newline and adds no trailing newline.
- `num_files` is an integer from 1 to 128. It sets how many temporary files the large version may use.

## Variants

The source shows no variant.

## Follow-ups

1. What do you do when the log is too large to fit in memory? The source suggests discussing these points:
   - sharding by user or by destination city,
   - MapReduce,
   - how the sorting is handled.

## Assumptions

The source leaves these points open. Each one has a stated choice.

- **Equal timestamps:** The source gives no rule. The bank orders such trips by city name, so the answer does not depend on line order.
- **Repeated cities:** Triplets such as `A A B` count. Back-to-back visits to one city are not merged.
- **Duplicate lines:** Two identical lines are two trips. The log has no trip id that could prove otherwise.
- **Timestamps:** They are non-negative integers. The source shows only small integers.
- **Names and cities:** They contain no whitespace, because the input format splits on spaces.
- **Sort order:** Cities compare as plain strings by character code, so `B` comes before `a`. The order applies to cityA, then cityB, then cityC.
- **Invalid input:** The function raises `ValueError`. The source says nothing about bad input.
- **Large log:** The set of distinct triplets and their counts is assumed to fit in memory. The solution notes explain what changes when it does not.
- **Missing parts:** The source gave no hint and no solution, so the record is partial.
