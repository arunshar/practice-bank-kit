# i023: Experiment bucket allocation and rebalancing

**Metadata:** kind coding, topic arrays, hashing and prefix sums, role SWE, level not tagged, round phone screen and onsite coding, difficulty medium, reported Aug 2026, 1 mention.

**Source:** a reported Pinterest interview (Aug 2026). The source defines Part 1 fully. It leaves the endpoint, rounding, contiguity and tie rules of Part 2 open, so this entry fixes them under Assumptions.

## Problem

An experiment platform has 1,000 buckets, numbered 0 to 999. A bucket belongs to at most one group. There is one control group and `n` enabled groups, and each group holds a set of distinct bucket ids.

**Part 1:** Write `unallocated_ids(groups)`. It returns every bucket id that no group holds.

**Part 2:** The team now gives a new target for each group, either as a count of buckets or as a percentage of all 1,000. Write `rebalance(groups, targets)`, which returns the new set of ids for each group so that every group has exactly its target size. Two rules apply:

- A group keeps the ids that it already has whenever its target allows that.
- A group that must grow takes ids that nobody held before the call. It takes an id that another group held only when those have run out.

Write `percentages_to_counts(percentages)` to turn percentages into the counts that `rebalance` takes.

Before you code, say how you represent the result, and ask whether the ids of a group must form one contiguous range.

`groups` maps a group name to a list of ids. All functions take an optional `universe_size`, which is 1,000 by default.

## Examples

**Example 1 (from the source, Part 2):** The notation `0..99` includes both ends.

```text
before: control = 0..99        enabled_1 = 100..199
target: control = 20%          enabled_1 = 20%
after:  control = 0..99, 200..299
        enabled_1 = 100..199, 300..399
```

**Example 2 (mine, Part 1):** With the groups of Example 1 before the change, the unallocated ids are `200..999`, which is 800 ids.

**Example 3 (mine, not enough unheld ids):** `universe_size` is 10.

```text
before: control = 0..5    enabled_1 = 6, 7    (8 and 9 are unheld)
target: control = 3       enabled_1 = 6
after:  control = 0, 1, 2
        enabled_1 = 3, 4, 6, 7, 8, 9          (5 is now unheld)
```

**Example 4 (mine, rounding):** Percentages `a = 0.05`, `b = 0.05` of 1,000 ids are half a bucket each. The counts are `a = 1`, `b = 0`.

## Constraints

- Ids run from 0 to 999, and both ends are valid ids.
- The ids inside one group are distinct.
- The source gives no limit on `n`. At most 1,000 groups can be nonempty.
- The inputs must stay unchanged.

## Variants

**Named ranges with a desired size (from the source):** Each named bucket now holds one range of ids, and then a bucket arrives with a desired size. Write `resize_range(ranges, name, desired_size)`, where `ranges` maps a name to an inclusive pair `(first, last)`. It returns the new ranges.

The source example says that bucket `a` grows from `1..99` to `1..199` when its desired size becomes 200. Under the inclusive notation, those ranges hold 99 and 199 ids. An exact size of 200 that starts at 1 ends at 200. Settle this with the interviewer before you code.

**Range output (mine):** Write `ids_to_ranges(ids)` and `ranges_to_ids(ranges)`, which convert between a list of ids and a sorted list of inclusive pairs.

## Follow-ups

The source suggests practicing the first three on the desired-size variant. I added the others as likely next questions.

1. What happens when a bucket shrinks, and what happens when it grows?
2. What happens when there are too few free ids?
3. How do you treat overlapping groups and ids outside the range?
4. How would you show that no other valid answer moves fewer ids?
5. What changes in Part 2 if every group must stay one contiguous range?
6. An id that leaves one group and joins another carries users with it. Why does that matter for the experiment, and what would you do about it?
7. What changes if there are a billion ids and the groups arrive as ranges?

## Assumptions

- **Control group:** It is an ordinary entry in `groups`. It gets no priority.
- **Disjoint groups:** An id held by two groups raises `ValueError`. So does an id repeated inside one group.
- **Valid ids:** An id that is negative, at least `universe_size` or not an integer raises `ValueError`. A bool is not an integer here.
- **Result form:** Each group maps to an ascending list of ids. The result has one entry for each name in `targets`, including a group of size 0.
- **Contiguity:** Part 2 does not need contiguous ranges, because Example 1 ends with two ranges per group. The named-range variant does need one range per bucket.
- **Which ids to give up:** A group that shrinks keeps its smallest ids.
- **Which ids to take:** Groups that grow are served in the order of `targets`. Each one takes the smallest ids that were unheld before the call. After those run out, it takes the smallest ids that shrinking groups gave up in this call.
- **Names:** Every current group must appear in `targets`, and a missing one raises `ValueError`. To retire a group, give it target 0. A name that appears only in `targets` is a new group that starts empty.
- **Target total:** A total above `universe_size` raises `ValueError`. A total below it leaves the remaining ids unheld, and a total equal to it is allowed.
- **Percentages:** They are shares of all ids, not of the held ids. Each one is an int, float, `Decimal` or `Fraction` that is at least 0. The sum may be at most 100. A float means its printed decimal value, so `33.3` means exactly 333/10.
- **Rounding:** Every count is first rounded down. The total must equal the exact total rounded down, so the ids still missing go one each to the groups that lost the largest fractions. Groups with equal fractions are served in input order.
- **Named-range variant:** Pairs include both ends, and `first` never moves. A size of 200 from 1 therefore gives `1..200`. If the next ids are held by another bucket or do not exist, the call raises `ValueError`, and no other bucket moves. Growing until the range touches a neighbor is allowed.
- **Named-range variant, other sizes:** Size 0 removes the name from the result. A new name gets the lowest `first` at which the whole range fits.
- **Range output:** Adjacent ids join into one range, so `1, 2, 3` gives `(1, 3)`. A single id `5` gives `(5, 5)`. `ids_to_ranges` accepts any order. `ranges_to_ids` accepts touching ranges and raises `ValueError` for a reversed pair, an overlap or an entry that is not a pair. A pair is a tuple or a list of two ids.
