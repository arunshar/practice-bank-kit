# g073: Visible people in a line (last person first, then everyone)

**Metadata:** kind coding, topic stacks, queues and monotonic structures, roles SWE (useful for Research Engineer prep), level not stated, round R1 tech screen in a plain document with no code execution, reported Oct 2026, mentions 1.

**Source:** a reported Google interview (Oct 2026). A trends summary from the same period lists this question among the common R1 phone screen problems.

## Problem

People stand in a single line, and an integer array `heights` lists their heights from the front of the line (index 0) to the back (index $n-1$). Two people can see each other when nobody standing strictly between them is taller than both of them. The question comes in two parts.

**Part 1:** Return how many people the last person in line can see.

**Part 2:** Return, for every person in the line, how many people that person can see.

The interviewer expects a brute force first and then a single-pass monotonic stack. The candidate writes code without running it, so a careful hand trace is part of the round.

## Examples

**Example 1:** `heights = [1, 10, 6, 7, 9, 8, 2, 4, 3, 5]`. The last person has height 5 and sees 6 people, with heights 3, 4, 2, 8, 9 and 10. The person of height 2 is visible because 4 and 3 stand between them, and neither is taller than 5. The person of height 7 is hidden because 9 is taller than both 7 and 5.

**Example 2 (tie case, defined for this bank):** `heights = [5, 9, 5, 5]`. The last person sees the 5 next to them and the 9, so the answer is 2. The front 5 is hidden because 9 is taller than both 5s.

## Variants

**Variant A (direction):** In Part 2, count only the people in front of each person (smaller index), or only the people behind.

**Variant B (classic rule):** Use the stricter textbook rule, where everyone between two people must be shorter than both of them. Under this rule the last person in Example 1 sees only 3, 4 and 8.

## Follow-ups

**Follow-up 1:** People join the back of the line one at a time. After each arrival, report how many people the newcomer sees.

**Follow-up 2:** Count the total number of unordered pairs of people who can see each other.

**Follow-up 3:** How should equal heights behave, and how does the code change if equal heights block the view?

**Follow-up 4:** State the complexity before coding and argue why the stack solution is linear.

## Assumptions:

- Index 0 is the front of the line, so the last person looks only toward smaller indices.
- "Taller than both" is strict. A person whose height equals the taller of the pair does not block, so equal heights never block each other.
- Seeing is symmetric, so in Part 2 each person counts the visible people on both sides by default.
- A person does not count themselves.
- Heights are integers of any size, including zero or negative values, and the array may be empty.
- The answer for an empty line is 0 for Part 1 and an empty list for Part 2.
